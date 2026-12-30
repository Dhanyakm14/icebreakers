
from pydantic import BaseModel
from typing import List, Optional


class RequirementRequest(BaseModel):
    text: str


class RequirementItem(BaseModel):
    id: str
    category: str
    label: str
    status: str
    value: Optional[str] = None
    quote: Optional[str] = None
    question: Optional[str] = None
    priority: int = 1
    readings: List[str] = []


class RequirementResponse(BaseModel):
    requirements: List[RequirementItem]
