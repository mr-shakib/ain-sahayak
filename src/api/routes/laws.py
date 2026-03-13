"""
GET /v1/laws      — list all available laws
GET /v1/laws/{id} — get details of a specific law
"""

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException

router = APIRouter()

PROCESSED_DIR = Path(__file__).parent.parent.parent.parent / "data" / "processed"


def _load_summaries() -> list[dict]:
    summaries = []
    for summary_file in sorted(PROCESSED_DIR.glob("*/summary.json")):
        summaries.append(json.loads(summary_file.read_text(encoding="utf-8")))
    return summaries


@router.get("/laws", summary="List all available laws in the database")
async def list_laws() -> dict:
    summaries = _load_summaries()
    return {
        "total": len(summaries),
        "laws": [
            {
                "id": s["law_id"],
                "name": s["law_name"],
                "total_sections": s["total_sections"],
                "total_chunks": s["total_chunks"],
            }
            for s in summaries
        ],
    }


@router.get("/laws/{law_id}", summary="Get details of a specific law")
async def get_law(law_id: str) -> dict:
    summary_file = PROCESSED_DIR / law_id / "summary.json"
    if not summary_file.exists():
        raise HTTPException(
            status_code=404,
            detail={"error_code": "LAW_NOT_FOUND", "message": f"Law '{law_id}' not found"},
        )
    return json.loads(summary_file.read_text(encoding="utf-8"))
