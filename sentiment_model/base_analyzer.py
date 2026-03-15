"""
Abstract base class for sentiment analyzers.

Every analyzer (VADER, Transformer, etc.) must implement the
`analyze(text)` method returning a (label, score) tuple.
"""

from abc import ABC, abstractmethod
from typing import Tuple


class BaseSentimentAnalyzer(ABC):
    """
    Interface for sentiment analyzers.

    Subclasses must implement `analyze()` which returns:
      - label : str in {"positive", "negative", "neutral"}
      - score : float in [-1.0, 1.0]  (negative ↔ positive)
    """

    @abstractmethod
    def analyze(self, text: str) -> Tuple[str, float]:
        """
        Analyze the sentiment of a text string.

        Returns
        -------
        (label, score) where label ∈ {positive, negative, neutral}
        and score ∈ [-1.0, 1.0].
        """
        ...

    @staticmethod
    def label_from_score(score: float, threshold: float = 0.05) -> str:
        """Map a sentiment score to a label."""
        if score >= threshold:
            return "positive"
        elif score <= -threshold:
            return "negative"
        return "neutral"
