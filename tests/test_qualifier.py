"""Tests for lead qualifier."""

import pytest

from src.lead_finder.models import Lead, LeadQuality
from src.lead_finder.processors.qualifier import LeadQualifier


class TestLeadQualifier:
    """Test cases for LeadQualifier."""

    def setup_method(self):
        """Set up test fixtures."""
        self.qualifier = LeadQualifier()

    def test_high_quality_lead(self):
        """Test qualification of high quality lead."""
        lead = Lead(
            name="Dr. Ahmed",
            phone="+213 555 123 456",
            website="https://example.com",
            rating=4.8,
            reviews_count=50,
            address="123 Main St",
            wilaya="Alger",
            specialty="Cardiologist",
        )
        result = self.qualifier.qualify(lead)
        assert result.quality_level == LeadQuality.HIGH
        assert result.quality_score is not None
        assert result.quality_score >= 70

    def test_medium_quality_lead(self):
        """Test qualification of medium quality lead."""
        lead = Lead(
            name="Dr. Ahmed",
            phone="+213 555 123 456",
            rating=3.5,
            specialty="Cardiologist",
        )
        result = self.qualifier.qualify(lead)
        assert result.quality_level == LeadQuality.MEDIUM

    def test_low_quality_lead(self):
        """Test qualification of low quality lead."""
        lead = Lead(name="Dr. Ahmed")
        result = self.qualifier.qualify(lead)
        assert result.quality_level == LeadQuality.LOW
        assert result.quality_score is not None
        assert result.quality_score < 40

    def test_qualify_all(self):
        """Test qualifying multiple leads."""
        leads = [
            Lead(name="Dr. Ahmed", phone="+213 555 123 456"),
            Lead(name="Dr. Benali"),
        ]
        results = self.qualifier.qualify_all(leads)
        assert len(results) == 2
        assert all(lead.quality_level is not None for lead in results)

    def test_filter_by_quality(self):
        """Test filtering by quality level."""
        leads = [
            Lead(name="Dr. High", quality_level=LeadQuality.HIGH),
            Lead(name="Dr. Medium", quality_level=LeadQuality.MEDIUM),
            Lead(name="Dr. Low", quality_level=LeadQuality.LOW),
        ]
        result = self.qualifier.filter_by_quality(leads, LeadQuality.MEDIUM)
        assert len(result) == 2  # HIGH and MEDIUM
