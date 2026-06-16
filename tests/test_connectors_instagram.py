import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from unittest.mock import patch, MagicMock

def _make_connector():
    from app.connectors.instagram import InstagramConnector
    return InstagramConnector("fake-token")

def test_validate_token_true():
    c = _make_connector()
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"id": "123", "name": "Test"}
    with patch("app.connectors.instagram.requests.get", return_value=mock_resp):
        assert c.validate_token() is True

def test_validate_token_false_on_error():
    c = _make_connector()
    mock_resp = MagicMock()
    mock_resp.status_code = 400
    mock_resp.json.return_value = {"error": {"message": "bad token"}}
    with patch("app.connectors.instagram.requests.get", return_value=mock_resp):
        assert c.validate_token() is False

def test_get_posts_returns_normalized():
    c = _make_connector()
    posts_resp = MagicMock()
    posts_resp.status_code = 200
    posts_resp.json.return_value = {
        "data": [{
            "id": "p1",
            "media_type": "IMAGE",
            "caption": "Hello world",
            "media_url": "http://example.com/img.jpg",
            "thumbnail_url": "",
            "timestamp": "2026-04-10T18:00:00+0000",
        }]
    }
    insights_resp = MagicMock()
    insights_resp.status_code = 200
    insights_resp.json.return_value = {
        "data": [
            {"name": "likes", "values": [{"value": 100}]},
            {"name": "comments", "values": [{"value": 10}]},
            {"name": "shares", "values": [{"value": 5}]},
            {"name": "saved", "values": [{"value": 20}]},
            {"name": "reach", "values": [{"value": 500}]},
            {"name": "impressions", "values": [{"value": 600}]},
        ]
    }
    with patch("app.connectors.instagram.requests.get",
               side_effect=[posts_resp, insights_resp]):
        posts = c.get_posts(limit=1)
    assert len(posts) == 1
    p = posts[0]
    assert p.platform_post_id == "p1"
    assert p.media_type == "photo"
    assert p.metrics["likes"] == 100
    assert p.metrics["reach"] == 500
