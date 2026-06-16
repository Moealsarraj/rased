import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

def test_compute_score_basic():
    from app.core.scoring import compute_score
    metrics = {"likes": 100, "comments": 10, "saves": 20, "shares": 5, "reach": 1000}
    weights = {"likes": 1, "comments": 3, "saves": 5, "shares": 4}
    # (100*1 + 10*3 + 20*5 + 5*4) / 1000 = (100+30+100+20)/1000 = 0.25
    assert abs(compute_score(metrics, weights) - 0.25) < 1e-9

def test_compute_score_zero_reach():
    from app.core.scoring import compute_score
    assert compute_score({"reach": 0}, {}) == 0.0

def test_compute_engagement_rate():
    from app.core.scoring import compute_engagement_rate
    metrics = {"likes": 100, "comments": 10, "saves": 20, "shares": 5, "reach": 1000}
    # (100+10+20+5) / 1000 * 100 = 13.5
    assert abs(compute_engagement_rate(metrics) - 13.5) < 1e-9

def test_compute_engagement_rate_zero_reach():
    from app.core.scoring import compute_engagement_rate
    assert compute_engagement_rate({"reach": 0}) == 0.0
