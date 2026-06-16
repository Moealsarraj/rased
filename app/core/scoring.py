"""Pure engagement scoring functions — no side effects, fully testable."""

_DEFAULT_WEIGHTS = {"likes": 1, "comments": 3, "saves": 5, "shares": 4}

def compute_score(metrics: dict, weights: dict) -> float:
    """Weighted composite engagement score normalized by reach.

    score = (likes*w1 + comments*w2 + saves*w3 + shares*w4) / reach
    """
    reach = metrics.get("reach", 0)
    if reach == 0:
        return 0.0
    w = {**_DEFAULT_WEIGHTS, **weights}
    return (
        metrics.get("likes",    0) * w["likes"] +
        metrics.get("comments", 0) * w["comments"] +
        metrics.get("saves",    0) * w["saves"] +
        metrics.get("shares",   0) * w["shares"]
    ) / reach

def compute_engagement_rate(metrics: dict) -> float:
    """Standard engagement rate = (likes+comments+saves+shares) / reach * 100."""
    reach = metrics.get("reach", 0)
    if reach == 0:
        return 0.0
    return (
        metrics.get("likes",    0) +
        metrics.get("comments", 0) +
        metrics.get("saves",    0) +
        metrics.get("shares",   0)
    ) / reach * 100
