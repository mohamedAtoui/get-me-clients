"""Question generation API routes."""

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ...lead_finder.models import BusinessContext
from ...lead_finder.questions import QuestionGenerator

router = APIRouter(prefix="/api/questions", tags=["questions"])


class QuestionRequest(BaseModel):
    """Request to generate questions."""

    product: str
    target: str
    location: str = "Algeria"
    industry: str | None = None
    notes: str | None = None


class QuestionResponse(BaseModel):
    """Response with generated questions."""

    questions: list[dict[str, Any]]


@router.post("", response_model=QuestionResponse)
async def generate_questions(request: QuestionRequest) -> QuestionResponse:
    """Generate clarifying questions based on business context."""
    try:
        context = BusinessContext(
            product=request.product,
            target=request.target,
            location=request.location,
            industry=request.industry,
            notes=request.notes,
        )

        generator = QuestionGenerator()
        questions = await generator.generate(context)

        return QuestionResponse(questions=questions)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
