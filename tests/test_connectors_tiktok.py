import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from unittest.mock import patch, MagicMock

def _make_connector():
    from app.connectors.tiktok import TikTokConnector
    return TikTokConnector("fake-token")

def test_validate_token_true():
    c = _make_connector()
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "data": {"user": {"display_name": "Test"}},
        "error": {"code": "ok"}
    }
    with patch("app.connectors.tiktok.requests.get", return_value=mock_resp):
        assert c.validate_token() is True

def test_get_posts_returns_normalized():
    c = _make_connector()
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "data": {
            "videos": [{
                "id": "v1",
                "video_description": "My TikTok",
                "cover_image_url": "http://example.com/cover.jpg",
                "share_url": "http://tiktok.com/v1",
                "create_time": 1712768400,
                "like_count": 200,
                "comment_count": 30,
                "share_count": 15,
                "view_count": 5000,
            }]
        },
        "error": {"code": "ok"}
    }
    with patch("app.connectors.tiktok.requests.post", return_value=mock_resp):
        posts = c.get_posts(limit=1)
    assert len(posts) == 1
    p = posts[0]
    assert p.platform_post_id == "v1"
    assert p.media_type == "video"
    assert p.metrics["likes"] == 200
    assert p.metrics["reach"] == 5000
