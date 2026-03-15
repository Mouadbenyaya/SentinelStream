"""
Streaming pipeline orchestrator.

Ties together the Producer, Consumer, and all processing components
into a single run-loop driven by asyncio.
"""

import asyncio
import logging
import signal
from typing import List, Optional

from config.settings import Settings
from data_ingestion.base_collector import BaseCollector
from data_ingestion.demo_collector import DemoCollector
from data_ingestion.reddit_collector import RedditCollector
from data_ingestion.twitter_collector import TwitterCollector
from preprocessing.text_preprocessor import TextPreprocessor
from sentiment_model.base_analyzer import BaseSentimentAnalyzer
from sentiment_model.vader_analyzer import VaderAnalyzer
from sentiment_model.transformer_analyzer import TransformerAnalyzer
from database.db_manager import DatabaseManager
from streaming.producer import DataProducer
from streaming.consumer import DataConsumer

logger = logging.getLogger(__name__)


class StreamingPipeline:
    """
    End-to-end streaming pipeline:

        Collector(s) → Queue → Preprocessor + Analyzer → Database

    Usage:
        pipeline = StreamingPipeline(settings)
        await pipeline.run()
    """

    def __init__(self, settings: Settings):
        self.settings = settings
        self.queue: asyncio.Queue = asyncio.Queue(
            maxsize=settings.queue_max_size
        )
        self._producer: Optional[DataProducer] = None
        self._consumer: Optional[DataConsumer] = None
        self._db_manager: Optional[DatabaseManager] = None
        self._running = False

    # ── Factory helpers ──────────────────────────────────────
    def _build_collectors(self) -> List[BaseCollector]:
        """Instantiate the appropriate collector(s) from settings."""
        collectors: List[BaseCollector] = []
        source = self.settings.data_source.lower()

        if source in ("reddit", "all"):
            if self.settings.reddit.is_configured:
                collectors.append(
                    RedditCollector(
                        client_id=self.settings.reddit.client_id,
                        client_secret=self.settings.reddit.client_secret,
                        user_agent=self.settings.reddit.user_agent,
                    )
                )
            else:
                logger.warning("Reddit selected but API keys not configured")

        if source in ("twitter", "all"):
            if self.settings.twitter.is_configured:
                collectors.append(
                    TwitterCollector(
                        bearer_token=self.settings.twitter.bearer_token,
                        api_key=self.settings.twitter.api_key,
                        api_secret=self.settings.twitter.api_secret,
                    )
                )
            else:
                logger.warning("Twitter selected but API keys not configured")

        if source == "demo" or not collectors:
            if not collectors:
                logger.info("No API keys found — falling back to demo mode")
            collectors.append(DemoCollector(posts_per_second=1.5))

        return collectors

    def _build_analyzer(self) -> BaseSentimentAnalyzer:
        """Select the sentiment model from settings."""
        model = self.settings.sentiment_model.lower()
        if model == "transformer":
            logger.info("Loading Transformer sentiment model…")
            return TransformerAnalyzer()
        else:
            logger.info("Using VADER sentiment model")
            return VaderAnalyzer()

    # ── Main run-loop ────────────────────────────────────────
    async def run(self) -> None:
        """Start the full pipeline and run until cancelled."""
        logger.info("\n%s", self.settings.summary())

        # Database
        self._db_manager = DatabaseManager(self.settings.database_path)
        self._db_manager.initialize()

        # Components
        preprocessor = TextPreprocessor()
        analyzer = self._build_analyzer()
        collectors = self._build_collectors()

        # Producer & Consumer
        self._producer = DataProducer(
            collectors=collectors,
            queue=self.queue,
            keywords=self.settings.keywords,
        )
        self._consumer = DataConsumer(
            queue=self.queue,
            preprocessor=preprocessor,
            analyzer=analyzer,
            db_manager=self._db_manager,
        )

        self._running = True

        logger.info("═" * 50)
        logger.info("  SentinelStream pipeline RUNNING")
        logger.info("  Press Ctrl+C to stop")
        logger.info("═" * 50)

        try:
            await asyncio.gather(
                self._producer.start(),
                self._consumer.start(),
            )
        except asyncio.CancelledError:
            logger.info("Pipeline cancelled")
        finally:
            await self.shutdown()

    async def shutdown(self) -> None:
        """Graceful shutdown of all components."""
        logger.info("Shutting down pipeline…")
        self._running = False
        if self._producer:
            self._producer.stop()
        if self._consumer:
            self._consumer.stop()
        if self._db_manager:
            self._db_manager.close()
        logger.info("Pipeline stopped. Total processed: %d",
                     self._consumer.processed_count if self._consumer else 0)
