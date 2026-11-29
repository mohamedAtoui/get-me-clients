from decimal import Decimal

import httpx
import pytest
from filelock import Timeout

from src.lead_finder.core.orchestrator import LeadFinderOrchestrator
from src.lead_finder.core.preflight import estimate_requests
from src.lead_finder.core.session import SessionStore
from src.lead_finder.gatherers.google_maps import GoogleMapsGatherer
from src.lead_finder.models import BusinessContext, Lead, SearchCriteria, SearchStatus


def criteria():
    return SearchCriteria(
        context=BusinessContext(product="demo", target="clinics"),
        specialties=["cardiology", "dentistry"],
        wilayas=["Alger"],
    )


class Gatherer:
    def __init__(self, fail=False):
        self.calls = []
        self.fail = fail

    async def gather(self, specialty, city, country):
        self.calls.append((city, specialty))
        if self.fail and specialty == "dentistry":
            raise RuntimeError("fixture interruption")
        return [Lead(name=specialty, phone=None)]


@pytest.mark.asyncio
async def test_resume_persists_completed_query_and_retries_only_incomplete(tmp_path):
    store = SessionStore(tmp_path / "sessions.sqlite")
    first = Gatherer(fail=True)
    runner = LeadFinderOrchestrator(store=store, gatherer=first)
    session = await runner.create_search(criteria())
    assert [event async for event in runner.execute_search(session)][-1]["status"] == "error"
    # Reopen the store to simulate a fresh app process.
    reopened = SessionStore(store.path)
    saved = reopened.get(session.search_id)
    assert saved.status is SearchStatus.FAILED
    assert saved.completed_queries == {("Alger", "cardiology")}
    assert len(saved.raw_leads) == 1
    second = Gatherer()
    runner = LeadFinderOrchestrator(store=reopened, gatherer=second)
    events = [event async for event in runner.execute_search(saved)]
    assert second.calls == [("Alger", "dentistry")]
    assert events[-1]["status"] == "completed"
    assert len(reopened.get(session.search_id).leads) == 2


def test_same_search_has_an_exclusive_lock(tmp_path):
    first, second = (
        SessionStore(tmp_path / "sessions.sqlite"),
        SessionStore(tmp_path / "sessions.sqlite"),
    )
    session = first.create(criteria())
    with first.lock(session.search_id):
        with pytest.raises(Timeout):
            with second.lock(session.search_id):
                pass


def test_request_estimate_is_bounded_and_does_not_invent_prices():
    assert estimate_requests(criteria())["maximum_requests"] == 126
    assert estimate_requests(criteria())["estimated_cost_upper_usd"] is None
    estimate = estimate_requests(
        criteria(),
        completed={("Alger", "cardiology")},
        search_price=Decimal("10"),
        details_price=Decimal("20"),
    )
    assert estimate["remaining_queries"] == 1
    assert estimate["estimated_cost_upper_usd"] == "1.23"


@pytest.mark.asyncio
async def test_provider_failure_is_not_silently_empty_and_key_is_redacted():
    gatherer = GoogleMapsGatherer("secret-key")

    async def fail(request):
        return httpx.Response(403, request=request)

    gatherer._client = httpx.AsyncClient(transport=httpx.MockTransport(fail))
    with pytest.raises(RuntimeError) as error:
        await gatherer.gather("cardiology", "Alger", "Algeria")
    assert "secret-key" not in str(error.value)
    await gatherer.close()


@pytest.mark.asyncio
async def test_google_requests_respect_the_application_result_cap():
    gatherer = GoogleMapsGatherer("fake-key")
    gatherer.max_results = 2
    paths = []

    async def respond(request):
        paths.append(request.url.path)
        if "textsearch" in request.url.path:
            return httpx.Response(
                200,
                json={
                    "status": "OK",
                    "results": [{"name": f"Demo {i}", "place_id": str(i)} for i in range(20)],
                    "next_page_token": "unused",
                },
            )
        return httpx.Response(200, json={"status": "OK", "result": {"name": "Demo"}})

    gatherer._client = httpx.AsyncClient(transport=httpx.MockTransport(respond))
    leads = await gatherer.gather("cardiology", "Alger", "Algeria")
    await gatherer.close()
    assert len(leads) == 2
    assert len(paths) == 3  # one text query and exactly two detail requests


def test_api_preflight_and_resume_use_the_durable_session(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from src.api.main import app
    from src.api.routes import leads

    store = SessionStore(tmp_path / "api.sqlite")
    gatherer = Gatherer()
    runner = LeadFinderOrchestrator(store=store, gatherer=gatherer)
    monkeypatch.setattr(leads, "orchestrator", runner)
    session = store.create(criteria())
    with TestClient(app) as client:
        estimate = client.post(
            "/api/search/estimate",
            json={
                "context": {"product": "demo", "target": "clinics"},
                "answers": {"specialties": ["cardiology"], "wilayas": ["Alger"]},
            },
        )
        assert estimate.status_code == 200
        assert estimate.json()["maximum_requests"] == 63
        assert not gatherer.calls
        resumed = client.post(f"/api/search/{session.search_id}/resume")
        assert resumed.status_code == 200
        status = client.get(f"/api/search/{session.search_id}/status")
        assert status.json()["status"] == "completed"
        assert len(client.get(f"/api/search/{session.search_id}/results").json()["leads"]) == 2
