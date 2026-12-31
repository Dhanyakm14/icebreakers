from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


class RequirementRequest(BaseModel):
    text: str


class ReadingSelectionRequest(BaseModel):
    analysis_id: str
    requirement_id: str
    selected_reading: str

    @field_validator("analysis_id", "requirement_id", "selected_reading")
    @classmethod
    def reject_blank_values(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("This field cannot be empty or whitespace-only.")
        return value


class SayMoreRequest(BaseModel):
    analysis_id: str
    requirement_id: str

    @field_validator("analysis_id", "requirement_id")
    @classmethod
    def reject_blank_values(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("This field cannot be empty or whitespace-only.")
        return value


class RequirementItem(BaseModel):
    id: str
    category: str
    label: str
    status: str
    value: Optional[str] = None
    quote: Optional[str] = None
    question: Optional[str] = None
    priority: int = 1
    readings: List[str] = Field(default_factory=list)
    confirmation_source: str | None = None
    polarity: Literal["required", "excluded"] | None = None


class RequirementResponse(BaseModel):
    requirements: List[RequirementItem]
    analysis_id: str | None = None


class FinalBriefResponse(BaseModel):
    analysis_id: str
    brief: str
