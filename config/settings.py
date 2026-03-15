"""
Centralized configuration for SentinelStream.

Loads settings from environment variables (.env file) with sensible defaults
so the platform can run in demo mode out-of-the-box.
"""

import os
from dataclasses import dataclass, field
from typing import List
from dotenv import load_dotenv

# Load .env file if present
load_dotenv()


@dataclass
class RedditConfig:
    """Reddit API configuration."""
    client_id: str = os.getenv("REDDIT_CLIENT_ID", "")
    client_secret: str = os.getenv("REDDIT_CLIENT_SECRET", "")
    user_agent: str = os.getenv("REDDIT_USER_AGENT", "SentinelStream/1.0")

    @property
    def is_configured(self) -> bool:
        return bool(self.client_id and self.client_secret)


@dataclass
class TwitterConfig:
    """Twitter/X API configuration."""
    bearer_token: str = os.getenv("TWITTER_BEARER_TOKEN", "")
    api_key: str = os.getenv("TWITTER_API_KEY", "")
    api_secret: str = os.getenv("TWITTER_API_SECRET", "")

    @property
    def is_configured(self) -> bool:
        return bool(self.bearer_token)


@dataclass
class Settings:
    """Master settings object for the entire platform."""

    # --- API Configs ---
    reddit: RedditConfig = field(default_factory=RedditConfig)
    twitter: TwitterConfig = field(default_factory=TwitterConfig)

    # --- General ---
    keywords: List[str] = field(default_factory=lambda: [
        kw.strip()
        for kw in os.getenv("KEYWORDS", "Tesla,Bitcoin,AI").split(",")
    ])
    data_source: str = os.getenv("DATA_SOURCE", "demo")
    sentiment_model: str = os.getenv("SENTIMENT_MODEL", "vader")

    # --- Database ---
    database_path: str = os.getenv("DATABASE_PATH", "data/sentinelstream.db")

    # --- Pipeline ---
    queue_max_size: int = int(os.getenv("QUEUE_MAX_SIZE", "10000"))
    batch_size: int = int(os.getenv("BATCH_SIZE", "10"))
    collection_interval: float = float(os.getenv("COLLECTION_INTERVAL", "5"))

    # --- Dashboard ---
    dashboard_refresh_seconds: int = int(os.getenv("DASHBOARD_REFRESH_SECONDS", "3"))

    def summary(self) -> str:
        """Return a human-readable summary of active settings."""
        lines = [
            "╔══════════════════════════════════════════════╗",
            "║       SentinelStream — Configuration         ║",
            "╚══════════════════════════════════════════════╝",
            f"  Data Source      : {self.data_source}",
            f"  Keywords         : {', '.join(self.keywords)}",
            f"  Sentiment Model  : {self.sentiment_model}",
            f"  Database         : {self.database_path}",
            f"  Queue Size       : {self.queue_max_size}",
            f"  Reddit API       : {'✓ configured' if self.reddit.is_configured else '✗ not configured'}",
            f"  Twitter API      : {'✓ configured' if self.twitter.is_configured else '✗ not configured'}",
        ]
        return "\n".join(lines)
