"""
Orchestrates the full RAG pipeline for a single legal query:
  1. Embed the query
  2. Retrieve relevant sections from Qdrant
  3. Build prompt with retrieved context
  4. Call Claude
  5. Parse and validate the response
  6. Return structured LegalQueryResponse
"""

import json
import re
import time
import uuid
from datetime import datetime, timezone

from loguru import logger

from src.models.response import LegalAction, LegalQueryResponse, RelevantLaw
from src.reasoning.llm_client import call_llm
from src.reasoning.prompts import SYSTEM_PROMPT, build_user_prompt
from src.retrieval.embedder import embed_query
from src.retrieval.vector_store import search

DISCLAIMER = (
    "This is AI-generated legal information, not legal advice. "
    "Laws may have been amended. Always consult a qualified lawyer for your specific situation."
)


def _sanitize_json_string(text: str) -> str:
    """
    LLMs often write multi-paragraph explanations with literal newlines inside
    JSON string values, which is invalid JSON. This does a character-by-character
    pass to escape control characters that appear inside string values.

    Inside a JSON string: \n must be written as \\n, not as a real newline.
    Outside a string (structural): \n is fine as whitespace.
    """
    result: list[str] = []
    in_string = False
    escaped = False

    for char in text:
        if escaped:
            result.append(char)
            escaped = False
        elif char == "\\" and in_string:
            result.append(char)
            escaped = True
        elif char == '"':
            result.append(char)
            in_string = not in_string
        elif in_string and char == "\n":
            result.append("\\n")
        elif in_string and char == "\r":
            result.append("\\r")
        elif in_string and char == "\t":
            result.append("\\t")
        elif in_string and ord(char) < 0x20:
            # Any other control character inside a string — drop it
            pass
        else:
            result.append(char)

    return "".join(result)


def _extract_json(text: str) -> dict:
    """
    Extract JSON from the LLM response, handling common formatting issues:
    - JSON wrapped in markdown code blocks (```json ... ```)
    - Unescaped control characters inside strings
    - Extra text before/after the JSON object
    """
    text = _sanitize_json_string(text)

    # Try to find JSON inside ```json ... ``` blocks
    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if match:
        return json.loads(match.group(1))

    # Try to parse the whole response as JSON
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Find the first { ... } block
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise ValueError(f"Could not extract JSON from LLM response: {text[:200]}")


def generate_legal_response(
    incident: str,
    top_k: int = 5,
    law_id_filter: str | None = None,
) -> LegalQueryResponse:
    """
    Full RAG pipeline: query → retrieve → reason → respond.

    Args:
        incident: User's description of their legal situation
        top_k: Number of law sections to retrieve
        law_id_filter: Optionally restrict retrieval to one law
    """
    start_time = time.time()
    query_id = str(uuid.uuid4())

    logger.info(f"[{query_id}] Processing: {incident[:80]}...")

    # Step 1: Embed the query
    query_vector = embed_query(incident)

    # Step 2: Retrieve relevant sections
    retrieved = search(query_vector, law_id=law_id_filter, top_k=top_k)
    logger.info(f"[{query_id}] Retrieved {len(retrieved)} sections")

    if not retrieved:
        # No relevant sections found — return honest empty response
        return LegalQueryResponse(
            query_id=query_id,
            incident_summary=incident[:100],
            detected_language="en",
            detected_category="other",
            relevant_laws=[],
            explanation="No relevant legal sections were found for this query in our database.",
            legal_actions=[],
            sources=[],
            confidence_score=0.0,
            disclaimer=DISCLAIMER,
            processing_time_ms=int((time.time() - start_time) * 1000),
            timestamp=datetime.now(timezone.utc),
        )

    # Step 3: Build prompt
    user_prompt = build_user_prompt(incident, retrieved)

    # Step 4: Call LLM (Groq)
    raw_response = call_llm(SYSTEM_PROMPT, user_prompt)

    # Step 5: Parse response
    try:
        data = _extract_json(raw_response)
    except (ValueError, json.JSONDecodeError) as e:
        logger.error(f"[{query_id}] Failed to parse Claude response: {e}")
        raise

    # Step 6: Build structured response
    relevant_laws = [
        RelevantLaw(
            law_name=r["law_name"],
            section=r["section_number"],
            title=r["title"],
            relevance_score=r["score"],
            text_snippet=r["text"][:300],
        )
        for r in retrieved
    ]

    legal_actions = [
        LegalAction(
            action=a["action"],
            description=a["description"],
            urgency=a.get("urgency", "medium"),
        )
        for a in data.get("legal_actions", [])
    ]

    processing_ms = int((time.time() - start_time) * 1000)
    logger.info(f"[{query_id}] Completed in {processing_ms}ms")

    return LegalQueryResponse(
        query_id=query_id,
        incident_summary=data.get("incident_summary", incident[:100]),
        detected_language=data.get("detected_language", "en"),
        detected_category=data.get("detected_category", "other"),
        relevant_laws=relevant_laws,
        explanation=data.get("explanation", ""),
        legal_actions=legal_actions,
        sources=data.get("sources", []),
        confidence_score=float(data.get("confidence_score", 0.0)),
        disclaimer=DISCLAIMER,
        processing_time_ms=processing_ms,
        timestamp=datetime.now(timezone.utc),
    )
