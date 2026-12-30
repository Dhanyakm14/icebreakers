from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from models import RequirementItem, RequirementRequest, RequirementResponse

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


@app.get("/")
def home():
    return {
        "message": "AI Requirement Clarifier Backend is running!"
    }


@app.post("/analyze", response_model=RequirementResponse)
def analyze(request: RequirementRequest) -> RequirementResponse:
    return RequirementResponse(
        requirements=[
            RequirementItem(
                id="temporary-sample",
                category="feature",
                label="Temporary sample response",
                status="unclear",
                value=None,
                quote=None,
                question="What exactly do you want to build?",
                priority=1,
                readings=[],
            )
        ]
    )