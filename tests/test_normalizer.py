"""Tests for phone normalizer."""

import pytest

from src.lead_finder.processors.normalizer import PhoneNormalizer


class TestPhoneNormalizer:
    """Test cases for PhoneNormalizer."""

    def setup_method(self):
        """Set up test fixtures."""
        self.normalizer = PhoneNormalizer()

    def test_normalize_local_format(self):
        """Test normalizing local format with leading 0."""
        result = self.normalizer.normalize("0555123456")
        assert result == "+213 555 123 456"

    def test_normalize_international_format(self):
        """Test normalizing international format."""
        result = self.normalizer.normalize("+213555123456")
        assert result == "+213 555 123 456"

    def test_normalize_with_spaces(self):
        """Test normalizing number with spaces."""
        result = self.normalizer.normalize("05 55 12 34 56")
        assert result == "+213 555 123 456"

    def test_normalize_with_dashes(self):
        """Test normalizing number with dashes."""
        result = self.normalizer.normalize("055-512-3456")
        assert result == "+213 555 123 456"

    def test_normalize_00_prefix(self):
        """Test normalizing with 00 international prefix."""
        result = self.normalizer.normalize("00213555123456")
        assert result == "+213 555 123 456"

    def test_invalid_length_returns_original(self):
        """Test that invalid length returns original."""
        result = self.normalizer.normalize("12345")
        assert result == "12345"

    def test_is_valid_algeria_number(self):
        """Test validation of Algeria numbers."""
        assert self.normalizer.is_valid_algeria_number("0555123456")
        assert self.normalizer.is_valid_algeria_number("+213555123456")
        assert not self.normalizer.is_valid_algeria_number("123")
