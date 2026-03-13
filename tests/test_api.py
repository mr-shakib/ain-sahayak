"""
Integration tests for the FastAPI routes.

Strategy: use FastAPI's TestClient (synchronous HTTPX wrapper) to hit all
endpoints. We mock out the expensive/external dependencies:
  - generate_legal_response  → no LLM, no Qdrant
  - embed_query + search     → no embedding model, no Qdrant
  - Qdrant + Redis clients   → no Docker services needed

This means tests run in < 1 second, work offline, and are deterministic.

What we're actually testing:
  - Request validation (min/max length, required fields)
  - Response shape matches our Pydantic models
  - Correct HTTP status codes
  - Error handling paths
"""

from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.models.response import LegalAction, LegalQueryResponse, RelevantLaw

client = TestClient(app)


# ── fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def mock_legal_response() -> LegalQueryResponse:
    """A realistic LegalQueryResponse we can return from the mocked generator."""
    return LegalQueryResponse(
        query_id="test-uuid-1234",
        incident_summary="Worker not paid for 3 months.",
        detected_language="en",
        detected_category="labour",
        relevant_laws=[
            RelevantLaw(
                law_name="Bangladesh Labour Act, 2006",
                section="121",
                title="Wages must be paid",
                relevance_score=0.91,
                text_snippet="Every employer shall pay wages...",
            )
        ],
        explanation="Under Section 121 of the Bangladesh Labour Act, wages are required.",
        legal_actions=[
            LegalAction(
                action="File complaint",
                description="Go to the Labour Court.",
                urgency="immediate",
            )
        ],
        sources=["Bangladesh Labour Act 2006 - Section 121"],
        confidence_score=0.9,
        disclaimer="AI-generated, not legal advice.",
        processing_time_ms=500,
        timestamp=datetime.now(timezone.utc),
    )


@pytest.fixture
def mock_search_results() -> list[dict]:
    return [
        {
            "law_name": "Bangladesh Labour Act, 2006",
            "section_number": "121",
            "title": "Payment of wages",
            "chapter": "CHAPTER X",
            "score": 0.89,
            "text": "Every employer shall pay wages to workers...",
        }
    ]


# ── health ────────────────────────────────────────────────────────────────────

def test_health_degraded_when_services_down():
    """Health endpoint should return 200 even when Qdrant/Redis are unreachable
    (it degrades gracefully rather than raising a 500)."""
    with patch("src.api.main.AsyncQdrantClient") as mock_qdrant, \
         patch("src.api.main.aioredis.from_url") as mock_redis:
        mock_qdrant.return_value.get_collections.side_effect = ConnectionError("down")
        mock_redis.return_value.ping.side_effect = ConnectionError("down")

        response = client.get("/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "degraded"
        assert data["services"]["api"] == "up"


# ── GET /v1/laws ──────────────────────────────────────────────────────────────

def test_list_laws_returns_structure(tmp_path):
    """Mock the processed data directory to return predictable results."""
    # Create fake summary files
    law_dir = tmp_path / "test_law_1"
    law_dir.mkdir()
    (law_dir / "summary.json").write_text(
        '{"law_id": "test_law_1", "law_name": "Test Law", "total_sections": 10, "total_chunks": 12}',
        encoding="utf-8",
    )

    with patch("src.api.routes.laws.PROCESSED_DIR", tmp_path):
        response = client.get("/v1/laws")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["laws"][0]["id"] == "test_law_1"
    assert data["laws"][0]["total_sections"] == 10


def test_get_law_not_found(tmp_path):
    with patch("src.api.routes.laws.PROCESSED_DIR", tmp_path):
        response = client.get("/v1/laws/nonexistent_law")

    assert response.status_code == 404
    data = response.json()
    assert data["detail"]["error_code"] == "LAW_NOT_FOUND"


def test_get_law_returns_summary(tmp_path):
    law_dir = tmp_path / "penal_code_1860"
    law_dir.mkdir()
    summary = {
        "law_id": "penal_code_1860",
        "law_name": "The Penal Code, 1860",
        "total_sections": 527,
        "total_chunks": 546,
    }
    (law_dir / "summary.json").write_text(__import__("json").dumps(summary), encoding="utf-8")

    with patch("src.api.routes.laws.PROCESSED_DIR", tmp_path):
        response = client.get("/v1/laws/penal_code_1860")

    assert response.status_code == 200
    assert response.json()["law_name"] == "The Penal Code, 1860"


# ── GET /v1/search ────────────────────────────────────────────────────────────

def test_search_returns_results(mock_search_results):
    # Patch at source because search.py uses lazy (inside-function) imports
    with patch("src.retrieval.embedder.embed_query", return_value=[0.1] * 1024), \
         patch("src.retrieval.vector_store.search", return_value=mock_search_results):
        response = client.get("/v1/search?query=unpaid+salary")

    assert response.status_code == 200
    data = response.json()
    assert data["query"] == "unpaid salary"
    assert data["total_returned"] == 1
    assert data["results"][0]["law_name"] == "Bangladesh Labour Act, 2006"


def test_search_query_too_short():
    response = client.get("/v1/search?query=ab")
    assert response.status_code == 422  # FastAPI validation error


def test_search_missing_query():
    response = client.get("/v1/search")
    assert response.status_code == 422


def test_search_with_law_filter(mock_search_results):
    with patch("src.retrieval.embedder.embed_query", return_value=[0.1] * 1024), \
         patch("src.retrieval.vector_store.search", return_value=mock_search_results) as mock_s:
        response = client.get("/v1/search?query=wages&law_id=labour_act_2006")

    assert response.status_code == 200
    # Confirm law_id was passed through
    assert response.json()["law_filter"] == "labour_act_2006"


# ── POST /v1/ask ──────────────────────────────────────────────────────────────

def test_ask_returns_legal_response(mock_legal_response):
    with patch("src.api.routes.ask.generate_legal_response", return_value=mock_legal_response):
        response = client.post("/v1/ask", json={"incident": "My employer has not paid my salary for 3 months."})

    assert response.status_code == 200
    data = response.json()
    assert data["query_id"] == "test-uuid-1234"
    assert data["detected_category"] == "labour"
    assert data["confidence_score"] == 0.9
    assert len(data["relevant_laws"]) == 1
    assert len(data["legal_actions"]) == 1


def test_ask_incident_too_short():
    response = client.post("/v1/ask", json={"incident": "short"})
    assert response.status_code == 422


def test_ask_incident_too_long():
    response = client.post("/v1/ask", json={"incident": "x" * 2001})
    assert response.status_code == 422


def test_ask_missing_incident():
    response = client.post("/v1/ask", json={})
    assert response.status_code == 422


def test_ask_max_results_respected(mock_legal_response):
    """max_results should be passed to generate_legal_response as top_k."""
    with patch("src.api.routes.ask.generate_legal_response", return_value=mock_legal_response) as mock_gen:
        client.post("/v1/ask", json={
            "incident": "My employer has not paid my salary for 3 months.",
            "max_results": 3,
        })
        _, kwargs = mock_gen.call_args
        assert kwargs["top_k"] == 3


def test_ask_max_results_out_of_range():
    response = client.post("/v1/ask", json={
        "incident": "My employer has not paid my salary for 3 months.",
        "max_results": 99,
    })
    assert response.status_code == 422


def test_ask_handles_generator_exception():
    """If generator raises, the route should return 500 not crash."""
    with patch("src.api.routes.ask.generate_legal_response", side_effect=RuntimeError("Qdrant down")):
        response = client.post("/v1/ask", json={"incident": "My employer has not paid my salary."})

    assert response.status_code == 500
    assert response.json()["detail"]["error_code"] == "PROCESSING_ERROR"


# ── POST /v1/feedback ─────────────────────────────────────────────────────────

def test_feedback_accepted():
    response = client.post("/v1/feedback", json={
        "query_id": "test-uuid-1234",
        "rating": 5,
        "feedback": "Very helpful",
    })
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "received"
    assert data["query_id"] == "test-uuid-1234"


def test_feedback_optional_text():
    response = client.post("/v1/feedback", json={
        "query_id": "test-uuid-5678",
        "rating": 3,
    })
    assert response.status_code == 200


def test_feedback_rating_too_low():
    response = client.post("/v1/feedback", json={"query_id": "abc", "rating": 0})
    assert response.status_code == 422


def test_feedback_rating_too_high():
    response = client.post("/v1/feedback", json={"query_id": "abc", "rating": 6})
    assert response.status_code == 422


def test_feedback_missing_query_id():
    response = client.post("/v1/feedback", json={"rating": 4})
    assert response.status_code == 422
