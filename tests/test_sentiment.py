"""
Unit tests for the sentiment analysis models.
"""

import sys
import os
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sentiment_model.vader_analyzer import VaderAnalyzer


@pytest.fixture
def analyzer():
    return VaderAnalyzer()


class TestVaderAnalyzer:
    """Tests for the VADER sentiment analyzer."""

    def test_positive_text(self, analyzer):
        label, score = analyzer.analyze("I absolutely love this product! It's amazing!")
        assert label == "positive"
        assert score > 0.0

    def test_negative_text(self, analyzer):
        label, score = analyzer.analyze("This is terrible. Worst experience ever!")
        assert label == "negative"
        assert score < 0.0

    def test_neutral_text(self, analyzer):
        label, score = analyzer.analyze("The meeting is scheduled for Tuesday.")
        assert label == "neutral"
        assert abs(score) < 0.2

    def test_score_range(self, analyzer):
        """Scores should be in [-1, 1]."""
        texts = [
            "Best thing ever! Absolutely wonderful!",
            "Horrible, terrible, awful, disgusting!",
            "The temperature is 72 degrees.",
        ]
        for text in texts:
            _, score = analyzer.analyze(text)
            assert -1.0 <= score <= 1.0

    def test_label_values(self, analyzer):
        """Labels must be one of the three valid options."""
        texts = [
            "Great!", "Awful!", "Meeting at 3pm.",
            "Wonderful experience, highly recommend!",
            "Never buying this again. Total waste.",
        ]
        valid_labels = {"positive", "negative", "neutral"}
        for text in texts:
            label, _ = analyzer.analyze(text)
            assert label in valid_labels

    def test_empty_string(self, analyzer):
        label, score = analyzer.analyze("")
        assert label == "neutral"
        assert score == 0.0

    def test_whitespace_only(self, analyzer):
        label, score = analyzer.analyze("   ")
        assert label == "neutral"
        assert score == 0.0

    def test_very_positive(self, analyzer):
        label, score = analyzer.analyze(
            "Outstanding! Incredible! Best day of my life! 🎉"
        )
        assert label == "positive"
        assert score > 0.3

    def test_very_negative(self, analyzer):
        label, score = analyzer.analyze(
            "Disgusting. Horrible. Absolutely the worst! 😡"
        )
        assert label == "negative"
        assert score < -0.3

    def test_handles_special_characters(self, analyzer):
        """Should not crash on special characters."""
        label, score = analyzer.analyze("$$$ @@@ *** !!! ???")
        assert isinstance(label, str)
        assert isinstance(score, float)

    def test_social_media_text(self, analyzer):
        """VADER is designed for social media — test with typical posts."""
        label, score = analyzer.analyze(
            "OMG this is sooo good!! cant believe how awesome #best"
        )
        assert label == "positive"


class TestBaseSentimentAnalyzer:
    """Test the base class static method."""

    def test_label_from_positive_score(self):
        from sentiment_model.base_analyzer import BaseSentimentAnalyzer
        assert BaseSentimentAnalyzer.label_from_score(0.5) == "positive"

    def test_label_from_negative_score(self):
        from sentiment_model.base_analyzer import BaseSentimentAnalyzer
        assert BaseSentimentAnalyzer.label_from_score(-0.5) == "negative"

    def test_label_from_neutral_score(self):
        from sentiment_model.base_analyzer import BaseSentimentAnalyzer
        assert BaseSentimentAnalyzer.label_from_score(0.01) == "neutral"
