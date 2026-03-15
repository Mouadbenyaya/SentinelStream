"""
Database manager for SentinelStream.

Uses SQLite for zero-config portability.  Thread-safe via
`check_same_thread=False` so the async pipeline + dashboard
can share the same database file.
"""

import os
import sqlite3
import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    Manages the SQLite database: schema creation, inserts, and
    analytical queries consumed by the dashboard.
    """

    def __init__(self, db_path: str = "data/sentinelstream.db"):
        self.db_path = db_path
        self._conn: Optional[sqlite3.Connection] = None

    # ── Lifecycle ────────────────────────────────────────────
    def initialize(self) -> None:
        """Create the database file and schema if they don't exist."""
        os.makedirs(os.path.dirname(self.db_path) or ".", exist_ok=True)
        self._conn = sqlite3.connect(
            self.db_path, check_same_thread=False
        )
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL;")  # better concurrency
        self._create_tables()
        logger.info("Database initialised at %s", self.db_path)

    def _create_tables(self) -> None:
        self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS posts (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                text        TEXT    NOT NULL,
                cleaned_text TEXT,
                timestamp   TEXT    NOT NULL,
                sentiment_label TEXT NOT NULL,
                sentiment_score REAL NOT NULL,
                keyword     TEXT    NOT NULL,
                source      TEXT    DEFAULT 'unknown',
                author      TEXT,
                post_id     TEXT,
                created_at  TEXT    DEFAULT (datetime('now'))
            );

            CREATE INDEX IF NOT EXISTS idx_keyword   ON posts(keyword);
            CREATE INDEX IF NOT EXISTS idx_timestamp  ON posts(timestamp);
            CREATE INDEX IF NOT EXISTS idx_sentiment  ON posts(sentiment_label);
        """)
        self._conn.commit()

    def close(self) -> None:
        if self._conn:
            self._conn.close()
            logger.info("Database connection closed")

    # ── Write ────────────────────────────────────────────────
    def insert_post(
        self,
        text: str,
        cleaned_text: str,
        timestamp: str,
        sentiment_label: str,
        sentiment_score: float,
        keyword: str,
        source: str = "unknown",
        author: Optional[str] = None,
        post_id: Optional[str] = None,
    ) -> int:
        """Insert an analysed post and return its row ID."""
        cursor = self._conn.execute(
            """
            INSERT INTO posts
                (text, cleaned_text, timestamp, sentiment_label,
                 sentiment_score, keyword, source, author, post_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (text, cleaned_text, timestamp, sentiment_label,
             sentiment_score, keyword, source, author, post_id),
        )
        self._conn.commit()
        return cursor.lastrowid

    # ── Read / Analytics ─────────────────────────────────────
    def get_total_count(self, keyword: Optional[str] = None) -> int:
        """Total number of posts (optionally filtered by keyword)."""
        if keyword:
            row = self._conn.execute(
                "SELECT COUNT(*) FROM posts WHERE keyword = ?", (keyword,)
            ).fetchone()
        else:
            row = self._conn.execute("SELECT COUNT(*) FROM posts").fetchone()
        return row[0] if row else 0

    def get_recent_posts(
        self, limit: int = 50, keyword: Optional[str] = None
    ) -> List[dict]:
        """Fetch the most recent analysed posts."""
        if keyword:
            rows = self._conn.execute(
                """SELECT text, timestamp, sentiment_label, sentiment_score,
                          keyword, source, author
                   FROM posts WHERE keyword = ?
                   ORDER BY id DESC LIMIT ?""",
                (keyword, limit),
            ).fetchall()
        else:
            rows = self._conn.execute(
                """SELECT text, timestamp, sentiment_label, sentiment_score,
                          keyword, source, author
                   FROM posts ORDER BY id DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_sentiment_distribution(
        self, keyword: Optional[str] = None
    ) -> Dict[str, int]:
        """Count of posts per sentiment label."""
        if keyword:
            rows = self._conn.execute(
                """SELECT sentiment_label, COUNT(*) as cnt
                   FROM posts WHERE keyword = ?
                   GROUP BY sentiment_label""",
                (keyword,),
            ).fetchall()
        else:
            rows = self._conn.execute(
                """SELECT sentiment_label, COUNT(*) as cnt
                   FROM posts GROUP BY sentiment_label"""
            ).fetchall()
        return {row["sentiment_label"]: row["cnt"] for row in rows}

    def get_sentiment_trend(
        self, keyword: Optional[str] = None, limit: int = 200
    ) -> List[dict]:
        """
        Average sentiment score bucketed by minute.
        Returns list of {minute, avg_score, count}.
        """
        query = """
            SELECT
                strftime('%%Y-%%m-%%d %%H:%%M', timestamp) as minute,
                AVG(sentiment_score) as avg_score,
                COUNT(*) as count
            FROM posts
            {where}
            GROUP BY minute
            ORDER BY minute DESC
            LIMIT ?
        """
        where_clause = "WHERE keyword = ?" if keyword else ""
        query = query.format(where=where_clause)
        params = (keyword, limit) if keyword else (limit,)
        rows = self._conn.execute(query, params).fetchall()
        return [dict(r) for r in rows][::-1]  # chronological order

    def get_volume_per_minute(
        self, keyword: Optional[str] = None, limit: int = 60
    ) -> List[dict]:
        """Message volume per minute."""
        query = """
            SELECT
                strftime('%%Y-%%m-%%d %%H:%%M', timestamp) as minute,
                COUNT(*) as volume
            FROM posts
            {where}
            GROUP BY minute
            ORDER BY minute DESC
            LIMIT ?
        """
        where_clause = "WHERE keyword = ?" if keyword else ""
        query = query.format(where=where_clause)
        params = (keyword, limit) if keyword else (limit,)
        rows = self._conn.execute(query, params).fetchall()
        return [dict(r) for r in rows][::-1]

    def get_word_frequencies(
        self, keyword: Optional[str] = None, limit: int = 100
    ) -> Dict[str, int]:
        """
        Compute word frequencies from cleaned_text.
        Returns a dict {word: count} for the word-cloud.
        """
        if keyword:
            rows = self._conn.execute(
                """SELECT cleaned_text FROM posts
                   WHERE keyword = ? AND cleaned_text IS NOT NULL
                   ORDER BY id DESC LIMIT 500""",
                (keyword,),
            ).fetchall()
        else:
            rows = self._conn.execute(
                """SELECT cleaned_text FROM posts
                   WHERE cleaned_text IS NOT NULL
                   ORDER BY id DESC LIMIT 500"""
            ).fetchall()

        word_freq: Dict[str, int] = {}
        for row in rows:
            for word in row["cleaned_text"].split():
                if len(word) > 2:
                    word_freq[word] = word_freq.get(word, 0) + 1

        # Sort and trim
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return dict(sorted_words[:limit])

    def get_average_sentiment(self, keyword: Optional[str] = None) -> float:
        """Average sentiment score."""
        if keyword:
            row = self._conn.execute(
                "SELECT AVG(sentiment_score) FROM posts WHERE keyword = ?",
                (keyword,),
            ).fetchone()
        else:
            row = self._conn.execute(
                "SELECT AVG(sentiment_score) FROM posts"
            ).fetchone()
        return round(row[0], 4) if row and row[0] else 0.0

    def get_keywords(self) -> List[str]:
        """List all unique keywords in the database."""
        rows = self._conn.execute(
            "SELECT DISTINCT keyword FROM posts ORDER BY keyword"
        ).fetchall()
        return [row["keyword"] for row in rows]

    def get_sentiment_by_keyword(self) -> List[dict]:
        """
        Sentiment comparison across keywords.
        Returns [{keyword, avg_score, count, positive, negative, neutral}].
        """
        rows = self._conn.execute("""
            SELECT
                keyword,
                AVG(sentiment_score) as avg_score,
                COUNT(*) as total,
                SUM(CASE WHEN sentiment_label='positive' THEN 1 ELSE 0 END) as positive,
                SUM(CASE WHEN sentiment_label='negative' THEN 1 ELSE 0 END) as negative,
                SUM(CASE WHEN sentiment_label='neutral'  THEN 1 ELSE 0 END) as neutral
            FROM posts
            GROUP BY keyword
        """).fetchall()
        return [dict(r) for r in rows]
