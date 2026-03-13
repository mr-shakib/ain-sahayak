"""
POST /v1/feedback — store user rating and comments about a query response.

For now this is a lightweight in-memory stub. In Phase 8 we'll persist to
PostgreSQL so we can track quality over time and fine-tune the system.
"""

from datetime import datetime, timezone

from fastapi import APIRouter
from loguru import logger

from src.models.request import FeedbackRequest

router = APIRouter()

# In-memory store for now (lost on restart — PostgreSQL in Phase 8)
_feedback_log: list[dict] = []


@router.post("/feedback", summary="Submit feedback for a query response")
async def submit_feedback(body: FeedbackRequest) -> dict:
    entry = {
        "query_id": body.query_id,
        "rating": body.rating,
        "feedback": body.feedback,
        "received_at": datetime.now(timezone.utc).isoformat(),
    }
    _feedback_log.append(entry)
    logger.info(f"Feedback received for query {body.query_id}: rating={body.rating}")
    return {"status": "received", "query_id": body.query_id}
