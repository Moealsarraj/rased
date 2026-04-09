import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from unittest.mock import patch, MagicMock

def test_call_ai_no_provider():
    from app.core import ai as ai_mod
    original = ai_mod._AI_AVAILABLE
    ai_mod._AI_AVAILABLE = False
    try:
        result = ai_mod.analyze_post_with_ai({"caption": "hi"}, None, "free")
        assert result is None
    finally:
        ai_mod._AI_AVAILABLE = original

def test_analyze_premium_with_api_key():
    from app.core import ai as ai_mod
    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json.return_value = {
        "choices": [{"message": {"content":
            '{"visual_summary": "bold colors", "why_it_worked": {"key": "warm tones"}}'
        }}]
    }
    with patch("app.core.ai.requests.post", return_value=mock_resp):
        result = ai_mod.analyze_post_with_ai(
            {"caption": "hello", "media_url": "http://ex.com/img.jpg",
             "posted_at": "", "likes": 0, "comments": 0, "saves": 0, "shares": 0, "reach": 0},
            {"provider": "openai", "key": "sk-test"},
            "premium",
        )
    assert result is not None
    assert isinstance(result, dict)
