import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

def test_normalized_post_defaults():
    from app.connectors.base import NormalizedPost
    p = NormalizedPost(
        platform_post_id="123",
        media_type="reel",
        caption="hello",
        media_url="http://example.com/v.mp4",
        thumbnail_url="http://example.com/t.jpg",
        posted_at="2026-04-10T18:00:00Z",
    )
    assert p.metrics == {}
    assert p.platform_post_id == "123"

def test_abstract_connector_cannot_instantiate():
    import pytest
    from app.connectors.base import AbstractConnector
    with pytest.raises(TypeError):
        AbstractConnector()
