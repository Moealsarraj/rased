import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

def test_basic_analysis():
    from app.core.caption import analyze_caption
    result = analyze_caption("Love this! #summer #beach Great deal. Link in bio!")
    assert result["caption_length"] > 0
    assert result["hashtag_count"] == 2
    assert result["has_cta"] is True

def test_emoji_count():
    from app.core.caption import analyze_caption
    result = analyze_caption("Hello 🌟 World 🎉")
    assert result["emoji_count"] == 2

def test_empty_caption():
    from app.core.caption import analyze_caption
    result = analyze_caption("")
    assert result["caption_length"] == 0
    assert result["hashtag_count"] == 0
    assert result["has_cta"] is False
    assert result["caption_sentiment"] == "neutral"

def test_sentiment_positive():
    from app.core.caption import analyze_caption
    result = analyze_caption("Amazing wonderful beautiful day!")
    assert result["caption_sentiment"] in ("positive", "neutral")
