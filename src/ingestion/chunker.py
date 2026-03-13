"""
Splits LawSections into LawChunks suitable for embedding.

Why chunk at all?
Embedding models have a token limit (~512 tokens for most). More importantly,
smaller chunks = more precise retrieval. If a section has 2000 words, embedding
the whole thing produces one averaged vector that loses specificity. Splitting
lets us retrieve exactly the relevant subsection.

Strategy (from spec):
- If section <= 800 tokens: one chunk, keep intact
- If section > 800 tokens: split at sentence boundaries into 400-600 token pieces
- Every chunk includes the section title for context (so the embedding knows what it's about)
- 50-token overlap between chunks to avoid losing context at boundaries

We use a word count as a proxy for tokens (1 token ≈ 0.75 words).
"""

from src.models.legal import LawChunk, LawSection, ProcessedLaw

# Rough word-to-token ratio
WORDS_PER_TOKEN = 0.75
MAX_CHUNK_TOKENS = 800
OVERLAP_TOKENS = 50


def _token_estimate(text: str) -> int:
    return int(len(text.split()) / WORDS_PER_TOKEN)


def _split_into_sentences(text: str) -> list[str]:
    """Split text on sentence boundaries, keeping the delimiter."""
    import re
    parts = re.split(r"(?<=[.!?;])\s+", text)
    return [p.strip() for p in parts if p.strip()]


def chunk_section(section: LawSection) -> list[LawChunk]:
    """
    Convert one LawSection into one or more LawChunks.
    Each chunk always starts with the section title for embedding context.
    """
    # Prefix added to every chunk so the embedding model knows what law/section it's from
    prefix = f"{section.law_name} — Section {section.section_number}: {section.title}\n\n"
    full_text = prefix + section.content

    if _token_estimate(full_text) <= MAX_CHUNK_TOKENS:
        # Small enough to keep as one chunk
        return [
            LawChunk(
                chunk_id=f"{section.law_id}_s{section.section_number}_c0",
                law_id=section.law_id,
                law_name=section.law_name,
                section_number=section.section_number,
                title=section.title,
                chapter=section.chapter,
                text=full_text,
                chunk_index=0,
                total_chunks=1,
                page_number=section.page_number,
            )
        ]

    # Split large section into sentence-based chunks with overlap
    sentences = _split_into_sentences(section.content)
    chunks: list[str] = []
    current: list[str] = []
    current_tokens = _token_estimate(prefix)
    overlap_buffer: list[str] = []

    for sentence in sentences:
        sentence_tokens = _token_estimate(sentence)

        if current_tokens + sentence_tokens > MAX_CHUNK_TOKENS and current:
            chunks.append(prefix + " ".join(current))
            # Keep last N tokens worth of sentences as overlap
            overlap_buffer = []
            overlap_tokens = 0
            for s in reversed(current):
                if overlap_tokens + _token_estimate(s) <= OVERLAP_TOKENS:
                    overlap_buffer.insert(0, s)
                    overlap_tokens += _token_estimate(s)
                else:
                    break
            current = overlap_buffer.copy()
            current_tokens = _token_estimate(prefix) + sum(
                _token_estimate(s) for s in current
            )

        current.append(sentence)
        current_tokens += sentence_tokens

    if current:
        chunks.append(prefix + " ".join(current))

    total = len(chunks)
    return [
        LawChunk(
            chunk_id=f"{section.law_id}_s{section.section_number}_c{i}",
            law_id=section.law_id,
            law_name=section.law_name,
            section_number=section.section_number,
            title=section.title,
            chapter=section.chapter,
            text=chunk_text,
            chunk_index=i,
            total_chunks=total,
            page_number=section.page_number,
        )
        for i, chunk_text in enumerate(chunks)
    ]


def chunk_law(law: ProcessedLaw) -> list[LawChunk]:
    """Chunk all sections in a processed law document."""
    all_chunks: list[LawChunk] = []
    for section in law.sections:
        all_chunks.extend(chunk_section(section))
    return all_chunks
