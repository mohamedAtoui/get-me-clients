"""Run bounded searches, committing leads and completion together after each query."""

from typing import AsyncGenerator

from filelock import Timeout

from ..config import get_settings
from ..exporters.excel import ExcelExporter
from ..gatherers.google_maps import GoogleMapsGatherer
from ..models import Lead, SearchStatus
from ..processors.deduplicator import Deduplicator
from ..processors.normalizer import PhoneNormalizer
from ..processors.qualifier import LeadQualifier
from .preflight import estimate_requests
from .rate_limiter import RateLimiter
from .session import SearchSession, session_store


class LeadFinderOrchestrator:
    def __init__(self, *, store=None, gatherer=None):
        self.settings = get_settings()
        self.store = store or session_store
        self.rate_limiter = RateLimiter(self.settings.gmaps_requests_per_minute)
        self.normalizer = PhoneNormalizer()
        self.deduplicator = Deduplicator()
        self.qualifier = LeadQualifier()
        self.exporter = ExcelExporter()
        self.gatherer = gatherer
        if self.gatherer is None and self.settings.google_maps_api_key:
            self.gatherer = GoogleMapsGatherer(
                api_key=self.settings.google_maps_api_key, rate_limiter=self.rate_limiter
            )

    async def create_search(self, criteria):
        if not criteria.wilayas or not criteria.specialties:
            raise ValueError("select at least one wilaya and specialty")
        return self.store.create(criteria)

    def preflight(self, criteria, *, completed=()):
        return estimate_requests(
            criteria,
            completed=completed,
            search_price=self.settings.gmaps_search_price_per_1000,
            details_price=self.settings.gmaps_details_price_per_1000,
        )

    async def execute_search(self, session: SearchSession) -> AsyncGenerator[dict, None]:
        try:
            lock = self.store.lock(session.search_id)
            lock.acquire()
        except Timeout:
            yield {"status": "error", "message": "This search is already running."}
            return
        try:
            saved = self.store.get(session.search_id)
            if saved is None:
                raise ValueError("search not found")
            session.__dict__.update(saved.__dict__)
            if session.status == SearchStatus.COMPLETED:
                yield {"status": "completed", "progress": 100, "leads_found": len(session.leads)}
                return
            session.start()
            self.store.save(session)
            if self.gatherer is None:
                raise RuntimeError("Google Maps API is not configured")
            for wilaya in dict.fromkeys(session.criteria.wilayas):
                for specialty in dict.fromkeys(session.criteria.specialties):
                    key = (wilaya, specialty)
                    if key in session.completed_queries:
                        continue
                    session.update_progress(wilaya, 0)
                    self.store.save(session)
                    yield {
                        "status": "processing",
                        "progress": session.progress,
                        "current_wilaya": wilaya,
                        "leads_found": len(session.raw_leads),
                    }
                    if isinstance(self.gatherer, GoogleMapsGatherer):
                        self.gatherer.max_pages = session.criteria.max_pages_per_query
                        self.gatherer.max_results = session.criteria.max_results_per_query
                    # Failed or partial queries must never be checkpointed complete.
                    leads: list[Lead] = await self.gatherer.gather(specialty, wilaya, "Algeria")
                    for lead in leads:
                        lead.wilaya, lead.specialty = wilaya, specialty
                        if lead.phone:
                            lead.phone = self.normalizer.normalize(lead.phone)
                    session.raw_leads.extend(leads)
                    session.completed_queries.add(key)
                    session.update_progress(wilaya, 0)
                    self.store.save(session)  # one transaction for results + completion
            session.leads = self.qualifier.qualify_all(
                self.deduplicator.deduplicate(session.raw_leads)
            )
            session.leads.sort(key=lambda lead: lead.quality_score or 0, reverse=True)
            session.complete()
            self.store.save(session)
            yield {
                "status": "completed",
                "progress": 100,
                "leads_found": len(session.leads),
                "leads": [lead.model_dump() for lead in session.leads],
            }
        except Exception as error:
            session.fail(str(error))
            self.store.save(session)
            yield {"status": "error", "message": str(error), "search_id": session.search_id}
        finally:
            try:
                if isinstance(self.gatherer, GoogleMapsGatherer):
                    await self.gatherer.close()
            finally:
                lock.release()

    def get_session(self, search_id):
        return self.store.get(search_id)

    def export_to_excel(self, session):
        return self.exporter.export(session.leads)
