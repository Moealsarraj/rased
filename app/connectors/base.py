"""Base connector interface for all social media platforms."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class NormalizedPost:
    platform_post_id: str
    media_type: str          # photo | video | reel | carousel
    caption: str
    media_url: str
    thumbnail_url: str
    posted_at: str           # ISO 8601 UTC string
    metrics: dict = field(default_factory=dict)
    # Expected metric keys: likes, comments, shares, saves, reach, impressions


class AbstractConnector(ABC):
    """All platform connectors implement this interface.
    Adding a new platform = one new subclass, zero downstream changes."""

    @abstractmethod
    def validate_token(self) -> bool:
        """Returns True if the stored access token is still valid."""
        ...

    @abstractmethod
    def get_account_info(self) -> dict:
        """Returns dict with at least: id (str), username (str), platform (str)."""
        ...

    @abstractmethod
    def get_posts(self, limit: int = 50, since: datetime | None = None) -> list[NormalizedPost]:
        """Fetch posts. since = datetime cutoff (fetch only newer posts)."""
        ...

    @abstractmethod
    def get_insights(self, post_id: str) -> dict:
        """Fetch engagement metrics for a single post.
        Returns dict with: likes, comments, shares, saves, reach, impressions."""
        ...
