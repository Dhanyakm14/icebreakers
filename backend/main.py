import logging
import os
import uuid

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from llm import extract_requirements
from models import (
    FinalBriefResponse,
    ReadingSelectionRequest,
    RequirementRequest,
    RequirementResponse,
    SayMoreRequest,
)
from verify import verify_requirements

logger = logging.getLogger(__name__)

app = FastAPI(title="AI Requirement Clarifier")

# Temporary process-local storage; analyses disappear when the server restarts.
analysis_store: dict[str, RequirementResponse] = {}

frontend_origin = os.getenv("FRONTEND_ORIGIN", "").strip()
allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
if frontend_origin and frontend_origin != "*":
    allowed_origins.append(frontend_origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

@app.exception_handler(RequestValidationError)
async def handle_invalid_request(
    _request: Request, _exception: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={"detail": "Invalid request body."},
    )


@app.get("/")
def home():
    return {
        "message": "AI Requirement Clarifier Backend is running!"
    }


@app.post("/analyze", response_model=RequirementResponse)
def analyze(request: RequirementRequest) -> RequirementResponse:
    if not request.text.strip():
        raise HTTPException(
            status_code=400,
            detail="Request text must not be empty.",
        )

    analysis_id = str(uuid.uuid4())
    try:
        requirements = extract_requirements(request.text)
    except TimeoutError:
        raise HTTPException(
            status_code=504,
            detail="Requirement analysis timed out.",
        ) from None
    except (RuntimeError, ValueError):
        raise HTTPException(
            status_code=502,
            detail="Requirement analysis service failed.",
        ) from None
    except Exception:
        logger.exception("Unexpected exception in /analyze")
        raise HTTPException(
            status_code=500,
            detail="An unexpected server error occurred.",
        ) from None

    # Re-check all statuses from request evidence, not extractor-provided status.
    requirements = verify_requirements(request.text, requirements)
    response = RequirementResponse(
        requirements=requirements,
        analysis_id=analysis_id,
    )
    analysis_store[analysis_id] = response
    return response


@app.post("/select-reading", response_model=RequirementResponse)
def select_reading(
    request: ReadingSelectionRequest,
) -> RequirementResponse:
    analysis = analysis_store.get(request.analysis_id)
    if analysis is None:
        raise HTTPException(
            status_code=404,
            detail="Analysis not found.",
        )

    requirement_index = next(
        (
            index
            for index, item in enumerate(analysis.requirements)
            if item.id == request.requirement_id
        ),
        None,
    )
    if requirement_index is None:
        raise HTTPException(
            status_code=404,
            detail="Requirement not found in this analysis.",
        )

    requirement = analysis.requirements[requirement_index]
    if (
        len(requirement.readings) != 2
        or request.selected_reading not in requirement.readings
    ):
        raise HTTPException(
            status_code=400,
            detail="Selected reading is not one of the two available readings.",
        )

    updated_requirement = requirement.model_copy(
        update={
            "value": request.selected_reading,
            "status": "confirmed",
            "confirmation_source": "client_choice",
        }
    )
    updated_requirements = list(analysis.requirements)
    updated_requirements[requirement_index] = updated_requirement
    updated_analysis = analysis.model_copy(
        update={"requirements": updated_requirements}
    )
    analysis_store[request.analysis_id] = updated_analysis
    return updated_analysis


@app.post("/say-more", response_model=RequirementResponse)
def say_more(request: SayMoreRequest) -> RequirementResponse:
    analysis = analysis_store.get(request.analysis_id)
    if analysis is None:
        raise HTTPException(
            status_code=404,
            detail="Analysis not found.",
        )

    requirement_index = next(
        (
            index
            for index, item in enumerate(analysis.requirements)
            if item.id == request.requirement_id
        ),
        None,
    )
    if requirement_index is None:
        raise HTTPException(
            status_code=404,
            detail="Requirement not found in this analysis.",
        )

    requirement = analysis.requirements[requirement_index]
    if len(requirement.readings) != 2:
        raise HTTPException(
            status_code=400,
            detail="This requirement does not have exactly two readings.",
        )

    updated_requirement = requirement.model_copy(
        update={
            "status": "unclear",
            "confirmation_source": None,
        }
    )
    updated_requirements = list(analysis.requirements)
    updated_requirements[requirement_index] = updated_requirement
    updated_analysis = analysis.model_copy(
        update={"requirements": updated_requirements}
    )
    analysis_store[request.analysis_id] = updated_analysis
    return updated_analysis


def _build_final_brief(analysis: RequirementResponse) -> str:
    """Format a brief using only the stored requirements."""
    category_titles = {
        "deliverable": "Deliverables",
        "feature": "Features",
        "constraint": "Constraints",
        "date": "Timeline",
        "responsibility": "Responsibilities",
    }
    sections: dict[str, list[str]] = {}

    for requirement in analysis.requirements:
        category = " ".join(requirement.category.split()).casefold()
        section = category_titles.get(category, category.title() or "Other")
        label = " ".join(requirement.label.split())
        value = " ".join(requirement.value.split()) if requirement.value else ""

        if requirement.status.strip().casefold() == "confirmed" and value:
            if requirement.polarity == "excluded":
                detail = f"Excluded ({value})"
            else:
                detail = value
        else:
            detail = "To be confirmed"

        sections.setdefault(section, []).append(f"- {label}: {detail}")

    lines = ["FINAL REQUIREMENTS BRIEF"]
    if not sections:
        lines.extend(["", "No requirements recorded."])
    else:
        for section, items in sections.items():
            lines.extend(["", section, *items])

    return "\n".join(lines)


@app.get(
    "/final-brief/{analysis_id}",
    response_model=FinalBriefResponse,
)
def get_final_brief(analysis_id: str) -> FinalBriefResponse:
    analysis = analysis_store.get(analysis_id)
    if analysis is None:
        raise HTTPException(
            status_code=404,
            detail="Analysis not found.",
        )

    return FinalBriefResponse(
        analysis_id=analysis_id,
        brief=_build_final_brief(analysis),
    )