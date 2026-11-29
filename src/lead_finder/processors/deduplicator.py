"""Lead deduplication using phone and fuzzy name matching."""

from rapidfuzz import fuzz

from ..models import Lead
from .normalizer import PhoneNormalizer


class Deduplicator:
    """Remove duplicate leads."""

    def __init__(self, name_threshold: int = 85):
        """Initialize deduplicator.

        Args:
            name_threshold: Minimum fuzzy match score (0-100) to consider names as duplicates
        """
        self.name_threshold = name_threshold
        self.normalizer = PhoneNormalizer()

    def deduplicate(self, leads: list[Lead]) -> list[Lead]:
        """Remove duplicate leads based on phone and name.

        Priority:
        1. Exact phone match -> keep higher quality lead
        2. Fuzzy name match (>threshold) in same city -> keep higher quality lead

        Args:
            leads: List of leads to deduplicate

        Returns:
            Deduplicated list of leads
        """
        if not leads:
            return []

        # Group by normalized phone
        phone_groups: dict[str, list[Lead]] = {}
        no_phone_leads: list[Lead] = []

        for lead in leads:
            if lead.phone:
                # Normalize phone for comparison
                normalized = self.normalizer.extract_digits(lead.phone)
                if normalized not in phone_groups:
                    phone_groups[normalized] = []
                phone_groups[normalized].append(lead)
            else:
                no_phone_leads.append(lead)

        # Keep best lead from each phone group
        unique_leads: list[Lead] = []
        for phone_leads in phone_groups.values():
            best = self._select_best_lead(phone_leads)
            unique_leads.append(best)

        # Deduplicate no-phone leads by fuzzy name + city
        unique_no_phone = self._dedupe_by_name(no_phone_leads)

        # Final deduplication: check if no-phone leads match phone leads by name
        final_no_phone: list[Lead] = []
        for lead in unique_no_phone:
            is_duplicate = False
            for existing in unique_leads:
                if self._is_name_duplicate(lead, existing):
                    is_duplicate = True
                    break
            if not is_duplicate:
                final_no_phone.append(lead)

        return unique_leads + final_no_phone

    def _dedupe_by_name(self, leads: list[Lead]) -> list[Lead]:
        """Deduplicate leads by fuzzy name matching within same city."""
        if not leads:
            return []

        unique: list[Lead] = []

        for lead in leads:
            is_duplicate = False
            for existing in unique:
                if self._is_name_duplicate(lead, existing):
                    # Keep the one with more info
                    if self._lead_quality_score(lead) > self._lead_quality_score(existing):
                        unique.remove(existing)
                        unique.append(lead)
                    is_duplicate = True
                    break

            if not is_duplicate:
                unique.append(lead)

        return unique

    def _is_name_duplicate(self, lead1: Lead, lead2: Lead) -> bool:
        """Check if two leads are duplicates by name."""
        # A name alone is weak identity evidence; require a shared location.
        shared_location = False
        for field in ("city", "wilaya"):
            first, second = getattr(lead1, field), getattr(lead2, field)
            if first and second:
                if first.strip().casefold() != second.strip().casefold():
                    return False
                shared_location = True
        if not shared_location:
            return False

        # Fuzzy name match
        score = fuzz.ratio(
            lead1.name.lower().strip(),
            lead2.name.lower().strip(),
        )
        return score >= self.name_threshold

    def _select_best_lead(self, leads: list[Lead]) -> Lead:
        """Select the best lead from a group."""
        if len(leads) == 1:
            return leads[0]

        return max(leads, key=self._lead_quality_score)

    def _lead_quality_score(self, lead: Lead) -> int:
        """Calculate a simple quality score for comparison."""
        score = 0

        if lead.phone:
            score += 10
        if lead.website:
            score += 5
        if lead.rating:
            score += int(lead.rating)
        if lead.reviews_count:
            score += min(lead.reviews_count // 10, 10)
        if lead.address:
            score += 3

        return score
