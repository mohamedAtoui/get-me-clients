"""Tests for lead deduplicator."""

import pytest

from src.lead_finder.models import Lead
from src.lead_finder.processors.deduplicator import Deduplicator


class TestDeduplicator:
    """Test cases for Deduplicator."""

    def setup_method(self):
        """Set up test fixtures."""
        self.deduplicator = Deduplicator()

    def test_deduplicate_by_phone(self):
        """Test deduplication by exact phone match."""
        leads = [
            Lead(name="Dr. Ahmed", phone="+213 555 123 456", rating=4.5),
            Lead(name="Dr Ahmed", phone="+213555123456", rating=4.0),
        ]
        result = self.deduplicator.deduplicate(leads)
        assert len(result) == 1
        assert result[0].rating == 4.5  # Higher rated kept

    def test_deduplicate_by_fuzzy_name(self):
        """Test deduplication by fuzzy name matching."""
        leads = [
            Lead(name="Dr. Ahmed Benali", wilaya="Alger"),
            Lead(name="Dr Ahmed Benali", wilaya="Alger"),
        ]
        result = self.deduplicator.deduplicate(leads)
        assert len(result) == 1

    def test_different_wilayas_not_deduplicated(self):
        """Test that same name in different wilayas is not deduplicated."""
        leads = [
            Lead(name="Dr. Ahmed", wilaya="Alger"),
            Lead(name="Dr. Ahmed", wilaya="Oran"),
        ]
        result = self.deduplicator.deduplicate(leads)
        assert len(result) == 2

    def test_empty_list(self):
        """Test deduplication of empty list."""
        result = self.deduplicator.deduplicate([])
        assert result == []

    def test_single_lead(self):
        """Test deduplication of single lead."""
        leads = [Lead(name="Dr. Ahmed")]
        result = self.deduplicator.deduplicate(leads)
        assert len(result) == 1
