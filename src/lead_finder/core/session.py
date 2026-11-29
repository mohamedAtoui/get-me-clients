"""Durable SQLite sessions, checkpointed at completed-query boundaries."""

import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from pathlib import Path

from filelock import FileLock

from ..models import Lead, SearchStatus
from ..models.search_criteria import SearchCriteria, SearchJob


class SearchSession:
    def __init__(self, criteria: SearchCriteria):
        self.search_id = str(uuid.uuid4())
        self.criteria = criteria
        self.status = SearchStatus.PENDING
        self.leads: list[Lead] = []
        self.raw_leads: list[Lead] = []
        self.completed_queries: set[tuple[str, str]] = set()
        self.progress = 0
        self.current_wilaya: str | None = None
        self.error_message: str | None = None

    def to_job(self) -> SearchJob:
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

    def start(self):
        self.status = SearchStatus.PROCESSING
        self.error_message = None

    def update_progress(self, wilaya, wilaya_index):
        self.current_wilaya = wilaya
        total = len(set(self.criteria.wilayas)) * len(set(self.criteria.specialties))
        self.progress = int(100 * len(self.completed_queries) / total) if total else 0

    def complete(self):
        self.status = SearchStatus.COMPLETED
        self.progress = 100
        self.current_wilaya = None

    def fail(self, error):
        self.status = SearchStatus.FAILED
        self.error_message = error

    def to_record(self):
        return {
            "version": 1,
            "search_id": self.search_id,
            "criteria": self.criteria.model_dump(mode="json"),
            "status": self.status.value,
            "leads": [lead.model_dump(mode="json") for lead in self.leads],
            "raw_leads": [lead.model_dump(mode="json") for lead in self.raw_leads],
            "completed_queries": sorted(self.completed_queries),
            "progress": self.progress,
            "current_wilaya": self.current_wilaya,
            "error_message": self.error_message,
        }

    @classmethod
    def from_record(cls, record):
        if record["version"] != 1:
            raise ValueError("unsupported search-session version")
        session = cls(SearchCriteria.model_validate(record["criteria"]))
        session.search_id = str(uuid.UUID(record["search_id"]))
        session.status = SearchStatus(record["status"])
        session.leads = [Lead.model_validate(row) for row in record["leads"]]
        session.raw_leads = [Lead.model_validate(row) for row in record["raw_leads"]]
        session.completed_queries = {tuple(row) for row in record["completed_queries"]}
        session.progress = record["progress"]
        session.current_wilaya = record["current_wilaya"]
        session.error_message = record["error_message"]
        return session


class SessionStore:
    def __init__(self, path: Path | None = None):
        self.path = path or Path(os.environ.get("LEAD_FINDER_SESSION_DB", "data/searches.sqlite3"))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, payload TEXT NOT NULL)"
            )

    @contextmanager
    def _connect(self):
        connection = sqlite3.connect(self.path, timeout=10)
        try:
            connection.execute("PRAGMA synchronous=FULL")
            with connection:
                yield connection
        finally:
            connection.close()

    def lock(self, search_id):
        # Validate before building any filesystem path.
        identifier = str(uuid.UUID(search_id))
        return FileLock(str(self.path) + f".{identifier}.lock", timeout=0)

    def create(self, criteria):
        session = SearchSession(criteria)
        self.save(session)
        return session

    def save(self, session):
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO sessions VALUES (?, ?) "
                "ON CONFLICT(id) DO UPDATE SET payload=excluded.payload",
                (session.search_id, json.dumps(session.to_record())),
            )

    def get(self, search_id):
        with self._connect() as connection:
            row = connection.execute(
                "SELECT payload FROM sessions WHERE id=?", (search_id,)
            ).fetchone()
        return SearchSession.from_record(json.loads(row[0])) if row else None

    def delete(self, search_id):
        with self._connect() as connection:
            connection.execute("DELETE FROM sessions WHERE id=?", (search_id,))

    def list_all(self):
        with self._connect() as connection:
            rows = connection.execute("SELECT payload FROM sessions").fetchall()
        return [SearchSession.from_record(json.loads(row[0])) for row in rows]


session_store = SessionStore()
