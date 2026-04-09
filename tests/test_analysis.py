import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from unittest.mock import patch

def test_analyze_post_free_tier():
    from app.core.analysis import analyze_post, AnalysisResult
    post = {
        "caption": "Amazing sunset #beach #summer",
        "media_url": None,
        "thumbnail_url": None,
        "posted_at": "2026-04-10T18:00:00Z",
        "likes": 100, "comments": 10, "saves": 20, "shares": 5, "reach": 500,
    }
    with patch("app.core.analysis.analyze_image_url", return_value={
        "color_palette": [], "brightness": 120.0, "contrast": 30.0,
        "composition_notes": "portrait format; warm tones"
    }):
        result = analyze_post(post, api_key_row=None)
    assert isinstance(result, AnalysisResult)
    assert result.tier == "free"
    assert result.hashtag_count == 2
    assert result.brightness == 120.0

def test_analyze_post_to_db_dict():
    from app.core.analysis import analyze_post
    post = {"caption": "hi", "media_url": None, "thumbnail_url": None, "posted_at": "",
            "likes": 0, "comments": 0, "saves": 0, "shares": 0, "reach": 0}
    with patch("app.core.analysis.analyze_image_url", return_value={
        "color_palette": [[255, 0, 0]], "brightness": 100.0,
        "contrast": 20.0, "composition_notes": "square"
    }):
        result = analyze_post(post, None)
    db = result.to_db_dict()
    assert isinstance(db["color_palette"], str)   # JSON encoded
    assert isinstance(db["has_cta"], int)          # 0 or 1
