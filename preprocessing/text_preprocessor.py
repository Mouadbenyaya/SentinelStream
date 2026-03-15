"""
Text preprocessing pipeline for SentinelStream.

Applies a chain of cleaning steps to raw social-media text:
    lowercase → URL removal → emoji removal → mention removal →
    hashtag cleaning → stopword removal → tokenization → optional lemmatization
"""

import re
import string
import logging
from typing import List, Optional

logger = logging.getLogger(__name__)

# ─── Pre-compiled regex patterns ──────────────────────────────────
_URL_PATTERN = re.compile(
    r"https?://\S+|www\.\S+", re.IGNORECASE
)
_MENTION_PATTERN = re.compile(r"@\w+")
_HASHTAG_PATTERN = re.compile(r"#(\w+)")
_EMOJI_PATTERN = re.compile(
    "["
    "\U0001F600-\U0001F64F"  # emoticons
    "\U0001F300-\U0001F5FF"  # symbols & pictographs
    "\U0001F680-\U0001F6FF"  # transport & map
    "\U0001F1E0-\U0001F1FF"  # flags
    "\U00002500-\U00002BEF"  # misc
    "\U00002702-\U000027B0"
    "\U000024C2-\U0001F251"
    "\U0001f926-\U0001f937"
    "\U00010000-\U0010ffff"
    "\u2640-\u2642"
    "\u2600-\u2B55"
    "\u200d"
    "\u23cf"
    "\u23e9"
    "\u231a"
    "\ufe0f"
    "\u3030"
    "]+",
    flags=re.UNICODE,
)
_WHITESPACE_PATTERN = re.compile(r"\s+")

# Default English stop-words (NLTK-compatible subset — no download needed)
_STOPWORDS = {
    "i", "me", "my", "myself", "we", "our", "ours", "ourselves", "you",
    "your", "yours", "yourself", "yourselves", "he", "him", "his",
    "himself", "she", "her", "hers", "herself", "it", "its", "itself",
    "they", "them", "their", "theirs", "themselves", "what", "which",
    "who", "whom", "this", "that", "these", "those", "am", "is", "are",
    "was", "were", "be", "been", "being", "have", "has", "had", "having",
    "do", "does", "did", "doing", "a", "an", "the", "and", "but", "if",
    "or", "because", "as", "until", "while", "of", "at", "by", "for",
    "with", "about", "against", "between", "through", "during", "before",
    "after", "above", "below", "to", "from", "up", "down", "in", "out",
    "on", "off", "over", "under", "again", "further", "then", "once",
    "here", "there", "when", "where", "why", "how", "all", "both",
    "each", "few", "more", "most", "other", "some", "such", "no", "nor",
    "not", "only", "own", "same", "so", "than", "too", "very", "s", "t",
    "can", "will", "just", "don", "should", "now", "d", "ll", "m", "o",
    "re", "ve", "y", "ain", "aren", "couldn", "didn", "doesn", "hadn",
    "hasn", "haven", "isn", "ma", "mightn", "mustn", "needn", "shan",
    "shouldn", "wasn", "weren", "won", "wouldn",
}


class TextPreprocessor:
    """
    Configurable text-cleaning pipeline for social-media posts.

    Parameters
    ----------
    remove_urls : bool       – strip hyperlinks
    remove_emojis : bool     – strip emoji characters
    remove_mentions : bool   – strip @mentions
    clean_hashtags : bool    – convert #hashtag → hashtag
    remove_stopwords : bool  – remove common stopwords
    lowercase : bool         – convert to lowercase
    lemmatize : bool         – apply spaCy lemmatization (slower)
    """

    def __init__(
        self,
        remove_urls: bool = True,
        remove_emojis: bool = True,
        remove_mentions: bool = True,
        clean_hashtags: bool = True,
        remove_stopwords: bool = True,
        lowercase: bool = True,
        lemmatize: bool = False,
    ):
        self.remove_urls = remove_urls
        self.remove_emojis = remove_emojis
        self.remove_mentions = remove_mentions
        self.clean_hashtags = clean_hashtags
        self.remove_stopwords = remove_stopwords
        self.lowercase = lowercase
        self.lemmatize = lemmatize
        self._nlp = None  # lazy-loaded spaCy model

    # ── Public API ───────────────────────────────────────────
    def preprocess(self, text: str) -> str:
        """Run the full cleaning pipeline and return cleaned text."""
        if not text:
            return ""

        if self.lowercase:
            text = text.lower()

        if self.remove_urls:
            text = _URL_PATTERN.sub("", text)

        if self.remove_mentions:
            text = _MENTION_PATTERN.sub("", text)

        if self.clean_hashtags:
            text = _HASHTAG_PATTERN.sub(r"\1", text)

        if self.remove_emojis:
            text = _EMOJI_PATTERN.sub("", text)

        # Remove punctuation (keep apostrophes inside words)
        text = text.translate(
            str.maketrans("", "", string.punctuation.replace("'", ""))
        )

        # Collapse whitespace
        text = _WHITESPACE_PATTERN.sub(" ", text).strip()

        if self.remove_stopwords:
            text = self._remove_stopwords(text)

        if self.lemmatize:
            text = self._lemmatize(text)

        return text

    def tokenize(self, text: str) -> List[str]:
        """Return a list of tokens from cleaned text."""
        cleaned = self.preprocess(text)
        return cleaned.split()

    # ── Private helpers ──────────────────────────────────────
    @staticmethod
    def _remove_stopwords(text: str) -> str:
        tokens = text.split()
        filtered = [t for t in tokens if t not in _STOPWORDS and len(t) > 1]
        return " ".join(filtered)

    def _lemmatize(self, text: str) -> str:
        """Lemmatize using spaCy (loads model on first call)."""
        if self._nlp is None:
            try:
                import spacy
                try:
                    self._nlp = spacy.load("en_core_web_sm")
                except OSError:
                    logger.warning(
                        "spaCy model 'en_core_web_sm' not found. "
                        "Install with: python -m spacy download en_core_web_sm. "
                        "Skipping lemmatization."
                    )
                    return text
            except ImportError:
                logger.warning("spaCy not installed — skipping lemmatization")
                return text

        doc = self._nlp(text)
        return " ".join(token.lemma_ for token in doc if not token.is_space)
