"""TikTok API connector (Research API / Content Posting API v2)."""
import logging
import requests
from datetime import datetime, timezone
from app.connectors.base import AbstractConnector, NormalizedPost

logger = logging.getLogger(__name__)

_BASE         = "https://open.tiktokapis.com/v2"
_USER_FIELDS  = "display_name,avatar_url,username"
_VIDEO_FIELDS = ("id,video_description,cover_image_url,share_url,"
                 "create_time,like_count,comment_count,share_count,view_count")

class TikTokConnector(AbstractConnector):
    def __init__(self, access_token: str):
        self._token = access_token

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self._token}",
            "Content-Type":  "application/json",
        }

    def validate_token(self) -> bool:
        try:
            r = requests.get(
                f"{_BASE}/user/info/",
                headers=self._headers(),
                params={"fields": _USER_FIELDS},
                timeout=15,
            )
            if r.status_code != 200:
                return False
            data = r.json()
            return data.get("error", {}).get("code") == "ok"
        except Exception as exc:
            logger.warning("[TikTok] validate_token error: %s", exc)
            return False

    def get_account_info(self) -> dict:
        try:
            r = requests.get(
                f"{_BASE}/user/info/",
                headers=self._headers(),
                params={"fields": _USER_FIELDS},
                timeout=15,
            )
            if r.status_code != 200:
                return {"id": "", "username": "", "platform": "tiktok", "picture": ""}
            data = r.json().get("data", {}).get("user", {})
            return {
                "id":       data.get("union_id", ""),
                "username": data.get("username", data.get("display_name", "")),
                "platform": "tiktok",
                "picture":  data.get("avatar_url", ""),
            }
        except Exception as exc:
            logger.warning("[TikTok] get_account_info error: %s", exc)
            return {"id": "", "username": "", "platform": "tiktok", "picture": ""}

    def get_posts(self, limit: int = 50, since: datetime | None = None) -> list[NormalizedPost]:
        body = {
            "max_count": min(limit, 20),
            "fields":    _VIDEO_FIELDS,
        }
        try:
            r = requests.post(
                f"{_BASE}/video/list/",
                headers=self._headers(),
                json=body,
                timeout=20,
            )
            if r.status_code != 200:
                logger.warning("[TikTok] get_posts failed: %s", r.text)
                return []
            data = r.json()
            if data.get("error", {}).get("code") != "ok":
                return []
        except Exception as exc:
            logger.warning("[TikTok] get_posts network error: %s", exc)
            return []

        posts = []
        for v in data["data"].get("videos", []):
            try:
                posted_at = datetime.fromtimestamp(
                    v.get("create_time", 0), tz=timezone.utc
                ).strftime("%Y-%m-%dT%H:%M:%SZ")
                posts.append(NormalizedPost(
                    platform_post_id = v["id"],
                    media_type       = "video",
                    caption          = v.get("video_description", "") or "",
                    media_url        = v.get("share_url", "") or "",
                    thumbnail_url    = v.get("cover_image_url", "") or "",
                    posted_at        = posted_at,
                    metrics          = {
                        "likes":       v.get("like_count", 0),
                        "comments":    v.get("comment_count", 0),
                        "shares":      v.get("share_count", 0),
                        "saves":       0,
                        "reach":       v.get("view_count", 0),
                        "impressions": v.get("view_count", 0),
                    },
                ))
            except Exception as exc:
                logger.warning("[TikTok] skip video %s: %s", v.get("id"), exc)
        return posts

    def get_insights(self, post_id: str) -> dict:
        # TikTok v2 Research API does not expose a per-post insight endpoint.
        # Metrics are embedded in the get_posts() response.
        return {}
