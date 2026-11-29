"""Search criteria and status models."""

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field

from .business_context import BusinessContext


class SearchStatus(str, Enum):
    """Search job status."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class SearchCriteria(BaseModel):
    """Criteria for lead search."""

    # Business context
    context: BusinessContext

    # Search parameters from answers
    specialties: list[str] = Field(default_factory=list)
    wilayas: list[str] = Field(default_factory=list)
    practice_type: Optional[str] = None  # private, public, both

    max_pages_per_query: int = Field(default=3, ge=1, le=3)
    max_results_per_query: int = Field(default=60, ge=1, le=60)

    # Additional filters
    min_rating: Optional[float] = None
    min_reviews: Optional[int] = None

    # Raw answers from questions
    raw_answers: dict[str, Any] = Field(default_factory=dict)


class SearchJob(BaseModel):
    """Represents an active search job."""

    search_id: str
    status: SearchStatus = SearchStatus.PENDING
    criteria: SearchCriteria

    # Progress tracking
    progress: int = 0
    current_wilaya: Optional[str] = None
    leads_found: int = 0
    total_wilayas: int = 0

    # Results
    leads: list[Any] = Field(default_factory=list)
    error_message: Optional[str] = None
