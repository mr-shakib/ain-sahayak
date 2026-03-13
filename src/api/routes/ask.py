"""
POST /v1/ask — the core endpoint.

Takes a user's incident description, runs the full RAG pipeline,
and returns a structured legal analysis.

Why asyncio.run_in_executor?
Our generator.generate_legal_response() is synchronous (blocking) because:
- SentenceTransformer.encode() is a CPU-bound operation
- Groq's Python client uses synchronous HTTP

If we called it directly in an async route, it would block FastAPI's event loop
and prevent all other requests from being handled while it runs.
run_in_executor() moves it to a thread pool, freeing the event loop.
"""

import asyncio
from functools import partial

from fastapi import APIRouter, HTTPException

from src.models.request import LegalQueryRequest
from src.models.response import ErrorResponse, LegalQueryResponse
from src.reasoning.generator import generate_legal_response

router = APIRouter()


@router.post(
    "/ask",
    response_model=LegalQueryResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Analyze a legal incident",
    description="Submit a description of a legal situation and receive relevant law sections, explanation, and recommended actions.",
)
async def ask(body: LegalQueryRequest) -> LegalQueryResponse:
    loop = asyncio.get_event_loop()

    try:
        # Run the synchronous generator in a thread pool
        result = await loop.run_in_executor(
            None,
            partial(
                generate_legal_response,
                incident=body.incident,
                top_k=body.max_results,
            ),
        )
        return result

    except ValueError as e:
        raise HTTPException(status_code=400, detail={"error_code": "INVALID_INPUT", "message": str(e)})
    except Exception as e:
        raise HTTPException(status_code=500, detail={"error_code": "PROCESSING_ERROR", "message": str(e)})
