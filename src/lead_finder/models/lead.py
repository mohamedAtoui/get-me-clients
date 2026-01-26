"""Lead data model."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class LeadQuality(str, Enum):
    """Lead quality score."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Lead(BaseModel):
    """Represents a potential client lead."""

    # Basic info
    name: str
    specialty: Optional[str] = None
    address: Optional[str] = None
    wilaya: Optional[str] = None
    city: Optional[str] = None

    # Contact info
    phone: Optional[str] = None
    website: Optional[str] = None

    # Google Maps data
    rating: Optional[float] = None
    reviews_count: Optional[int] = None
    place_id: Optional[str] = None

    # Qualification
    quality_score: Optional[float] = Field(default=None, ge=0, le=100)
    quality_level: Optional[LeadQuality] = None

    # Metadata
    source: str = "google_maps"

    def has_contact_info(self) -> bool:
        """Check if lead has contact information."""
        return bool(self.phone or self.website)

    def to_excel_row(self) -> dict:
        """Convert to Excel row format."""
        return {
            "Name": self.name,
            "Specialty": self.specialty or "",
            "Address": self.address or "",
            "Wilaya": self.wilaya or "",
            "City": self.city or "",
            "Phone": self.phone or "",
            "Website": self.website or "",
            "Rating": self.rating or "",
            "Reviews": self.reviews_count or "",
            "Quality Score": self.quality_score or "",
            "Quality Level": self.quality_level.value if self.quality_level else "",
        }
