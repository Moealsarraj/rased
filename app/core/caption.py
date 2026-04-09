"""Caption NLP analysis: sentiment, hashtags, emoji, CTA detection."""
import re
import unicodedata

try:
    from textblob import TextBlob
    _TEXTBLOB = True
except ImportError:
    _TEXTBLOB = False

_HASHTAG_RE = re.compile(r"#\w+")
_CTA_TERMS  = re.compile(
    r"\b(link in bio|swipe up|shop now|buy now|click|order|dm us|comment below|"
    r"tag a friend|share this|follow|subscribe|visit|get yours|limited|hurry)\b",
    re.IGNORECASE,
)

def _count_emoji(text: str) -> int:
    return sum(1 for c in text
               if unicodedata.category(c) in ("So", "Sm") or
               ("\U0001F300" <= c <= "\U0001FAFF"))

def analyze_caption(caption: str) -> dict:
    """Analyse a post caption and return NLP signals."""
    if not caption:
        return {
            "caption_sentiment": "neutral",
            "caption_length":    0,
            "hashtag_count":     0,
            "emoji_count":       0,
            "has_cta":           False,
        }

    hashtags     = _HASHTAG_RE.findall(caption)
    clean_text   = _HASHTAG_RE.sub("", caption).strip()
    emoji_count  = _count_emoji(caption)
    has_cta      = bool(_CTA_TERMS.search(caption))

    sentiment = "neutral"
    if _TEXTBLOB and clean_text:
        polarity = TextBlob(clean_text).sentiment.polarity
        if polarity > 0.1:
            sentiment = "positive"
        elif polarity < -0.1:
            sentiment = "negative"

    return {
        "caption_sentiment": sentiment,
        "caption_length":    len(caption),
        "hashtag_count":     len(hashtags),
        "emoji_count":       emoji_count,
        "has_cta":           has_cta,
    }
