"""Phone number normalization for Algeria."""

import re


class PhoneNormalizer:
    """Normalize phone numbers to Algeria +213 format."""

    # Algeria country code
    COUNTRY_CODE = "+213"

    # Valid Algeria phone prefixes (mobile and landline)
    MOBILE_PREFIXES = ["5", "6", "7"]
    LANDLINE_PREFIXES = ["2", "3", "4"]

    def normalize(self, phone: str) -> str:
        """Normalize phone number to international format.

        Args:
            phone: Raw phone number string

        Returns:
            Normalized phone in +213 XXX XXX XXX format
        """
        if not phone:
            return ""

        # Remove all non-digit characters except +
        cleaned = re.sub(r"[^\d+]", "", phone)

        # Remove leading + if present
        if cleaned.startswith("+"):
            cleaned = cleaned[1:]

        # Handle different formats
        if cleaned.startswith("213"):
            # Already has country code
            cleaned = cleaned[3:]
        elif cleaned.startswith("00213"):
            # International format with 00
            cleaned = cleaned[5:]
        elif cleaned.startswith("0"):
            # Local format with leading 0
            cleaned = cleaned[1:]

        # Remove any remaining leading zeros
        cleaned = cleaned.lstrip("0")

        # Validate length (should be 9 digits for Algeria)
        if len(cleaned) != 9:
            # Return original if can't normalize
            return phone

        # Validate prefix
        first_digit = cleaned[0]
        valid_prefixes = self.MOBILE_PREFIXES + self.LANDLINE_PREFIXES
        if first_digit not in valid_prefixes:
            return phone

        # Format as +213 XXX XXX XXX
        return f"{self.COUNTRY_CODE} {cleaned[:3]} {cleaned[3:6]} {cleaned[6:]}"

    def extract_digits(self, phone: str) -> str:
        """Extract only digits from phone number."""
        return re.sub(r"\D", "", phone)

    def is_valid_algeria_number(self, phone: str) -> bool:
        """Check if phone number is valid Algeria number."""
        digits = self.extract_digits(phone)

        # Remove country code if present
        if digits.startswith("213"):
            digits = digits[3:]
        elif digits.startswith("00213"):
            digits = digits[5:]
        elif digits.startswith("0"):
            digits = digits[1:]

        # Check length
        if len(digits) != 9:
            return False

        # Check prefix
        first_digit = digits[0]
        valid_prefixes = self.MOBILE_PREFIXES + self.LANDLINE_PREFIXES
        return first_digit in valid_prefixes
