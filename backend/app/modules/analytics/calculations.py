from collections.abc import Sequence


def safe_engagement_rate(
    total_engagements: float | None,
    impressions: float | None,
) -> float | None:
    """Compute (total eligible engagements / impressions) * 100, returning None on zero/missing."""
    if total_engagements is None or impressions is None or impressions <= 0:
        return None
    return round((total_engagements / impressions) * 100.0, 2)


def safe_ctr(clicks: float | None, impressions: float | None) -> float | None:
    """Compute (clicks / impressions) * 100, returning None on zero/missing."""
    if clicks is None or impressions is None or impressions <= 0:
        return None
    return round((clicks / impressions) * 100.0, 2)


def safe_follower_growth(
    starting_followers: float | None,
    ending_followers: float | None,
) -> float | None:
    """Compute Ending follower count - Starting follower count without fabricating missing points."""
    if starting_followers is None or ending_followers is None:
        return None
    return ending_followers - starting_followers


def safe_percentage_change(
    current: float | None,
    previous: float | None,
) -> float | None:
    """Compute ((Current - Previous) / Previous) * 100, returning None when denominator is zero/missing."""
    if current is None or previous is None or previous == 0:
        return None
    return round(((current - previous) / abs(previous)) * 100.0, 2)


def safe_publishing_success_rate(
    successful_terminal: int,
    eligible_terminal: int,
) -> float | None:
    """Compute (Successful terminal targets / Eligible terminal targets) * 100."""
    if eligible_terminal <= 0:
        return None
    return round((successful_terminal / eligible_terminal) * 100.0, 2)


def sum_nullable(values: Sequence[float | None]) -> float | None:
    """Sum non-None values; return None if every value is None (never fabricate 0)."""
    present = [v for v in values if v is not None]
    if not present:
        return None
    return float(sum(present))


def latest_cumulative_value(dated_values: Sequence[tuple[object, float | None]]) -> float | None:
    """Return the latest non-None value for cumulative/point-in-time metrics (never sum across dates)."""
    valid = [(d, v) for d, v in dated_values if v is not None]
    if not valid:
        return None
    valid.sort(key=lambda item: item[0])
    return float(valid[-1][1])


def total_engagements_from_components(
    *,
    likes: float | None = None,
    comments: float | None = None,
    shares: float | None = None,
    saves: float | None = None,
    clicks: float | None = None,
) -> float | None:
    """Compute total engagements from available engagement components."""
    return sum_nullable([likes, comments, shares, saves, clicks])
