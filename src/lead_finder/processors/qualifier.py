"""Lead qualification and scoring."""

from ..models import Lead, LeadQuality


class LeadQualifier:
    """Score and qualify leads based on signals."""

    # Scoring weights
    WEIGHTS = {
        "has_phone": 25,
        "has_website": 15,
        "rating_score": 20,  # Up to 20 points based on rating
        "reviews_score": 20,  # Up to 20 points based on review count
        "complete_address": 10,
        "has_specialty": 10,
    }

    # Thresholds for quality levels
    HIGH_THRESHOLD = 70
    MEDIUM_THRESHOLD = 40

    def qualify(self, lead: Lead) -> Lead:
        """Score and qualify a single lead.

        Args:
            lead: Lead to qualify

        Returns:
            Lead with quality_score and quality_level set
        """
        score = 0.0

        # Phone availability
        if lead.phone:
            score += self.WEIGHTS["has_phone"]

        # Website availability
        if lead.website:
            score += self.WEIGHTS["has_website"]

        # Rating score (0-5 rating -> 0-20 points)
        if lead.rating:
            rating_points = (lead.rating / 5.0) * self.WEIGHTS["rating_score"]
            score += rating_points

        # Reviews score (logarithmic scale, max at ~100 reviews)
        if lead.reviews_count:
            import math
            # log10(100) = 2, so 100 reviews = max score
            reviews_factor = min(math.log10(lead.reviews_count + 1) / 2, 1.0)
            score += reviews_factor * self.WEIGHTS["reviews_score"]

        # Complete address
        if lead.address and lead.wilaya:
            score += self.WEIGHTS["complete_address"]

        # Has specialty
        if lead.specialty:
            score += self.WEIGHTS["has_specialty"]

        # Set quality level
        if score >= self.HIGH_THRESHOLD:
            quality_level = LeadQuality.HIGH
        elif score >= self.MEDIUM_THRESHOLD:
            quality_level = LeadQuality.MEDIUM
        else:
            quality_level = LeadQuality.LOW

        # Update lead
        lead.quality_score = round(score, 1)
        lead.quality_level = quality_level

        return lead

    def qualify_all(self, leads: list[Lead]) -> list[Lead]:
        """Qualify all leads.

        Args:
            leads: List of leads to qualify

        Returns:
            List of qualified leads
        """
        return [self.qualify(lead) for lead in leads]

    def filter_by_quality(
        self,
        leads: list[Lead],
        min_level: LeadQuality = LeadQuality.LOW,
    ) -> list[Lead]:
        """Filter leads by minimum quality level.

        Args:
            leads: List of leads
            min_level: Minimum quality level to include

        Returns:
            Filtered list of leads
        """
        level_order = {
            LeadQuality.HIGH: 3,
            LeadQuality.MEDIUM: 2,
            LeadQuality.LOW: 1,
        }
        min_order = level_order.get(min_level, 0)

        return [
            lead
            for lead in leads
            if lead.quality_level and level_order.get(lead.quality_level, 0) >= min_order
        ]
