from datetime import UTC, datetime, timedelta
import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.organizations.models import Membership, MembershipRole, Organization
from app.modules.posts.models import (
    ContentRevision,
    MediaAsset,
    Post,
    PostStatus,
    PostTarget,
)
from app.modules.posts.schemas import PostCreateRequest, PostResponse, PostTargetInput
from app.modules.posts.service import create_post
from app.modules.publishing.coordination import build_external_target_key
from app.modules.publishing.models import (
    PostSchedule,
    PublishingJob,
    PublishingJobStatus,
    PublishingOccurrence,
    PublishingTarget,
    RecurrenceEndType,
    RecurrenceStatus,
    RecurringPostRule,
)
from app.modules.publishing.timezone_utils import (
    ScheduleTimeError,
    compute_next_occurrence_local_date,
    get_zoneinfo,
    resolve_local_datetime_to_utc,
)
from app.modules.social_accounts.models import (
    SocialAccount,
    SocialAccountAssignment,
    SocialPlatform,
)
from app.modules.users.models import User
from app.modules.calendar.schemas import (
    CalendarEventItem,
    CalendarEventsResponse,
    CalendarSummaryResponse,
    CalendarTargetItem,
    ConflictCheckRequest,
    ConflictCheckResponse,
    ConflictItem,
    UnscheduledDraftItem,
    UnscheduledDraftsResponse,
)

MAX_RANGE_DAYS = 93


async def _get_authorized_account_ids(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    membership: Membership,
) -> set[uuid.UUID] | None:
    """Return None if Owner/Admin (all org accounts), or explicit assigned account IDs for Member."""
    if membership.role in (MembershipRole.OWNER, MembershipRole.ADMIN):
        return None
    rows = (
        await db.execute(
            select(SocialAccountAssignment.social_account_id).where(
                SocialAccountAssignment.organization_id == organization_id,
                SocialAccountAssignment.membership_id == membership.id,
            )
        )
    ).scalars().all()
    return set(rows)


def _validate_range(start: datetime, end: datetime) -> tuple[datetime, datetime]:
    start_utc = start.astimezone(UTC) if start.tzinfo else start.replace(tzinfo=UTC)
    end_utc = end.astimezone(UTC) if end.tzinfo else end.replace(tzinfo=UTC)
    if end_utc <= start_utc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Calendar end date must be after start date.",
        )
    if (end_utc - start_utc) > timedelta(days=MAX_RANGE_DAYS):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Calendar date range cannot exceed {MAX_RANGE_DAYS} days.",
        )
    return start_utc, end_utc


async def get_calendar_events(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    membership: Membership,
    effective_permissions: set[str],
    start: datetime,
    end: datetime,
    platforms: list[SocialPlatform] | None = None,
    social_account_ids: list[uuid.UUID] | None = None,
    statuses: list[str] | None = None,
    author_ids: list[uuid.UUID] | None = None,
    recurring_only: bool = False,
    search: str | None = None,
    campaign_id: uuid.UUID | None = None,
) -> CalendarEventsResponse:
    start_utc, end_utc = _validate_range(start, end)
    org = await db.get(Organization, organization_id)
    if org is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")
    iana_tz = org.timezone or "UTC"
    tz = get_zoneinfo(iana_tz)

    assigned_ids = await _get_authorized_account_ids(
        db, organization_id=organization_id, membership=membership
    )
    can_reschedule_perm = membership.role == MembershipRole.OWNER or (
        "posts.reschedule" in effective_permissions
    )
    can_cancel_perm = membership.role == MembershipRole.OWNER or (
        "posts.cancel" in effective_permissions
    )

    # Effective timestamp for a PublishingJob in the calendar range:
    # scheduled_for (planned) or started_at / created_at for immediate publications.
    effective_ts = func.coalesce(
        PublishingJob.scheduled_for, PublishingJob.started_at, PublishingJob.created_at
    )
    stmt = select(PublishingJob).where(
        PublishingJob.organization_id == organization_id,
        effective_ts >= start_utc,
        effective_ts <= end_utc,
    )
    if author_ids:
        stmt = stmt.where(PublishingJob.created_by.in_(author_ids))
    if statuses:
        stmt = stmt.where(PublishingJob.status.in_(statuses))
    if campaign_id is not None:
        camp_post_subq = select(Post.id).where(
            Post.organization_id == organization_id, Post.campaign_id == campaign_id
        )
        stmt = stmt.where(PublishingJob.post_id.in_(camp_post_subq))

    jobs = (
        await db.execute(stmt.order_by(effective_ts.asc()))
    ).scalars().all()

    post_ids = {j.post_id for j in jobs}
    job_ids = [j.id for j in jobs]

    # Preload posts, revisions, targets, accounts, authors, occurrences, rules
    posts_map: dict[uuid.UUID, Post] = {}
    if post_ids:
        for p in (await db.execute(select(Post).where(Post.id.in_(post_ids)))).scalars().all():
            posts_map[p.id] = p

    rev_ids = {j.content_revision_id for j in jobs}
    revs_map: dict[uuid.UUID, ContentRevision] = {}
    if rev_ids:
        for r in (
            await db.execute(select(ContentRevision).where(ContentRevision.id.in_(rev_ids)))
        ).scalars().all():
            revs_map[r.id] = r

    all_media_ids: set[uuid.UUID] = set()
    for r in revs_map.values():
        for mid in r.media_asset_ids or []:
            try:
                all_media_ids.add(uuid.UUID(str(mid)))
            except ValueError:
                continue
    media_map: dict[str, MediaAsset] = {}
    if all_media_ids:
        for m in (
            await db.execute(select(MediaAsset).where(MediaAsset.id.in_(all_media_ids)))
        ).scalars().all():
            media_map[str(m.id)] = m

    targets_by_job: dict[uuid.UUID, list[PublishingTarget]] = {}
    if job_ids:
        for t in (
            await db.execute(
                select(PublishingTarget)
                .where(PublishingTarget.publishing_job_id.in_(job_ids))
                .order_by(PublishingTarget.created_at.asc())
            )
        ).scalars().all():
            targets_by_job.setdefault(t.publishing_job_id, []).append(t)

    acc_ids = {
        t.social_account_id
        for tlist in targets_by_job.values()
        for t in tlist
    }
    acc_map: dict[uuid.UUID, SocialAccount] = {}
    if acc_ids:
        for a in (
            await db.execute(select(SocialAccount).where(SocialAccount.id.in_(acc_ids)))
        ).scalars().all():
            acc_map[a.id] = a

    author_id_set = {j.created_by for j in jobs if j.created_by}
    users_map: dict[uuid.UUID, User] = {}
    if author_id_set:
        for u in (
            await db.execute(select(User).where(User.id.in_(author_id_set)))
        ).scalars().all():
            users_map[u.id] = u

    occ_ids = {j.publishing_occurrence_id for j in jobs if j.publishing_occurrence_id}
    occ_map: dict[uuid.UUID, PublishingOccurrence] = {}
    rule_ids: set[uuid.UUID] = set()
    if occ_ids:
        for o in (
            await db.execute(
                select(PublishingOccurrence).where(PublishingOccurrence.id.in_(occ_ids))
            )
        ).scalars().all():
            occ_map[o.id] = o
            rule_ids.add(o.recurring_rule_id)

    rules_map: dict[uuid.UUID, RecurringPostRule] = {}
    if rule_ids:
        for rl in (
            await db.execute(
                select(RecurringPostRule).where(RecurringPostRule.id.in_(rule_ids))
            )
        ).scalars().all():
            rules_map[rl.id] = rl

    platform_filter = set(platforms or [])
    account_filter = set(social_account_ids or [])
    search_lower = search.strip().lower() if search and search.strip() else None

    events: list[CalendarEventItem] = []
    seen_occ_keys: set[str] = set()

    for job in jobs:
        post = posts_map.get(job.post_id)
        if post is None:
            continue
        rev = revs_map.get(job.content_revision_id)
        caption = (rev.base_content if rev else None) or post.base_content or ""
        title = post.title or (caption[:60] if caption else "Untitled Post")

        if search_lower and (
            search_lower not in title.lower() and search_lower not in caption.lower()
        ):
            continue

        raw_targets = targets_by_job.get(job.id, [])
        visible_targets: list[CalendarTargetItem] = []
        for t in raw_targets:
            if assigned_ids is not None and t.social_account_id not in assigned_ids:
                continue
            if platform_filter and t.platform not in platform_filter:
                continue
            if account_filter and t.social_account_id not in account_filter:
                continue
            acc = acc_map.get(t.social_account_id)
            visible_targets.append(
                CalendarTargetItem(
                    target_id=t.id,
                    social_account_id=t.social_account_id,
                    account_name=acc.account_name if acc else "Social Account",
                    username=acc.username if acc else None,
                    platform=t.platform,
                    status=t.status,
                    external_post_url=t.external_post_url,
                    sanitized_error_message=t.sanitized_error_message,
                    completed_at=t.completed_at,
                )
            )

        if not visible_targets:
            continue

        occ = occ_map.get(job.publishing_occurrence_id) if job.publishing_occurrence_id else None
        rule = rules_map.get(occ.recurring_rule_id) if occ else None
        is_rec = occ is not None
        if recurring_only and not is_rec:
            continue
        if occ is not None:
            seen_occ_keys.add(occ.occurrence_key)

        planned_utc = job.scheduled_for or job.started_at or job.created_at
        local_dt = planned_utc.astimezone(tz)
        thumbs = [
            media_map[str(mid)].secure_url
            for mid in (rev.media_asset_ids if rev else [])
            if str(mid) in media_map
        ]
        author = users_map.get(job.created_by) if job.created_by else None
        unique_platforms = list(dict.fromkeys(vt.platform for vt in visible_targets))

        events.append(
            CalendarEventItem(
                event_id=f"job:{job.id}",
                job_id=job.id,
                post_id=post.id,
                recurring_rule_id=rule.id if rule else None,
                is_preview=False,
                is_recurring=is_rec,
                recurrence_frequency=rule.frequency if rule else None,
                recurrence_status=rule.status if rule else None,
                title=title,
                caption_preview=caption[:140],
                full_caption=caption,
                link_url=(rev.link_url if rev else post.link_url),
                media_thumbnails=thumbs,
                scheduled_for=planned_utc,
                published_at=job.completed_at if job.status in (
                    PublishingJobStatus.PUBLISHED,
                    PublishingJobStatus.PARTIALLY_PUBLISHED,
                ) else None,
                organization_timezone=iana_tz,
                local_date=local_dt.strftime("%Y-%m-%d"),
                local_time=local_dt.strftime("%H:%M"),
                status=job.status.value,
                approval_status=post.approval_status,
                trigger_type=job.trigger_type,
                author_id=job.created_by,
                author_name=author.full_name if author else None,
                platforms=unique_platforms,
                target_count=len(visible_targets),
                targets=visible_targets,
                can_reschedule=can_reschedule_perm and job.status == PublishingJobStatus.SCHEDULED,
                can_cancel=can_cancel_perm and job.status in (
                    PublishingJobStatus.SCHEDULED,
                    PublishingJobStatus.QUEUED,
                    PublishingJobStatus.RETRY_SCHEDULED,
                ),
            )
        )

    # Include previewed future occurrences for active recurring rules within [start_utc, end_utc]
    if not statuses or "SCHEDULED" in statuses:
        active_rules = (
            await db.execute(
                select(RecurringPostRule).where(
                    RecurringPostRule.organization_id == organization_id,
                    RecurringPostRule.status == RecurrenceStatus.ACTIVE,
                    RecurringPostRule.next_occurrence_at.is_not(None),
                    RecurringPostRule.next_occurrence_at <= end_utc,
                )
            )
        ).scalars().all()
        for rule in active_rules:
            if author_ids and rule.created_by not in author_ids:
                continue
            post = await db.get(Post, rule.post_id)
            rev = await db.get(ContentRevision, rule.content_revision_id)
            if post is None or rev is None:
                continue
            if campaign_id is not None and post.campaign_id != campaign_id:
                continue
            caption = rev.base_content or post.base_content or ""
            title = post.title or (caption[:60] if caption else "Recurring Post")
            if search_lower and (
                search_lower not in title.lower() and search_lower not in caption.lower()
            ):
                continue

            rule_acc_ids = []
            for aid_str in rule.target_account_ids or []:
                try:
                    aid = uuid.UUID(str(aid_str))
                    if assigned_ids is not None and aid not in assigned_ids:
                        continue
                    if account_filter and aid not in account_filter:
                        continue
                    rule_acc_ids.append(aid)
                except ValueError:
                    continue
            if not rule_acc_ids:
                continue

            rule_accounts = (
                await db.execute(select(SocialAccount).where(SocialAccount.id.in_(rule_acc_ids)))
            ).scalars().all()
            preview_targets = [
                CalendarTargetItem(
                    social_account_id=a.id,
                    account_name=a.account_name,
                    username=a.username,
                    platform=a.platform,
                    status="SCHEDULED",
                )
                for a in rule_accounts
                if not platform_filter or a.platform in platform_filter
            ]
            if not preview_targets:
                continue

            cur_utc = rule.next_occurrence_at
            cur_date = cur_utc.astimezone(tz).date()
            idx = rule.occurrences_generated + 1
            for _ in range(31):
                if rule.end_type == RecurrenceEndType.END_DATE and rule.end_date and cur_date > rule.end_date:
                    break
                if (
                    rule.end_type == RecurrenceEndType.MAX_OCCURRENCES
                    and rule.max_occurrences
                    and idx > rule.max_occurrences
                ):
                    break
                try:
                    occ_utc, _ = resolve_local_datetime_to_utc(
                        cur_date, rule.publication_time, iana_tz, allow_past=True
                    )
                except ScheduleTimeError:
                    occ_utc = datetime.combine(cur_date, rule.publication_time).replace(tzinfo=tz).astimezone(UTC)

                if occ_utc > end_utc:
                    break
                occ_key = f"{rule.id}:{idx}"
                if occ_utc >= start_utc and occ_key not in seen_occ_keys:
                    local_dt = occ_utc.astimezone(tz)
                    events.append(
                        CalendarEventItem(
                            event_id=f"preview:{occ_key}",
                            job_id=None,
                            post_id=post.id,
                            recurring_rule_id=rule.id,
                            is_preview=True,
                            is_recurring=True,
                            recurrence_frequency=rule.frequency,
                            recurrence_status=rule.status,
                            title=title,
                            caption_preview=caption[:140],
                            full_caption=caption,
                            link_url=rev.link_url,
                            scheduled_for=occ_utc,
                            organization_timezone=iana_tz,
                            local_date=local_dt.strftime("%Y-%m-%d"),
                            local_time=local_dt.strftime("%H:%M"),
                            status="SCHEDULED",
                            approval_status=post.approval_status,
                            author_id=rule.created_by,
                            platforms=list(dict.fromkeys(pt.platform for pt in preview_targets)),
                            target_count=len(preview_targets),
                            targets=preview_targets,
                            can_reschedule=False,
                            can_cancel=False,
                        )
                    )
                cur_date = compute_next_occurrence_local_date(
                    frequency=rule.frequency.value,
                    interval_value=rule.interval_value,
                    start_date=rule.start_date,
                    current_date=cur_date,
                    weekdays=rule.weekdays,
                    monthly_day=rule.monthly_day,
                )
                idx += 1

    events.sort(key=lambda e: e.scheduled_for)
    return CalendarEventsResponse(
        start=start_utc,
        end=end_utc,
        organization_timezone=iana_tz,
        events=events,
        total_events=len(events),
    )


async def get_calendar_summary(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    membership: Membership,
    effective_permissions: set[str],
    start: datetime,
    end: datetime,
    platforms: list[SocialPlatform] | None = None,
    social_account_ids: list[uuid.UUID] | None = None,
    statuses: list[str] | None = None,
    author_ids: list[uuid.UUID] | None = None,
    recurring_only: bool = False,
    search: str | None = None,
    campaign_id: uuid.UUID | None = None,
) -> CalendarSummaryResponse:
    events_res = await get_calendar_events(
        db,
        organization_id=organization_id,
        membership=membership,
        effective_permissions=effective_permissions,
        start=start,
        end=end,
        platforms=platforms,
        social_account_ids=social_account_ids,
        statuses=statuses,
        author_ids=author_ids,
        recurring_only=recurring_only,
        search=search,
        campaign_id=campaign_id,
    )
    unscheduled = await get_unscheduled_drafts(
        db,
        organization_id=organization_id,
        membership=membership,
        page=1,
        page_size=1,
    )
    scheduled = sum(1 for e in events_res.events if e.status == "SCHEDULED")
    published = sum(1 for e in events_res.events if e.status in ("PUBLISHED", "PARTIALLY_PUBLISHED"))
    pending_approval = sum(1 for e in events_res.events if e.approval_status == "PENDING")
    failed = sum(1 for e in events_res.events if e.status in ("FAILED", "VERIFICATION_REQUIRED"))
    recurring = sum(1 for e in events_res.events if e.is_recurring)

    return CalendarSummaryResponse(
        start=events_res.start,
        end=events_res.end,
        organization_timezone=events_res.organization_timezone,
        total=events_res.total_events,
        scheduled=scheduled,
        published=published,
        pending_approval=pending_approval,
        failed=failed,
        drafts=unscheduled.total,
        recurring=recurring,
    )


async def get_unscheduled_drafts(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    membership: Membership,
    search: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> UnscheduledDraftsResponse:
    assigned_ids = await _get_authorized_account_ids(
        db, organization_id=organization_id, membership=membership
    )
    # Exclude any post that has a PublishingJob (scheduled, active, failed, verification_required, etc.)
    # and any post with a PostSchedule.
    has_job_subq = select(PublishingJob.post_id).where(
        PublishingJob.organization_id == organization_id
    )
    has_sched_subq = select(PostSchedule.post_id).where(
        PostSchedule.organization_id == organization_id
    )
    stmt = select(Post).where(
        Post.organization_id == organization_id,
        Post.status.in_(
            [
                PostStatus.DRAFT,
                PostStatus.PENDING_APPROVAL,
                PostStatus.APPROVED,
                PostStatus.REJECTED,
            ]
        ),
        ~Post.id.in_(has_job_subq),
        ~Post.id.in_(has_sched_subq),
    )
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(or_(Post.title.ilike(pattern), Post.base_content.ilike(pattern)))

    posts = (
        await db.execute(stmt.order_by(Post.updated_at.desc()))
    ).scalars().all()

    items: list[UnscheduledDraftItem] = []
    for post in posts:
        pts = (await db.execute(select(PostTarget).where(PostTarget.post_id == post.id))).scalars().all()
        if assigned_ids is not None:
            pts = [pt for pt in pts if pt.social_account_id in assigned_ids]
            if not pts and post.created_by != membership.user_id:
                continue
        acc_ids = [pt.social_account_id for pt in pts]
        accs = (
            (await db.execute(select(SocialAccount).where(SocialAccount.id.in_(acc_ids)))).scalars().all()
            if acc_ids
            else []
        )
        author = await db.get(User, post.created_by) if post.created_by else None
        items.append(
            UnscheduledDraftItem(
                post_id=post.id,
                title=post.title,
                caption_preview=(post.base_content or "")[:140],
                platforms=list(dict.fromkeys(a.platform for a in accs)),
                target_account_ids=acc_ids,
                author_id=post.created_by,
                author_name=author.full_name if author else None,
                status=post.status,
                approval_status=post.approval_status,
                updated_at=post.updated_at,
            )
        )

    total = len(items)
    paged = items[(page - 1) * page_size : page * page_size]
    return UnscheduledDraftsResponse(items=paged, total=total, page=page, page_size=page_size)


async def check_scheduling_conflicts(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    membership: Membership,
    payload: ConflictCheckRequest,
) -> ConflictCheckResponse:
    org = await db.get(Organization, organization_id)
    if org is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")
    iana_tz = org.timezone or "UTC"

    try:
        requested_utc, local_iso = resolve_local_datetime_to_utc(
            payload.scheduled_date,
            payload.scheduled_time,
            iana_tz,
            allow_past=False,
            min_lead_seconds=30,
        )
    except ScheduleTimeError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    assigned_ids = await _get_authorized_account_ids(
        db, organization_id=organization_id, membership=membership
    )
    selected_accounts = (
        await db.execute(
            select(SocialAccount).where(
                SocialAccount.organization_id == organization_id,
                SocialAccount.id.in_(payload.social_account_ids),
            )
        )
    ).scalars().all()

    ext_keys = {
        build_external_target_key(a.platform, a.platform_account_id): a
        for a in selected_accounts
    }
    if not ext_keys:
        return ConflictCheckResponse(
            has_conflicts=False,
            requested_utc=requested_utc,
            local_iso=local_iso,
            organization_timezone=iana_tz,
        )

    win = timedelta(minutes=payload.window_minutes)
    w_start = requested_utc - win
    w_end = requested_utc + win

    stmt = (
        select(PublishingTarget, PublishingJob, Post, SocialAccount)
        .join(PublishingJob, PublishingTarget.publishing_job_id == PublishingJob.id)
        .join(Post, PublishingJob.post_id == Post.id)
        .join(SocialAccount, PublishingTarget.social_account_id == SocialAccount.id)
        .where(
            PublishingJob.organization_id == organization_id,
            PublishingJob.status.in_(
                [
                    PublishingJobStatus.SCHEDULED,
                    PublishingJobStatus.QUEUED,
                    PublishingJobStatus.PUBLISHING,
                    PublishingJobStatus.RETRY_SCHEDULED,
                ]
            ),
            PublishingJob.scheduled_for.is_not(None),
            PublishingJob.scheduled_for >= w_start,
            PublishingJob.scheduled_for <= w_end,
            PublishingTarget.external_target_key.in_(list(ext_keys.keys())),
        )
    )
    if payload.exclude_job_id is not None:
        stmt = stmt.where(PublishingJob.id != payload.exclude_job_id)

    rows = (await db.execute(stmt)).all()
    conflicts: list[ConflictItem] = []
    affected_accounts: set[str] = set()
    for target, job, post, acc in rows:
        if assigned_ids is not None and acc.id not in assigned_ids:
            continue
        affected_accounts.add(f"{acc.platform.value} · {acc.account_name}")
        conflicts.append(
            ConflictItem(
                conflicting_job_id=job.id,
                post_id=post.id,
                post_title=post.title or (post.base_content[:60] if post.base_content else "Scheduled Post"),
                social_account_id=acc.id,
                account_name=acc.account_name,
                platform=acc.platform,
                scheduled_for=job.scheduled_for,
                status=job.status,
            )
        )

    return ConflictCheckResponse(
        has_conflicts=len(conflicts) > 0,
        requested_utc=requested_utc,
        local_iso=local_iso,
        organization_timezone=iana_tz,
        affected_accounts=sorted(affected_accounts),
        overlapping_count=len(conflicts),
        conflicts=conflicts,
    )


async def duplicate_job_post_as_draft(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    job_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    membership: Membership,
    effective_permissions: set[str],
) -> PostResponse:
    job = (
        await db.execute(
            select(PublishingJob).where(
                PublishingJob.id == job_id, PublishingJob.organization_id == organization_id
            )
        )
    ).scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Publishing job not found.")

    post = await db.get(Post, job.post_id)
    rev = await db.get(ContentRevision, job.content_revision_id)
    if post is None or rev is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source post not found.")

    assigned_ids = await _get_authorized_account_ids(
        db, organization_id=organization_id, membership=membership
    )
    pts = (await db.execute(select(PostTarget).where(PostTarget.post_id == post.id))).scalars().all()
    target_inputs = [
        PostTargetInput(
            social_account_id=pt.social_account_id,
            custom_content=pt.custom_content,
            target_metadata=pt.target_metadata or {},
        )
        for pt in pts
        if assigned_ids is None or pt.social_account_id in assigned_ids
    ]

    return await create_post(
        db,
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        membership=membership,
        effective_permissions=effective_permissions,
        payload=PostCreateRequest(
            title=f"{post.title or 'Post'} (Copy)",
            base_content=rev.base_content,
            link_url=rev.link_url,
            media_asset_ids=[uuid.UUID(str(m)) for m in (rev.media_asset_ids or [])],
            platform_overrides=rev.platform_overrides or {},
            account_overrides=rev.account_overrides or {},
            targets=target_inputs,
        ),
    )
