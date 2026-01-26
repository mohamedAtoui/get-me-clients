"""Search session management."""

import uuid
from typing import Optional

from ..models import Lead, SearchStatus
from ..models.search_criteria import SearchCriteria, SearchJob


class SearchSession:
    """Manages a single search session."""

    def __init__(self, criteria: SearchCriteria):
        self.search_id = str(uuid.uuid4())[:8]
        self.criteria = criteria
        self.status = SearchStatus.PENDING
        self.leads: list[Lead] = []
        self.progress = 0
        self.current_wilaya: Optional[str] = None
        self.error_message: Optional[str] = None

    def to_job(self) -> SearchJob:
        """Convert to SearchJob model."""
        return SearchJob(
            search_id=self.search_id,
            status=self.status,
            criteria=self.criteria,
            progress=self.progress,
            current_wilaya=self.current_wilaya,
            leads_found=len(self.leads),
            total_wilayas=len(self.criteria.wilayas),
            leads=[lead.model_dump() for lead in self.leads],
            error_message=self.error_message,
        )

    def start(self) -> None:
        """Mark session as processing."""
        self.status = SearchStatus.PROCESSING

    def update_progress(self, wilaya: str, wilaya_index: int) -> None:
        """Update progress for current wilaya."""
        self.current_wilaya = wilaya
        total = len(self.criteria.wilayas)
        if total > 0:
            self.progress = int((wilaya_index / total) * 100)

    def add_leads(self, new_leads: list[Lead]) -> None:
        """Add leads to session."""
        self.leads.extend(new_leads)

    def complete(self) -> None:
        """Mark session as completed."""
        self.status = SearchStatus.COMPLETED
        self.progress = 100
        self.current_wilaya = None

    def fail(self, error: str) -> None:
        """Mark session as failed."""
        self.status = SearchStatus.FAILED
        self.error_message = error


class SessionStore:
    """In-memory store for search sessions."""

    def __init__(self):
        self._sessions: dict[str, SearchSession] = {}

    def create(self, criteria: SearchCriteria) -> SearchSession:
        """Create a new session."""
        session = SearchSession(criteria)
        self._sessions[session.search_id] = session
        return session

    def get(self, search_id: str) -> Optional[SearchSession]:
        """Get session by ID."""
        return self._sessions.get(search_id)

    def delete(self, search_id: str) -> None:
        """Delete a session."""
        self._sessions.pop(search_id, None)

    def list_all(self) -> list[SearchSession]:
        """List all sessions."""
        return list(self._sessions.values())


# Global session store
session_store = SessionStore()
