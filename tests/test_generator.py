"""
Unit tests for src/reasoning/generator.py

Focuses on the JSON extraction helpers — the most fragile part of the
pipeline since LLMs produce inconsistent output formats.

No network calls, no LLM, no Qdrant — purely testing string handling.
"""

import json

import pytest

from src.reasoning.generator import _extract_json, _sanitize_json_string


# ── _sanitize_json_string ─────────────────────────────────────────────────────

def test_sanitize_clean_json_unchanged():
    """Valid JSON with no control characters should pass through unchanged."""
    raw = '{"key": "value", "num": 42}'
    assert _sanitize_json_string(raw) == raw


def test_sanitize_newline_inside_string():
    """Literal newline inside a JSON string value must become \\n."""
    raw = '{"explanation": "Line one.\nLine two."}'
    result = _sanitize_json_string(raw)
    parsed = json.loads(result)
    assert "\n" in parsed["explanation"]  # the logical newline is preserved
    # Confirm the raw output has escaped version
    assert "\\n" in result


def test_sanitize_tab_inside_string():
    raw = '{"text": "col1\tcol2"}'
    result = _sanitize_json_string(raw)
    assert "\\t" in result
    parsed = json.loads(result)
    assert "\t" in parsed["text"]


def test_sanitize_carriage_return_inside_string():
    raw = '{"text": "line1\rline2"}'
    result = _sanitize_json_string(raw)
    assert "\\r" in result


def test_sanitize_newline_outside_string_preserved():
    """Newlines outside strings (structural whitespace) must NOT be escaped."""
    raw = '{\n  "key": "value"\n}'
    result = _sanitize_json_string(raw)
    # Should still be valid JSON
    parsed = json.loads(result)
    assert parsed["key"] == "value"


def test_sanitize_escaped_quote_inside_string():
    """Pre-escaped \\\" inside a string must survive unchanged."""
    raw = r'{"text": "He said \"hello\""}'
    result = _sanitize_json_string(raw)
    parsed = json.loads(result)
    assert 'He said "hello"' in parsed["text"]


def test_sanitize_multiple_fields_with_newlines():
    """Multiple fields, each with embedded newlines."""
    raw = '{"a": "line1\nline2", "b": "x\ny\nz"}'
    result = _sanitize_json_string(raw)
    parsed = json.loads(result)
    assert parsed["a"].count("\n") == 1
    assert parsed["b"].count("\n") == 2


# ── _extract_json ─────────────────────────────────────────────────────────────

def test_extract_plain_json():
    text = '{"key": "value"}'
    assert _extract_json(text) == {"key": "value"}


def test_extract_json_in_markdown_block():
    """LLMs often wrap output in ```json ... ```."""
    text = '```json\n{"key": "value"}\n```'
    assert _extract_json(text) == {"key": "value"}


def test_extract_json_in_markdown_block_no_lang():
    """Also handle ``` without the 'json' tag."""
    text = '```\n{"key": "value"}\n```'
    assert _extract_json(text) == {"key": "value"}


def test_extract_json_with_leading_text():
    """LLM sometimes adds a preamble before the JSON object."""
    text = 'Here is the response:\n\n{"key": "value"}\n\nDone.'
    result = _extract_json(text)
    assert result == {"key": "value"}


def test_extract_json_with_newlines_in_values():
    """End-to-end: LLM response with real newlines inside string fields."""
    text = '{"explanation": "Paragraph one.\nParagraph two.", "score": 0.8}'
    result = _extract_json(text)
    assert "Paragraph one." in result["explanation"]
    assert result["score"] == 0.8


def test_extract_json_raises_on_garbage():
    with pytest.raises((ValueError, Exception)):
        _extract_json("this is not json at all, no braces")


def test_extract_nested_json():
    text = '{"legal_actions": [{"action": "File complaint", "urgency": "immediate"}]}'
    result = _extract_json(text)
    assert result["legal_actions"][0]["urgency"] == "immediate"


def test_extract_full_llm_response_shape():
    """Simulate a realistic LLM output matching our expected schema."""
    llm_output = """{
  "incident_summary": "Worker not paid for 3 months.",
  "detected_language": "en",
  "detected_category": "labour",
  "explanation": "Under Section 121 of the Bangladesh Labour Act, 2006, wages must be paid.\nThe employer is in violation.",
  "legal_actions": [
    {
      "action": "File complaint",
      "description": "Go to the Labour Court and file a complaint.",
      "urgency": "immediate"
    }
  ],
  "sources": ["Bangladesh Labour Act 2006 - Section 121"],
  "confidence_score": 0.85
}"""
    result = _extract_json(llm_output)
    assert result["detected_category"] == "labour"
    assert result["confidence_score"] == 0.85
    assert len(result["legal_actions"]) == 1
    assert "\n" in result["explanation"]  # newline preserved after parsing
