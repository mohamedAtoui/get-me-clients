"""Main workflow orchestrator for lead finding."""

from typing import AsyncGenerator, Optional

from ..config import get_settings
from ..exporters.excel import ExcelExporter
from ..gatherers.google_maps import GoogleMapsGatherer
from ..gatherers.registry import gatherer_registry
from ..models import Lead, SearchCriteria
from ..processors.deduplicator import Deduplicator
from ..processors.normalizer import PhoneNormalizer
from ..processors.qualifier import LeadQualifier
from .rate_limiter import RateLimiter
from .session import SearchSession, session_store


class LeadFinderOrchestrator:
    """Coordinates the lead finding workflow."""

    def __init__(self):
        settings = get_settings()
        self.rate_limiter = RateLimiter(settings.gmaps_requests_per_minute)
        self.normalizer = PhoneNormalizer()
        self.deduplicator = Deduplicator()
        self.qualifier = LeadQualifier()
        self.exporter = ExcelExporter()

        # Register gatherers
        if settings.google_maps_api_key:
            google_gatherer = GoogleMapsGatherer(
                api_key=settings.google_maps_api_key,
                rate_limiter=self.rate_limiter,
            )
            gatherer_registry.register("google_maps", google_gatherer)

    async def create_search(self, criteria: SearchCriteria) -> SearchSession:
        """Create a new search session."""
        return session_store.create(criteria)

    async def execute_search(
        self, session: SearchSession
    ) -> AsyncGenerator[dict, None]:
        """Execute the search and yield progress updates."""
        session.start()

        try:
            all_leads: list[Lead] = []
            wilayas = session.criteria.wilayas
            specialties = session.criteria.specialties

            gatherer = gatherer_registry.get("google_maps")
            if not gatherer:
                session.fail("Google Maps gatherer not configured")
                yield {"status": "error", "message": "Google Maps API not configured"}
                return

            # Search each wilaya
            for idx, wilaya in enumerate(wilayas):
                session.update_progress(wilaya, idx)
                yield {
                    "status": "processing",
                    "progress": session.progress,
                    "current_wilaya": wilaya,
                    "leads_found": len(all_leads),
                }

                # Search each specialty in this wilaya
                for specialty in specialties:
                    leads = await gatherer.gather(
                        specialty=specialty,
                        city=wilaya,
                        country="Algeria",
                    )

                    # Process leads
                    for lead in leads:
                        lead.wilaya = wilaya
                        lead.specialty = specialty
                        if lead.phone:
                            lead.phone = self.normalizer.normalize(lead.phone)

                    all_leads.extend(leads)

            # Deduplicate
            unique_leads = self.deduplicator.deduplicate(all_leads)

            # Qualify leads
            qualified_leads = self.qualifier.qualify_all(unique_leads)

            # Sort by quality score
            qualified_leads.sort(
                key=lambda x: x.quality_score or 0,
                reverse=True,
            )

            session.leads = qualified_leads
            session.complete()

            yield {
                "status": "completed",
                "progress": 100,
                "leads_found": len(qualified_leads),
                "leads": [lead.model_dump() for lead in qualified_leads],
            }

        except Exception as e:
            session.fail(str(e))
            yield {"status": "error", "message": str(e)}

    def get_session(self, search_id: str) -> Optional[SearchSession]:
        """Get a search session."""
        return session_store.get(search_id)

    def export_to_excel(self, session: SearchSession) -> bytes:
        """Export session leads to Excel."""
        return self.exporter.export(session.leads)
