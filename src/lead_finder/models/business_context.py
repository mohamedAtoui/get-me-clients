"""Business context model for lead generation."""

from typing import Optional

from pydantic import BaseModel


class BusinessContext(BaseModel):
    """Represents the user's business context for lead generation."""

    # What the user sells
    product: str

    # Who they want to target
    target: str

    # Location focus
    location: str = "Algeria"

    # Additional context
    industry: Optional[str] = None
    notes: Optional[str] = None

    def to_prompt_context(self) -> str:
        """Convert to context string for AI prompts."""
        parts = [
            f"Product/Service: {self.product}",
            f"Target Audience: {self.target}",
            f"Location: {self.location}",
        ]
        if self.industry:
            parts.append(f"Industry: {self.industry}")
        if self.notes:
            parts.append(f"Additional Notes: {self.notes}")
        return "\n".join(parts)
