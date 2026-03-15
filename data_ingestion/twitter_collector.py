"""
Twitter/X data collector.

Uses Tweepy with the Twitter API v2 filtered-stream or recent-search
endpoint to collect tweets matching configured keywords.
"""

import asyncio
from datetime import datetime, timezone
from typing import AsyncIterator, List

from data_ingestion.base_collector import BaseCollector, Post


class TwitterCollector(BaseCollector):
    """Collects tweets from the Twitter/X API v2."""

    def __init__(self, bearer_token: str, api_key: str = "", api_secret: str = ""):
        super().__init__(name="twitter")
        self._bearer_token = bearer_token
        self._api_key = api_key
        self._api_secret = api_secret
        self._client = None

    async def connect(self) -> None:
        """Initialise the Tweepy client."""
        try:
            import tweepy
            self._client = tweepy.Client(
                bearer_token=self._bearer_token,
                consumer_key=self._api_key if self._api_key else None,
                consumer_secret=self._api_secret if self._api_secret else None,
                wait_on_rate_limit=True,
            )
            self.is_connected = True
            self.logger.info("Connected to Twitter API v2")
        except Exception as e:
            self.logger.error("Failed to connect to Twitter: %s", e)
            raise

    async def collect(self, keywords: List[str]) -> AsyncIterator[Post]:
        """
        Polls Twitter recent-search endpoint for matching tweets.

        Yields Post objects.  Handles rate-limits via Tweepy's built-in
        wait_on_rate_limit and manual exponential backoff.
        """
        if not self.is_connected or self._client is None:
            await self.connect()

        seen_ids: set = set()
        retry_delay = 2.0

        while True:
            try:
                for keyword in keywords:
                    query = f"{keyword} lang:en -is:retweet"

                    response = self._client.search_recent_tweets(
                        query=query,
                        max_results=25,
                        tweet_fields=["created_at", "author_id", "public_metrics"],
                    )

                    if response.data is None:
                        continue

                    for tweet in response.data:
                        if tweet.id in seen_ids:
                            continue
                        seen_ids.add(tweet.id)

                        created_at = tweet.created_at if tweet.created_at else datetime.now(timezone.utc)

                        metrics = {}
                        if hasattr(tweet, "public_metrics") and tweet.public_metrics:
                            metrics = tweet.public_metrics

                        yield Post(
                            text=tweet.text,
                            timestamp=created_at,
                            source="twitter",
                            keyword=keyword,
                            author=str(tweet.author_id) if tweet.author_id else None,
                            post_id=str(tweet.id),
                            url=f"https://twitter.com/i/web/status/{tweet.id}",
                            metadata=metrics,
                        )

                    await asyncio.sleep(2.0)

                retry_delay = 2.0
                await asyncio.sleep(15.0)

                if len(seen_ids) > 50_000:
                    seen_ids = set(list(seen_ids)[-25_000:])

            except Exception as e:
                if "429" in str(e) or "Rate" in str(e):
                    await self.handle_rate_limit(retry_delay)
                    retry_delay = min(retry_delay * 2, 900)
                else:
                    self.logger.error("Twitter collection error: %s", e)
                    await asyncio.sleep(retry_delay)
                    retry_delay = min(retry_delay * 2, 120)
