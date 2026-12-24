import calendar
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class ScheduleTimeError(ValueError):
    """Raised when a local scheduled date/time is invalid, past, nonexistent, or ambiguous."""


def get_zoneinfo(iana_timezone: str) -> ZoneInfo:
    """Validate and return a ZoneInfo object for an IANA timezone string."""
    try:
        return ZoneInfo(iana_timezone)
    except (ZoneInfoNotFoundError, KeyError, ValueError) as exc:
        raise ScheduleTimeError(f"Invalid IANA timezone: {iana_timezone}") from exc


def resolve_local_datetime_to_utc(
    local_date: date,
    local_time: time,
    iana_timezone: str,
    *,
    allow_past: bool = False,
    min_lead_seconds: int = 0,
    now_utc: datetime | None = None,
) -> tuple[datetime, str]:
    """Convert a naive local date + time in an IANA timezone to UTC with explicit DST checks.

    - Rejects nonexistent local times (e.g. 02:30 during spring-forward DST gap).
    - Rejects ambiguous local times (e.g. 01:30 during fall-back DST overlap) unless disambiguated.
    - Rejects past timestamps relative to `now_utc`.
    """
    tz = get_zoneinfo(iana_timezone)
    naive = datetime.combine(local_date, local_time.replace(tzinfo=None))

    dt_fold0 = naive.replace(tzinfo=tz, fold=0)
    dt_fold1 = naive.replace(tzinfo=tz, fold=1)

    utc0 = dt_fold0.astimezone(UTC)
    utc1 = dt_fold1.astimezone(UTC)

    # Check nonexistent time (spring-forward gap): round-trip back to local differs from input
    roundtrip0 = utc0.astimezone(tz).replace(tzinfo=None)
    if roundtrip0 != naive:
        raise ScheduleTimeError(
            f"The local time {naive.strftime('%Y-%m-%d %H:%M')} does not exist in "
            f"{iana_timezone} due to a daylight-saving time transition."
        )

    # Check ambiguous time (fall-back overlap): fold=0 and fold=1 map to different UTC instants
    if utc0 != utc1:
        raise ScheduleTimeError(
            f"The local time {naive.strftime('%Y-%m-%d %H:%M')} is ambiguous in "
            f"{iana_timezone} due to a daylight-saving fallback transition. Please choose a different time."
        )

    current = now_utc or datetime.now(UTC)
    if not allow_past and utc0 <= current + timedelta(seconds=min_lead_seconds):
        raise ScheduleTimeError(
            f"Scheduled time must be in the future for {iana_timezone}."
        )

    return utc0, dt_fold0.isoformat()


def compute_next_occurrence_local_date(
    *,
    frequency: str,
    interval_value: int,
    start_date: date,
    current_date: date,
    weekdays: list[int] | None = None,
    monthly_day: int | None = None,
) -> date:
    """Compute the next local date for a recurring rule.

    Monthly policy: If `monthly_day` (e.g. 31) does not exist in the target month
    (e.g. February or 30-day months), it clamps to the last valid day of that month.
    """
    step = max(int(interval_value), 1)
    if frequency == "DAILY":
        return current_date + timedelta(days=step)

    if frequency == "WEEKLY":
        target_days = sorted({d for d in (weekdays or []) if 0 <= d <= 6})
        if not target_days:
            target_days = [start_date.weekday()]
        # Search forward day-by-day respecting week interval from start_date's week
        start_week_monday = start_date - timedelta(days=start_date.weekday())
        candidate = current_date + timedelta(days=1)
        for _ in range(366 * step):
            cand_monday = candidate - timedelta(days=candidate.weekday())
            weeks_diff = (cand_monday - start_week_monday).days // 7
            if weeks_diff % step == 0 and candidate.weekday() in target_days:
                return candidate
            candidate += timedelta(days=1)
        return current_date + timedelta(weeks=step)

    if frequency == "MONTHLY":
        desired_day = monthly_day or start_date.day
        total_months = (current_date.year * 12 + (current_date.month - 1)) + step
        target_year = total_months // 12
        target_month = (total_months % 12) + 1
        last_day = calendar.monthrange(target_year, target_month)[1]
        return date(target_year, target_month, min(desired_day, last_day))

    raise ValueError(f"Unsupported recurrence frequency: {frequency}")
