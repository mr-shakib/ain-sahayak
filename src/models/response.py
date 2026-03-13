from datetime import datetime

from pydantic import BaseModel


class RelevantLaw(BaseModel):
    law_name: str
    section: str
    title: str
    relevance_score: float
    text_snippet: str  # first 300 chars of the chunk


class LegalAction(BaseModel):
    action: str
    description: str
    urgency: str  # "immediate" | "medium" | "low"


class LegalQueryResponse(BaseModel):
    query_id: str
    incident_summary: str
    detected_language: str
    detected_category: str
    relevant_laws: list[RelevantLaw]
    explanation: str
    legal_actions: list[LegalAction]
    sources: list[str]
    confidence_score: float
    disclaimer: str
    processing_time_ms: int
    timestamp: datetime


class ErrorResponse(BaseModel):
    error_code: str
    message: str
    details: dict | None = None
