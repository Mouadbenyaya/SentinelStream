"""
Abstract base class for all data collectors.

Every data source (Reddit, Twitter, Demo) implements this interface
so the streaming pipeline can treat them uniformly.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import AsyncIterator, List, Optional
import logging

logger = logging.getLogger(__name__)


@dataclass
class Post:
    """Standardised representation of a social-media post."""
    text: str
    timestamp: datetime
    source: str              # "reddit", "twitter", "demo"
    keyword: str             # The keyword that matched
    author: Optional[str] = None
    post_id: Optional[str] = None
    url: Optional[str] = None
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "timestamp": self.timestamp.isoformat(),
            "source": self.source,
            "keyword": self.keyword,
            "author": self.author,
            "post_id": self.post_id,
            "url": self.url,
            "metadata": self.metadata,
        }


class BaseCollector(ABC):
    """
    Abstract collector interface.

    Subclasses must implement:
      • connect()           – establish API connection
      • collect(keywords)   – async generator yielding Post objects
    """

    def __init__(self, name: str = "base"):
        self.name = name
        self.is_connected: bool = False
        self._rate_limit_remaining: int = -1
        self.logger = logging.getLogger(f"collector.{name}")

    @abstractmethod
    async def connect(self) -> None:
        """Initialise the API connection."""
        ...

    @abstractmethod
    async def collect(self, keywords: List[str]) -> AsyncIterator[Post]:
        """
        Continuously yield Post objects matching the given keywords.
        Must handle rate-limits internally (back-off & retry).
        """
        ...

    async def handle_rate_limit(self, wait_seconds: float = 60.0) -> None:
        """Default exponential back-off for rate limits."""
        import asyncio
        self.logger.warning(
            "Rate limit hit on %s — sleeping %.1fs", self.name, wait_seconds
        )
        await asyncio.sleep(wait_seconds)

    async def disconnect(self) -> None:
        """Clean-up hook (override if needed)."""
        self.is_connected = False
        self.logger.info("Disconnected from %s", self.name)
