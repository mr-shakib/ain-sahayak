"""
GET /v1/search — search law sections directly by keyword/phrase.

Different from /ask:
- /ask   → full RAG pipeline (retrieve + LLM reasoning)
- /search → retrieval only, no LLM, returns raw sections

Useful for browsing, law lookup, and debugging retrieval quality.
"""

import asyncio
from functools import partial

from fastapi import APIRouter, Query

router = APIRouter()


@router.get("/search", summary="Search legal sections by semantic similarity")
async def search_sections(
    query: str = Query(..., min_length=3, description="Search query"),
    law_id: str | None = Query(None, description="Filter by law ID (e.g. 'penal_code_1860')"),
    limit: int = Query(default=5, ge=1, le=20),
) -> dict:
    from src.retrieval.embedder import embed_query
    from src.retrieval.vector_store import search

    loop = asyncio.get_event_loop()

    # Embed in thread pool (CPU-bound)
    query_vector = await loop.run_in_executor(None, partial(embed_query, query))

    # Search Qdrant
    results = await loop.run_in_executor(
        None, partial(search, query_vector, law_id=law_id, top_k=limit)
    )

    return {
        "query": query,
        "law_filter": law_id,
        "total_returned": len(results),
        "results": [
            {
                "law_name": r["law_name"],
                "section": r["section_number"],
                "title": r["title"],
                "chapter": r["chapter"],
                "relevance_score": round(r["score"], 4),
                "text_snippet": r["text"][:400],
            }
            for r in results
        ],
    }
