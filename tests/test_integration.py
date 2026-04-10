# rased/tests/test_integration.py
"""Full pipeline integration test: sync → score → analyze → query → export."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from unittest.mock import patch, MagicMock


def _make_posts():
    from app.connectors.base import NormalizedPost
    return [
        NormalizedPost(
            platform_post_id=f"p{i}",
            media_type="photo",
            caption=f"Amazing post #{i} #summer #beach. Link in bio!",
            media_url="http://example.com/img.jpg",
            thumbnail_url="http://example.com/thumb.jpg",
            posted_at="2026-04-10T18:00:00Z",
            metrics={
                "likes":    100 * i,
                "comments": 10  * i,
                "saves":    20  * i,
                "shares":   5   * i,
                "reach":    max(500 * i, 1),
                "impressions": 600 * i,
            },
        )
        for i in range(1, 6)
    ]


def test_full_pipeline(tmp_path):
    db_path = str(tmp_path / "rased.db")
    from app.db import init_db, get_db
    init_db(db_path)
    db = get_db(db_path)

    # Seed
    db.execute("INSERT INTO clients (name,score_weights) VALUES ('Acme','{}')")
    db.execute("""INSERT INTO social_accounts
        (client_id,platform,handle,account_id,access_token)
        VALUES (1,'instagram','@acme','acc1','tok')""")
    db.commit()

    mock_connector = MagicMock()
    mock_connector.get_posts.return_value = _make_posts()

    # Patch image fetch to return black 1x1 JPEG
    import io
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (1,1), (10,10,10)).save(buf, format="JPEG")
    fake_img_bytes = buf.getvalue()

    with patch("app.core.scheduler._make_connector", return_value=mock_connector), \
         patch("app.core.visual.requests.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.raise_for_status = MagicMock()
        mock_resp.content = fake_img_bytes
        mock_get.return_value = mock_resp

        from app.core.scheduler import sync_account
        sync_account(account_id=1, db_path=db_path)

    # Verify posts saved
    count = db.execute("SELECT COUNT(*) FROM posts").fetchone()[0]
    assert count == 5, f"Expected 5 posts, got {count}"

    # Verify metrics saved
    metric_count = db.execute("SELECT COUNT(*) FROM post_metrics").fetchone()[0]
    assert metric_count == 5

    # Verify analysis saved
    analysis_count = db.execute("SELECT COUNT(*) FROM post_analysis").fetchone()[0]
    assert analysis_count == 5

    # Verify scoring
    scores = db.execute("SELECT composite_score FROM post_metrics ORDER BY composite_score DESC").fetchall()
    values = [r[0] for r in scores]
    assert values == sorted(values, reverse=True)
    assert all(v > 0 for v in values)

    # Verify engine queries work
    from app.tools.analytics.engine import get_top_posts, get_overview
    top = get_top_posts(db, client_id=1, limit=3)
    assert len(top) == 3
    assert top[0]["composite_score"] >= top[1]["composite_score"]

    ov = get_overview(db, client_id=1)
    assert ov["total_posts"] == 5
    assert ov["avg_engagement_rate"] > 0

    # Verify exports work
    from app.core.exports import export_csv, export_json, export_excel, export_pdf
    assert export_csv(top)[:1] == b"c"   # starts with 'caption' header
    assert json.loads(export_json(top))
    assert export_excel(top)[:4] == b"PK\x03\x04"
    assert export_pdf(top, "Acme")[:4] == b"%PDF"

    db.close()
    print("Integration test PASSED — full pipeline verified")
