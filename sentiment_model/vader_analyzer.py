"""
VADER-based sentiment analyzer.

Fast, lexicon-based model optimised for social-media text.
No GPU required — excellent for real-time streaming.
"""

import logging
from typing import Tuple

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from sentiment_model.base_analyzer import BaseSentimentAnalyzer

logger = logging.getLogger(__name__)


class VaderAnalyzer(BaseSentimentAnalyzer):
    """
    Sentiment analysis using VADER (Valence Aware Dictionary
    and sEntiment Reasoner).

    The compound score is mapped to:
      ≥  0.05 → positive
      ≤ -0.05 → negative
      else    → neutral
    """

    def __init__(self, threshold: float = 0.05):
        self._analyzer = SentimentIntensityAnalyzer()
        self._threshold = threshold
        logger.info("VADER analyzer initialised (threshold=%.2f)", threshold)

    def analyze(self, text: str) -> Tuple[str, float]:
        """
        Compute VADER sentiment.

        Returns (label, compound_score).
        """
        if not text or not text.strip():
            return "neutral", 0.0

        scores = self._analyzer.polarity_scores(text)
        compound = scores["compound"]
        label = self.label_from_score(compound, self._threshold)
        return label, round(compound, 4)
