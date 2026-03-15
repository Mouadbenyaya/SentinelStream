"""
Data producer — feeds raw posts from collectors into the async queue.
"""

import asyncio
import logging
from typing import List

from data_ingestion.base_collector import BaseCollector

logger = logging.getLogger(__name__)


class DataProducer:
    """
    Wraps one or more BaseCollector instances and pushes
    their output into an asyncio.Queue.
    """

    def __init__(
        self,
        collectors: List[BaseCollector],
        queue: asyncio.Queue,
        keywords: List[str],
    ):
        self.collectors = collectors
        self.queue = queue
        self.keywords = keywords
        self._running = False

    async def start(self) -> None:
        """Launch a producer task for every collector concurrently."""
        self._running = True
        tasks = [
            asyncio.create_task(self._run_collector(collector))
            for collector in self.collectors
        ]
        logger.info(
            "Producer started with %d collector(s) for keywords: %s",
            len(self.collectors),
            self.keywords,
        )
        await asyncio.gather(*tasks, return_exceptions=True)

    async def _run_collector(self, collector: BaseCollector) -> None:
        """Run a single collector and enqueue its posts."""
        try:
            await collector.connect()
            async for post in collector.collect(self.keywords):
                if not self._running:
                    break
                await self.queue.put(post)
                logger.debug(
                    "Enqueued post from %s [queue size: %d]",
                    collector.name,
                    self.queue.qsize(),
                )
        except asyncio.CancelledError:
            logger.info("Producer for %s cancelled", collector.name)
        except Exception as e:
            logger.error("Producer error (%s): %s", collector.name, e)

    def stop(self) -> None:
        """Signal the producer to stop."""
        self._running = False
        logger.info("Producer stop requested")
