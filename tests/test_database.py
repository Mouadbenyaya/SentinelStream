"""
Unit tests for the database manager.
"""

import sys
import os
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from database.db_manager import DatabaseManager


@pytest.fixture
def db():
    """Create an in-memory database for testing."""
    manager = DatabaseManager(db_path=":memory:")
    manager._conn = __import__("sqlite3").connect(":memory:")
    manager._conn.row_factory = __import__("sqlite3").Row
    manager._create_tables()
    yield manager
    manager.close()


class TestDatabaseInsert:
    def test_insert_returns_id(self, db):
        row_id = db.insert_post(
            text="Test post",
            cleaned_text="test post",
            timestamp="2025-01-01T12:00:00",
            sentiment_label="positive",
            sentiment_score=0.85,
            keyword="test",
            source="demo",
        )
        assert row_id is not None
        assert row_id >= 1

    def test_insert_multiple_posts(self, db):
        for i in range(10):
            db.insert_post(
                text=f"Post {i}",
                cleaned_text=f"post {i}",
                timestamp=f"2025-01-01T12:{i:02d}:00",
                sentiment_label="positive" if i % 2 == 0 else "negative",
                sentiment_score=0.5 if i % 2 == 0 else -0.5,
                keyword="test",
                source="demo",
            )
        assert db.get_total_count() == 10


class TestDatabaseQueries:
    @pytest.fixture(autouse=True)
    def _seed_data(self, db):
        """Insert test data before each test."""
        test_data = [
            ("Great product!", "great product", "2025-01-01T10:00:00",
             "positive", 0.8, "Tesla", "reddit"),
            ("Terrible service", "terrible service", "2025-01-01T10:01:00",
             "negative", -0.7, "Tesla", "twitter"),
            ("Just okay", "just okay", "2025-01-01T10:02:00",
             "neutral", 0.02, "Bitcoin", "reddit"),
            ("Love it!", "love", "2025-01-01T10:03:00",
             "positive", 0.9, "Bitcoin", "demo"),
            ("Not happy", "not happy", "2025-01-01T10:04:00",
             "negative", -0.6, "AI", "twitter"),
        ]
        for data in test_data:
            db.insert_post(*data)

    def test_total_count(self, db):
        assert db.get_total_count() == 5

    def test_count_by_keyword(self, db):
        assert db.get_total_count("Tesla") == 2
        assert db.get_total_count("Bitcoin") == 2
        assert db.get_total_count("AI") == 1

    def test_recent_posts(self, db):
        posts = db.get_recent_posts(limit=3)
        assert len(posts) == 3
        # Most recent first
        assert posts[0]["text"] == "Not happy"

    def test_recent_posts_filtered(self, db):
        posts = db.get_recent_posts(keyword="Tesla")
        assert len(posts) == 2
        for post in posts:
            assert post["keyword"] == "Tesla"

    def test_sentiment_distribution(self, db):
        dist = db.get_sentiment_distribution()
        assert dist["positive"] == 2
        assert dist["negative"] == 2
        assert dist["neutral"] == 1

    def test_sentiment_distribution_filtered(self, db):
        dist = db.get_sentiment_distribution("Tesla")
        assert dist["positive"] == 1
        assert dist["negative"] == 1

    def test_average_sentiment(self, db):
        avg = db.get_average_sentiment()
        assert isinstance(avg, float)
        # (0.8 - 0.7 + 0.02 + 0.9 - 0.6) / 5 ≈ 0.084
        assert abs(avg - 0.084) < 0.01

    def test_keywords_list(self, db):
        keywords = db.get_keywords()
        assert "Tesla" in keywords
        assert "Bitcoin" in keywords
        assert "AI" in keywords

    def test_word_frequencies(self, db):
        freq = db.get_word_frequencies()
        assert isinstance(freq, dict)

    def test_sentiment_by_keyword(self, db):
        comparison = db.get_sentiment_by_keyword()
        assert len(comparison) == 3
        keywords = [c["keyword"] for c in comparison]
        assert "Tesla" in keywords
