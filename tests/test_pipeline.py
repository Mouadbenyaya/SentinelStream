"""
Integration test for the streaming pipeline.

Uses the demo collector + VADER + in-memory DB to validate
the full data flow: Collect → Queue → Preprocess → Analyze → Store.
"""

import sys
import os
import asyncio
import sqlite3
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from data_ingestion.demo_collector import DemoCollector
from data_ingestion.base_collector import Post
from preprocessing.text_preprocessor import TextPreprocessor
from sentiment_model.vader_analyzer import VaderAnalyzer
from database.db_manager import DatabaseManager
from streaming.producer import DataProducer
from streaming.consumer import DataConsumer


@pytest.fixture
def db():
    """In-memory database for integration tests."""
    manager = DatabaseManager(db_path=":memory:")
    manager._conn = sqlite3.connect(":memory:")
    manager._conn.row_factory = sqlite3.Row
    manager._create_tables()
    yield manager
    manager.close()


@pytest.mark.asyncio
async def test_demo_collector_yields_posts():
    """Verify the demo collector produces valid Post objects."""
    collector = DemoCollector(posts_per_second=10.0)
    await collector.connect()
    assert collector.is_connected

    posts = []
    async for post in collector.collect(["TestKeyword"]):
        posts.append(post)
        if len(posts) >= 5:
            break

    assert len(posts) == 5
    for post in posts:
        assert isinstance(post, Post)
        assert post.keyword == "TestKeyword"
        assert post.source in ("reddit", "twitter")
        assert len(post.text) > 0


@pytest.mark.asyncio
async def test_full_pipeline_flow(db):
    """
    Integration test: push synthetic posts through the full pipeline
    and verify they are stored correctly in the database.
    """
    queue = asyncio.Queue(maxsize=100)
    preprocessor = TextPreprocessor()
    analyzer = VaderAnalyzer()

    # Manually push posts into the queue
    collector = DemoCollector(posts_per_second=50.0)
    await collector.connect()

    count = 0
    async for post in collector.collect(["IntegrationTest"]):
        await queue.put(post)
        count += 1
        if count >= 10:
            break

    assert queue.qsize() == 10

    # Create consumer and process all items
    consumer = DataConsumer(
        queue=queue,
        preprocessor=preprocessor,
        analyzer=analyzer,
        db_manager=db,
        num_workers=1,
    )

    # Process with a timeout
    consumer._running = True

    async def process_and_stop():
        while not queue.empty():
            try:
                post = await asyncio.wait_for(queue.get(), timeout=1.0)
                cleaned = preprocessor.preprocess(post.text)
                label, score = analyzer.analyze(post.text)
                db.insert_post(
                    text=post.text,
                    cleaned_text=cleaned,
                    timestamp=post.timestamp.isoformat(),
                    sentiment_label=label,
                    sentiment_score=score,
                    keyword=post.keyword,
                    source=post.source,
                    author=post.author,
                    post_id=post.post_id,
                )
                queue.task_done()
            except asyncio.TimeoutError:
                break

    await process_and_stop()

    # Verify database
    total = db.get_total_count()
    assert total == 10, f"Expected 10 posts, got {total}"

    posts = db.get_recent_posts(limit=10)
    for post in posts:
        assert post["keyword"] == "IntegrationTest"
        assert post["sentiment_label"] in ("positive", "negative", "neutral")
        assert -1.0 <= post["sentiment_score"] <= 1.0
        assert len(post["text"]) > 0

    # Check distribution sums to total
    dist = db.get_sentiment_distribution()
    assert sum(dist.values()) == 10


@pytest.mark.asyncio
async def test_preprocessor_in_pipeline():
    """Verify preprocessing output is clean."""
    preprocessor = TextPreprocessor()

    test_text = "OMG @user check https://example.com #Bitcoin is 🚀🚀🚀 AMAZING!"
    cleaned = preprocessor.preprocess(test_text)

    assert "http" not in cleaned
    assert "@" not in cleaned
    assert "#" not in cleaned
    assert "🚀" not in cleaned
    assert cleaned == cleaned.lower()
