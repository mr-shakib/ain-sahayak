from pydantic import BaseModel, Field


class LegalQueryRequest(BaseModel):
    incident: str = Field(
        ...,
        min_length=10,
        max_length=2000,
        description="Description of the legal incident or question",
    )
    language: str = Field(
        default="auto",
        description="Query language: 'en', 'bn', or 'auto'",
    )
    category_hint: str | None = Field(
        default=None,
        description="Optional domain hint: 'criminal', 'labour', 'cyber', etc.",
    )
    max_results: int = Field(
        default=5,
        ge=1,
        le=10,
        description="Maximum relevant sections to retrieve",
    )


class FeedbackRequest(BaseModel):
    query_id: str
    rating: int = Field(..., ge=1, le=5)
    feedback: str | None = None
