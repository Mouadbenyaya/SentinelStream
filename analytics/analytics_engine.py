"""
Real-time analytics engine for SentinelStream.

Computes live statistics and anomaly detection on top of the
database layer.  Used by the dashboard for all data queries.
"""

import logging
from typing import Dict, List, Optional, Tuple

import numpy as np

from database.db_manager import DatabaseManager

logger = logging.getLogger(__name__)


class AnalyticsEngine:
    """
    High-level analytics interface wrapping DatabaseManager queries
    and adding computed metrics like anomaly detection.
    """

    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager

    # ── Core Metrics ─────────────────────────────────────────
    def get_dashboard_data(self, keyword: Optional[str] = None) -> dict:
        """
        Return all data needed by the dashboard in a single call.

        Returns a dict with keys:
          total_posts, avg_sentiment, sentiment_distribution,
          sentiment_trend, volume_per_minute, word_frequencies,
          recent_posts, keyword_comparison, anomalies
        """
        return {
            "total_posts": self.db.get_total_count(keyword),
            "avg_sentiment": self.db.get_average_sentiment(keyword),
            "sentiment_distribution": self.db.get_sentiment_distribution(keyword),
            "sentiment_trend": self.db.get_sentiment_trend(keyword),
            "volume_per_minute": self.db.get_volume_per_minute(keyword),
            "word_frequencies": self.db.get_word_frequencies(keyword),
            "recent_posts": self.db.get_recent_posts(limit=30, keyword=keyword),
            "keyword_comparison": self.db.get_sentiment_by_keyword(),
            "anomalies": self.detect_anomalies(keyword),
        }

    # ── Anomaly Detection ────────────────────────────────────
    def detect_anomalies(
        self,
        keyword: Optional[str] = None,
        z_threshold: float = 2.0,
    ) -> List[dict]:
        """
        Detect sentiment anomalies using z-score on per-minute averages.

        A minute is flagged as anomalous if its average sentiment
        deviates more than `z_threshold` standard deviations from
        the overall mean.

        Returns list of {minute, avg_score, z_score, type} where
        type ∈ {"positive_spike", "negative_spike"}.
        """
        trend = self.db.get_sentiment_trend(keyword, limit=500)

        if len(trend) < 5:
            return []

        scores = np.array([t["avg_score"] for t in trend])
        mean = np.mean(scores)
        std = np.std(scores)

        if std < 1e-6:
            return []

        anomalies = []
        for entry in trend:
            z = (entry["avg_score"] - mean) / std
            if abs(z) >= z_threshold:
                anomalies.append({
                    "minute": entry["minute"],
                    "avg_score": round(entry["avg_score"], 4),
                    "z_score": round(z, 2),
                    "type": "positive_spike" if z > 0 else "negative_spike",
                    "count": entry["count"],
                })

        return anomalies

    # ── Keyword Comparison ───────────────────────────────────
    def compare_keywords(self) -> List[dict]:
        """
        Return per-keyword sentiment breakdown for comparison charts.
        """
        return self.db.get_sentiment_by_keyword()

    # ── Summary ──────────────────────────────────────────────
    def get_health_summary(self) -> dict:
        """Quick health check for the system status panel."""
        total = self.db.get_total_count()
        keywords = self.db.get_keywords()
        return {
            "total_posts": total,
            "tracked_keywords": keywords,
            "status": "active" if total > 0 else "no data",
        }
