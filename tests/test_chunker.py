"""
Unit tests for src/ingestion/chunker.py

These tests are pure Python — no network, no database, no LLM.
We construct LawSection objects directly and verify chunking behaviour.
"""

import pytest

from src.ingestion.chunker import (
    MAX_CHUNK_TOKENS,
    OVERLAP_TOKENS,
    _split_into_sentences,
    _token_estimate,
    chunk_section,
)
from src.models.legal import LawSection


# ── helpers ──────────────────────────────────────────────────────────────────

def make_section(content: str, section_number: str = "1", title: str = "Test Section") -> LawSection:
    return LawSection(
        law_id="test_law",
        law_name="Test Law",
        section_number=section_number,
        title=title,
        chapter="CHAPTER I",
        content=content,
        page_number=1,
    )


# ── _token_estimate ───────────────────────────────────────────────────────────

def test_token_estimate_empty():
    assert _token_estimate("") == 0


def test_token_estimate_scales_with_words():
    # 75 words ≈ 100 tokens (75 / 0.75)
    text = " ".join(["word"] * 75)
    assert _token_estimate(text) == 100


# ── _split_into_sentences ─────────────────────────────────────────────────────

def test_split_basic_sentences():
    text = "First sentence. Second sentence. Third sentence."
    parts = _split_into_sentences(text)
    assert len(parts) == 3
    assert parts[0] == "First sentence."
    assert parts[2] == "Third sentence."


def test_split_on_semicolon():
    text = "Clause one; clause two. End."
    parts = _split_into_sentences(text)
    assert len(parts) == 3


def test_split_question_exclamation():
    text = "Is this valid? Yes! Always."
    parts = _split_into_sentences(text)
    assert len(parts) == 3


def test_split_empty_string():
    assert _split_into_sentences("") == []


# ── chunk_section: small section → single chunk ───────────────────────────────

def test_small_section_produces_one_chunk():
    section = make_section("Short content that fits in one chunk.")
    chunks = chunk_section(section)
    assert len(chunks) == 1


def test_single_chunk_has_correct_metadata():
    section = make_section("Short content.", section_number="42", title="My Title")
    chunk = chunk_section(section)[0]
    assert chunk.chunk_index == 0
    assert chunk.total_chunks == 1
    assert chunk.law_id == "test_law"
    assert chunk.section_number == "42"
    assert chunk.title == "My Title"


def test_single_chunk_id_format():
    section = make_section("Short content.", section_number="5")
    chunk = chunk_section(section)[0]
    assert chunk.chunk_id == "test_law_s5_c0"


def test_chunk_text_has_prefix():
    """Every chunk must start with the section's law/title prefix."""
    section = make_section("Short content.", section_number="7", title="Rights")
    chunk = chunk_section(section)[0]
    assert chunk.text.startswith("Test Law — Section 7: Rights")


# ── chunk_section: large section → multiple chunks ───────────────────────────

def _make_large_content(target_tokens: int = MAX_CHUNK_TOKENS + 200) -> str:
    """Build a multi-sentence string that exceeds the token limit."""
    # Each sentence ≈ 10 words ≈ 13 tokens
    sentences = []
    total_words = int(target_tokens * 0.75)
    words_per_sentence = 10
    for i in range(total_words // words_per_sentence + 1):
        sentences.append(" ".join([f"word{i}_{j}" for j in range(words_per_sentence)]) + ".")
    return " ".join(sentences)


def test_large_section_produces_multiple_chunks():
    section = make_section(_make_large_content())
    chunks = chunk_section(section)
    assert len(chunks) > 1


def test_all_chunks_have_prefix():
    section = make_section(_make_large_content())
    for chunk in chunk_section(section):
        assert "Test Law — Section 1:" in chunk.text


def test_chunk_indices_are_sequential():
    section = make_section(_make_large_content())
    chunks = chunk_section(section)
    for i, chunk in enumerate(chunks):
        assert chunk.chunk_index == i


def test_total_chunks_consistent():
    section = make_section(_make_large_content())
    chunks = chunk_section(section)
    total = len(chunks)
    for chunk in chunks:
        assert chunk.total_chunks == total


def test_chunk_ids_unique():
    section = make_section(_make_large_content())
    ids = [c.chunk_id for c in chunk_section(section)]
    assert len(ids) == len(set(ids))


def test_no_chunk_exceeds_token_limit():
    """No chunk should be dramatically over the limit (prefix adds some headroom)."""
    section = make_section(_make_large_content())
    for chunk in chunk_section(section):
        # Allow 20% headroom over the limit (prefix + last sentence overflow)
        assert _token_estimate(chunk.text) <= MAX_CHUNK_TOKENS * 1.2


def test_overlap_carries_content_forward():
    """The first sentence(s) of chunk N+1 should appear at the end of chunk N."""
    section = make_section(_make_large_content())
    chunks = chunk_section(section)
    if len(chunks) < 2:
        pytest.skip("Need at least 2 chunks for overlap test")

    # Get the last few words of chunk 0's content (after prefix)
    prefix = "Test Law — Section 1: Test Section\n\n"
    body0 = chunks[0].text[len(prefix):]
    last_words_of_0 = body0.split()[-5:]  # last 5 words

    # Those words should appear somewhere at the start of chunk 1's body
    body1 = chunks[1].text[len(prefix):]
    assert any(w in body1 for w in last_words_of_0), (
        "Expected overlap: last words of chunk 0 should reappear in chunk 1"
    )
