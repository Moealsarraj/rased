"""Instagram Graph API connector."""
import logging
import requests
from datetime import datetime
from app.connectors.base import AbstractConnector, NormalizedPost

logger = logging.getLogger(__name__)

_BASE = "https://graph.instagram.com/v19.0"
_MEDIA_FIELDS = "id,media_type,caption,media_url,thumbnail_url,timestamp"
_INSIGHT_METRICS = "likes,comments,shares,saved,reach,impressions"

_MEDIA_TYPE_MAP = {
    "IMAGE":          "photo",
    "VIDEO":          "video",
    "REEL":           "reel",
    "CAROUSEL_ALBUM": "carousel",
}

class InstagramConnector(AbstractConnector):
    def __init__(self, access_token: str):
        self._token = access_token

    def _get(self, path: str, **params):
        params["access_token"] = self._token
        r = requests.get(f"{_BASE}/{path}", params=params, timeout=15)
        return r.status_code, r.json()

    def validate_token(self) -> bool:
        code, data = self._get("me", fields="id,name")
        return code == 200 and "error" not in data

    def get_account_info(self) -> dict:
        code, data = self._get("me", fields="id,username,name,profile_picture_url")
        if code != 200:
            logger.warning("[IG] get_account_info failed: %s", data)
            return {"id": "", "username": "", "platform": "instagram", "picture": ""}
        return {
            "id":       data.get("id", ""),
            "username": data.get("username", data.get("name", "")),
            "platform": "instagram",
            "picture":  data.get("profile_picture_url", ""),
        }

    def get_posts(self, limit: int = 50, since: datetime | None = None) -> list[NormalizedPost]:
        params = {"fields": _MEDIA_FIELDS, "limit": limit}
        if since:
            params["since"] = int(since.timestamp())
        code, data = self._get("me/media", **params)
        if code != 200:
            logger.warning("[IG] get_posts failed: %s", data)
            return []

        posts = []
        for item in data.get("data", []):
            insights = self.get_insights(item["id"])
            posts.append(NormalizedPost(
                platform_post_id = item["id"],
                media_type       = _MEDIA_TYPE_MAP.get(item.get("media_type", "IMAGE"), "photo"),
                caption          = item.get("caption", "") or "",
                media_url        = item.get("media_url", "") or "",
                thumbnail_url    = item.get("thumbnail_url", "") or "",
                posted_at        = item.get("timestamp", ""),
                metrics          = insights,
            ))
        return posts

    def get_insights(self, post_id: str) -> dict:
        _empty = {k: 0 for k in ["likes", "comments", "shares", "saves", "reach", "impressions"]}
        try:
            code, data = self._get(
                f"{post_id}/insights",
                metric=_INSIGHT_METRICS,
                period="lifetime",
            )
        except Exception as exc:
            logger.warning("[IG] get_insights(%s) network error: %s", post_id, exc)
            return _empty
        if code != 200:
            return _empty
        out = {}
        for entry in data.get("data", []):
            name = entry["name"]
            val  = entry.get("values", [{}])[0].get("value", 0)
            key  = "saves" if name == "saved" else name
            out[key] = int(val)
        return out
