"""
Unit tests for the text preprocessing module.
"""

import sys
import os
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from preprocessing.text_preprocessor import TextPreprocessor


@pytest.fixture
def preprocessor():
    return TextPreprocessor(lemmatize=False)


class TestLowercasing:
    def test_converts_to_lowercase(self, preprocessor):
        result = preprocessor.preprocess("HELLO WORLD")
        assert result == result.lower()

    def test_mixed_case(self, preprocessor):
        result = preprocessor.preprocess("HeLLo WoRLd")
        assert "hello" in result.lower()


class TestURLRemoval:
    def test_removes_http_url(self, preprocessor):
        text = "Check this http://example.com awesome"
        result = preprocessor.preprocess(text)
        assert "http" not in result
        assert "example.com" not in result

    def test_removes_https_url(self, preprocessor):
        text = "Visit https://www.example.com/path?q=1 now"
        result = preprocessor.preprocess(text)
        assert "https" not in result

    def test_preserves_surrounding_text(self, preprocessor):
        text = "Amazing http://example.com incredible"
        result = preprocessor.preprocess(text)
        assert "amazing" in result.lower()
        assert "incredible" in result.lower()


class TestEmojiRemoval:
    def test_removes_common_emoji(self, preprocessor):
        text = "Great day 🚀💎🎉"
        result = preprocessor.preprocess(text)
        assert "🚀" not in result
        assert "💎" not in result

    def test_preserves_text_around_emoji(self, preprocessor):
        text = "Hello 🌟 world"
        result = preprocessor.preprocess(text)
        assert "hello" in result.lower()
        assert "world" in result.lower()


class TestMentionRemoval:
    def test_removes_at_mention(self, preprocessor):
        text = "@user123 said something cool"
        result = preprocessor.preprocess(text)
        assert "@user123" not in result

    def test_removes_multiple_mentions(self, preprocessor):
        text = "@alice and @bob are friends"
        result = preprocessor.preprocess(text)
        assert "@alice" not in result
        assert "@bob" not in result


class TestHashtagCleaning:
    def test_removes_hash_symbol(self, preprocessor):
        text = "Trending #Bitcoin today"
        result = preprocessor.preprocess(text)
        assert "#" not in result
        assert "bitcoin" in result.lower()


class TestStopwordRemoval:
    def test_removes_common_stopwords(self, preprocessor):
        text = "This is a very good day"
        result = preprocessor.preprocess(text)
        # "this", "is", "a", "very" are stopwords
        assert "this" not in result.split()
        assert "is" not in result.split()

    def test_preserves_content_words(self, preprocessor):
        text = "The amazing product works perfectly"
        result = preprocessor.preprocess(text)
        assert "amazing" in result
        assert "product" in result


class TestTokenization:
    def test_returns_list_of_tokens(self, preprocessor):
        tokens = preprocessor.tokenize("Hello beautiful world")
        assert isinstance(tokens, list)
        assert len(tokens) > 0

    def test_tokens_are_cleaned(self, preprocessor):
        tokens = preprocessor.tokenize("Check http://link.com #trending 🚀")
        for token in tokens:
            assert "http" not in token
            assert "#" not in token


class TestEdgeCases:
    def test_empty_string(self, preprocessor):
        assert preprocessor.preprocess("") == ""

    def test_only_urls(self, preprocessor):
        result = preprocessor.preprocess("http://a.com https://b.com")
        assert result.strip() == ""

    def test_only_emojis(self, preprocessor):
        result = preprocessor.preprocess("🚀💎🎉")
        assert result.strip() == ""

    def test_whitespace_normalization(self, preprocessor):
        text = "too   much    space"
        result = preprocessor.preprocess(text)
        assert "  " not in result
