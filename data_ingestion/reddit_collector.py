"""
Reddit data collector.

Uses PRAW (Python Reddit API Wrapper) to stream submissions and comments
from subreddits matching the configured keywords.
"""

import asyncio
from datetime import datetime, timezone
from typing import AsyncIterator, List

from data_ingestion.base_collector import BaseCollector, Post


class RedditCollector(BaseCollector):
    """Collects posts from Reddit using PRAW."""

    def __init__(self, client_id: str, client_secret: str, user_agent: str):
        super().__init__(name="reddit")
        self._client_id = client_id
        self._client_secret = client_secret
        self._user_agent = user_agent
        self._reddit = None

    async def connect(self) -> None:
        """Initialise the PRAW Reddit instance (read-only)."""
        try:
            import praw
            self._reddit = praw.Reddit(
                client_id=self._client_id,
                client_secret=self._client_secret,
                user_agent=self._user_agent,
            )
            self._reddit.read_only = True
            self.is_connected = True
            self.logger.info("Connected to Reddit API")
        except Exception as e:
            self.logger.error("Failed to connect to Reddit: %s", e)
            raise

    async def collect(self, keywords: List[str]) -> AsyncIterator[Post]:
        """
        Polls Reddit for new submissions matching keywords.

        Uses subreddit search (r/all) with each keyword and yields
        Post objects.  Sleeps between polls to respect rate limits.
        """
        if not self.is_connected or self._reddit is None:
            await self.connect()

        seen_ids: set = set()
        retry_delay = 2.0

        while True:
            try:
                for keyword in keywords:
                    # Search across all of Reddit
                    subreddit = self._reddit.subreddit("all")
                    for submission in subreddit.search(
                        keyword, sort="new", time_filter="hour", limit=25
                    ):
                        if submission.id in seen_ids:
                            continue
                        seen_ids.add(submission.id)

                        text = submission.title
                        if submission.selftext:
                            text += " " + submission.selftext

                        yield Post(
                            text=text,
                            timestamp=datetime.fromtimestamp(
                                submission.created_utc, tz=timezone.utc
                            ),
                            source="reddit",
                            keyword=keyword,
                            author=str(submission.author) if submission.author else None,
                            post_id=submission.id,
                            url=f"https://reddit.com{submission.permalink}",
                            metadata={
                                "subreddit": str(submission.subreddit),
                                "score": submission.score,
                                "num_comments": submission.num_comments,
                            },
                        )

                    # Small pause between keyword queries
                    await asyncio.sleep(1.0)

                retry_delay = 2.0  # reset on success
                # Pause between full cycles
                await asyncio.sleep(10.0)

                # Trim seen_ids to prevent memory growth
                if len(seen_ids) > 50_000:
                    seen_ids = set(list(seen_ids)[-25_000:])

            except Exception as e:
                if "429" in str(e) or "rate" in str(e).lower():
                    await self.handle_rate_limit(retry_delay)
                    retry_delay = min(retry_delay * 2, 300)
                else:
                    self.logger.error("Reddit collection error: %s", e)
                    await asyncio.sleep(retry_delay)
                    retry_delay = min(retry_delay * 2, 120)
