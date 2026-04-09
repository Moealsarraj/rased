"""Analysis orchestrator — combines visual, caption, and AI signals into AnalysisResult."""
import json
import logging
from dataclasses import dataclass, field

from app.core.visual   import analyze_image_url
from app.core.caption  import analyze_caption
from app.core.ai       import analyze_post_with_ai

logger = logging.getLogger(__name__)

@dataclass
class AnalysisResult:
    tier:              str        = "free"
    provider:          str | None = None
    color_palette:     list       = field(default_factory=list)
    brightness:        float      = 0.0
    contrast:          float      = 0.0
    composition_notes: str        = ""
    caption_sentiment: str        = "neutral"
    caption_length:    int        = 0
    hashtag_count:     int        = 0
    emoji_count:       int        = 0
    has_cta:           bool       = False
    audio_type:        str | None = None
    audio_energy:      str | None = None
    visual_summary:    str | None = None
    why_it_worked:     dict | None = None

    def to_db_dict(self) -> dict:
        return {
            "tier":              self.tier,
            "provider":          self.provider,
            "color_palette":     json.dumps(self.color_palette),
            "brightness":        self.brightness,
            "contrast":          self.contrast,
            "composition_notes": self.composition_notes,
            "caption_sentiment": self.caption_sentiment,
            "caption_length":    self.caption_length,
            "hashtag_count":     self.hashtag_count,
            "emoji_count":       self.emoji_count,
            "has_cta":           int(self.has_cta),
            "audio_type":        self.audio_type,
            "audio_energy":      self.audio_energy,
            "visual_summary":    self.visual_summary,
            "why_it_worked":     json.dumps(self.why_it_worked) if self.why_it_worked else None,
        }

def analyze_post(post: dict, api_key_row: dict | None) -> AnalysisResult:
    """Orchestrate all analysis for one post. Returns AnalysisResult.

    post dict expected keys:
      caption, media_url, thumbnail_url, posted_at,
      likes, comments, saves, shares, reach
    api_key_row: dict with provider + key for premium AI, or None for free tier
    """
    url    = post.get("thumbnail_url") or post.get("media_url")
    visual = analyze_image_url(url)
    cap    = analyze_caption(post.get("caption", "") or "")

    tier = "premium" if api_key_row else "free"
    ai   = analyze_post_with_ai(post, api_key_row, tier)

    return AnalysisResult(
        tier              = tier,
        provider          = (api_key_row.get("provider") if api_key_row else None),
        color_palette     = visual["color_palette"],
        brightness        = visual["brightness"],
        contrast          = visual["contrast"],
        composition_notes = visual["composition_notes"],
        caption_sentiment = cap["caption_sentiment"],
        caption_length    = cap["caption_length"],
        hashtag_count     = cap["hashtag_count"],
        emoji_count       = cap["emoji_count"],
        has_cta           = cap["has_cta"],
        visual_summary    = ai.get("visual_summary") if ai else None,
        why_it_worked     = ai.get("why_it_worked")  if ai else None,
    )
