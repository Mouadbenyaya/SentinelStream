"""
Transformer-based sentiment analyzer.

Uses the HuggingFace `cardiffnlp/twitter-roberta-base-sentiment-latest`
model — a RoBERTa model fine-tuned on ~124M tweets for 3-class sentiment.

Requires: transformers, torch, scipy
"""

import logging
from typing import Tuple

from sentiment_model.base_analyzer import BaseSentimentAnalyzer

logger = logging.getLogger(__name__)

# Label mapping for the cardiffnlp model
_LABEL_MAP = {
    "negative": "negative",    # LABEL_0
    "neutral": "neutral",      # LABEL_1
    "positive": "positive",    # LABEL_2
}


class TransformerAnalyzer(BaseSentimentAnalyzer):
    """
    Deep-learning sentiment analyzer using a pre-trained RoBERTa model.

    The model outputs softmax probabilities for negative / neutral / positive.
    The score is mapped to [-1, 1] via:  score = P(positive) - P(negative).
    """

    def __init__(self, model_name: str = "cardiffnlp/twitter-roberta-base-sentiment-latest"):
        self._model_name = model_name
        self._pipeline = None
        self._load_model()

    def _load_model(self) -> None:
        """Load the HuggingFace pipeline (downloads on first run)."""
        try:
            from transformers import pipeline as hf_pipeline
            logger.info("Loading transformer model: %s …", self._model_name)
            self._pipeline = hf_pipeline(
                "sentiment-analysis",
                model=self._model_name,
                tokenizer=self._model_name,
                max_length=512,
                truncation=True,
                top_k=None,   # return all scores
            )
            logger.info("Transformer model loaded successfully ✓")
        except Exception as e:
            logger.error("Failed to load transformer model: %s", e)
            raise

    def analyze(self, text: str) -> Tuple[str, float]:
        """
        Run transformer inference and return (label, score).

        score ∈ [-1, 1] computed as P(positive) - P(negative).
        """
        if not text or not text.strip():
            return "neutral", 0.0

        if self._pipeline is None:
            self._load_model()

        try:
            # Truncate very long texts to avoid OOM
            text_input = text[:500]

            results = self._pipeline(text_input)

            # results is a list of list of dicts:
            # [[{'label': 'positive', 'score': 0.92}, ...]]
            if isinstance(results[0], list):
                scores_list = results[0]
            else:
                scores_list = results

            # Build a probability map
            probs = {}
            for item in scores_list:
                label = item["label"].lower()
                # Normalise label names
                if label in _LABEL_MAP:
                    probs[_LABEL_MAP[label]] = item["score"]
                elif "neg" in label:
                    probs["negative"] = item["score"]
                elif "pos" in label:
                    probs["positive"] = item["score"]
                else:
                    probs["neutral"] = item["score"]

            p_pos = probs.get("positive", 0.0)
            p_neg = probs.get("negative", 0.0)

            # Composite score: [-1, 1]
            score = round(p_pos - p_neg, 4)
            label = self.label_from_score(score, threshold=0.05)

            return label, score

        except Exception as e:
            logger.error("Transformer inference error: %s", e)
            return "neutral", 0.0
