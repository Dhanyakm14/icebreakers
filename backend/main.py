from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from llm import extract_requirements
from models import RequirementRequest, RequirementResponse

app = FastAPI(title="AI Requirement Clarifier")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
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
        raise HTTPException(
            status_code=500,
            detail="An unexpected server error occurred.",
        ) from None

    # Keep this endpoint from returning any item as confirmed.
    requirements = [
        item.model_copy(update={"status": "unclear"})
        if item.status.strip().lower() == "confirmed"
        else item
        for item in requirements
    ]
    return RequirementResponse(requirements=requirements)