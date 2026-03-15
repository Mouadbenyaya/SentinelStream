"""
Data consumer — reads posts from the queue, preprocesses text,
runs sentiment analysis, and writes results to the database.
"""

import asyncio
import logging
from typing import Optional

from preprocessing.text_preprocessor import TextPreprocessor
from sentiment_model.base_analyzer import BaseSentimentAnalyzer
from database.db_manager import DatabaseManager
from data_ingestion.base_collector import Post

logger = logging.getLogger(__name__)


class DataConsumer:
    """
    Consumes posts from the asyncio.Queue, applies the full NLP pipeline,
    and persists results.
    """

    def __init__(
        self,
        queue: asyncio.Queue,
        preprocessor: TextPreprocessor,
        analyzer: BaseSentimentAnalyzer,
        db_manager: DatabaseManager,
        num_workers: int = 2,
    ):
        self.queue = queue
        self.preprocessor = preprocessor
        self.analyzer = analyzer
        self.db_manager = db_manager
        self.num_workers = num_workers
        self._running = False
        self._processed_count = 0

    async def start(self) -> None:
        """Launch consumer worker tasks."""
        self._running = True
        workers = [
            asyncio.create_task(self._worker(i))
            for i in range(self.num_workers)
        ]
        logger.info("Consumer started with %d workers", self.num_workers)
        await asyncio.gather(*workers, return_exceptions=True)

    async def _worker(self, worker_id: int) -> None:
        """Single worker loop: dequeue → preprocess → analyze → store."""
        while self._running:
            try:
                post: Post = await asyncio.wait_for(
                    self.queue.get(), timeout=2.0
                )
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                break

            try:
                # Preprocessing
                cleaned_text = self.preprocessor.preprocess(post.text)

                # Sentiment analysis (use original text for VADER/transformer accuracy)
                label, score = self.analyzer.analyze(post.text)

                # Persist to database
                self.db_manager.insert_post(
                    text=post.text,
                    cleaned_text=cleaned_text,
                    timestamp=post.timestamp.isoformat(),
                    sentiment_label=label,
                    sentiment_score=score,
                    keyword=post.keyword,
                    source=post.source,
                    author=post.author,
                    post_id=post.post_id,
                )

                self._processed_count += 1
                if self._processed_count % 50 == 0:
                    logger.info(
                        "Worker-%d | Processed %d posts total",
                        worker_id,
                        self._processed_count,
                    )

                self.queue.task_done()

            except Exception as e:
                logger.error(
                    "Worker-%d processing error: %s", worker_id, e, exc_info=True
                )
                self.queue.task_done()

    def stop(self) -> None:
        """Signal consumer workers to stop."""
        self._running = False
        logger.info("Consumer stop requested")

    @property
    def processed_count(self) -> int:
        return self._processed_count
