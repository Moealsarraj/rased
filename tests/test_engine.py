import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

def _seed(db, n=5):
    db.execute("INSERT INTO clients (name, score_weights) VALUES ('C1', '{}')")
    db.execute("""INSERT INTO social_accounts
        (client_id, platform, handle, account_id, access_token)
        VALUES (1, 'instagram', '@t', 'a1', 'tok')""")
    for i in range(n):
        db.execute("""INSERT INTO posts
            (account_id, platform_post_id, media_type, caption,
             media_url, thumbnail_url, posted_at)
            VALUES (1, ?, 'photo', ?, 'url', 'thumb', '2026-04-10T00:00:00Z')""",
            (f"p{i}", f"cap{i}"))
        db.execute("""INSERT INTO post_metrics
            (post_id, likes, comments, saves, shares, reach,
             impressions, engagement_rate, composite_score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (i + 1, i * 10, i, i * 2, i, max(i * 100, 1),
             i * 120, float(i), i * 0.5))
    db.commit()

def test_get_top_posts(tmp_path):
    db_path = str(tmp_path / "r.db")
    from app.db import init_db, get_db
    init_db(db_path)
    db = get_db(db_path)
    _seed(db)
    from app.tools.analytics.engine import get_top_posts
    posts = get_top_posts(db, client_id=1, limit=3)
    assert len(posts) == 3
    scores = [p["composite_score"] for p in posts]
    assert scores == sorted(scores, reverse=True)

def test_get_overview(tmp_path):
    db_path = str(tmp_path / "r.db")
    from app.db import init_db, get_db
    init_db(db_path)
    db = get_db(db_path)
    _seed(db)
    from app.tools.analytics.engine import get_overview
    ov = get_overview(db, client_id=1)
    assert "avg_engagement_rate" in ov
    assert "total_posts" in ov
    assert ov["total_posts"] == 5
