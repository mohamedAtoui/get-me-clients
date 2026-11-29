"""Lead search API routes."""

from typing import Any

from fastapi import APIRouter, BackgroundTasks, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from ...lead_finder.core import LeadFinderOrchestrator
from ...lead_finder.models import BusinessContext, SearchStatus
from ...lead_finder.models.search_criteria import SearchCriteria

router = APIRouter(prefix="/api/search", tags=["search"])

# Global orchestrator
orchestrator = LeadFinderOrchestrator()


class SearchRequest(BaseModel):
    """Request to start a search."""

    context: dict[str, Any]
    answers: dict[str, Any]


class SearchResponse(BaseModel):
    """Response after starting a search."""

    search_id: str
    status: str
    estimated_leads: int | None = None


class StatusResponse(BaseModel):
    """Response for search status."""

    search_id: str
    status: str
    progress: int
    current_wilaya: str | None = None
    leads_found: int


async def run_search(search_id: str):
    """Background task to run the search."""
    session = orchestrator.get_session(search_id)
    if not session:
        return

    async for _ in orchestrator.execute_search(session):
        # Progress updates are stored in session
        pass


def build_criteria(request: SearchRequest) -> SearchCriteria:
    practice_type = request.answers.get("practice_type")
    if isinstance(practice_type, list):
        practice_type = ", ".join(practice_type) or None
    return SearchCriteria(
        context=BusinessContext(
            product=request.context.get("product", ""),
            target=request.context.get("target", ""),
            location=request.context.get("location", "Algeria"),
        ),
        specialties=request.answers.get("specialties", []),
        wilayas=request.answers.get("wilayas", []),
        practice_type=practice_type,
        raw_answers=request.answers,
        max_pages_per_query=request.answers.get("max_pages_per_query", 3),
        max_results_per_query=request.answers.get("max_results_per_query", 60),
    )


@router.post("/estimate")
async def estimate_search(request: SearchRequest):
    """No provider calls: show bounded requests and user-configured cost estimate."""
    return orchestrator.preflight(build_criteria(request))


@router.post("/{search_id}/resume", response_model=SearchResponse)
async def resume_search(search_id: str, background_tasks: BackgroundTasks):
    session = orchestrator.get_session(search_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Search not found")
    if session.status == SearchStatus.COMPLETED:
        raise HTTPException(status_code=409, detail="Search is already completed")
    background_tasks.add_task(run_search, search_id)
    return SearchResponse(search_id=search_id, status=session.status.value)


@router.post("", response_model=SearchResponse)
async def start_search(request: SearchRequest, background_tasks: BackgroundTasks) -> SearchResponse:
    """Start a new lead search."""
    try:
        criteria = build_criteria(request)

        # Create session
        session = await orchestrator.create_search(criteria)

        # Start background search
        background_tasks.add_task(run_search, session.search_id)

        # Estimate leads (rough: 10 per specialty per wilaya)
        estimated = len(criteria.specialties) * len(criteria.wilayas) * 10

        return SearchResponse(
            search_id=session.search_id,
            status=session.status.value,
            estimated_leads=estimated,
        )

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from None
    except Exception:
        raise HTTPException(status_code=500, detail="Could not create search") from None


@router.get("/{search_id}/status", response_model=StatusResponse)
async def get_status(search_id: str) -> StatusResponse:
    """Get search status."""
    session = orchestrator.get_session(search_id)
    if not session:
        raise HTTPException(status_code=404, detail="Search not found")

    return StatusResponse(
        search_id=session.search_id,
        status=session.status.value,
        progress=session.progress,
        current_wilaya=session.current_wilaya,
        leads_found=len(session.leads),
    )


@router.get("/{search_id}/results")
async def get_results(search_id: str) -> dict[str, Any]:
    """Get search results."""
    session = orchestrator.get_session(search_id)
    if not session:
        raise HTTPException(status_code=404, detail="Search not found")

    return {
        "search_id": session.search_id,
        "status": session.status.value,
        "leads_count": len(session.leads),
        "leads": [lead.model_dump() for lead in session.leads],
    }


@router.get("/{search_id}/download")
async def download_excel(search_id: str) -> StreamingResponse:
    """Download search results as Excel."""
    session = orchestrator.get_session(search_id)
    if not session:
        raise HTTPException(status_code=404, detail="Search not found")

    if session.status != SearchStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="Search not completed yet")

    # Export to Excel
    excel_bytes = orchestrator.export_to_excel(session)
    filename = f"leads_{search_id}.xlsx"

    return StreamingResponse(
        iter([excel_bytes]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
