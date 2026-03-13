# Ain Sahayak (আইন সহায়ক) - Claude Instructions

## Project Overview

**Ain Sahayak** ("Law Assistant") is a RAG-based legal assistant for Bangladesh. It processes legal incidents described in Bengali or English and returns structured legal analysis with citations, explanations, and actionable steps.

Full specification: [PROJECT_SPECIFICATION.md](PROJECT_SPECIFICATION.md)

---

## Project Structure

```
d:/Personal/Project/AI/
├── PROJECT_SPECIFICATION.md   # Full project spec — read before making architectural decisions
├── CLAUDE.md                  # This file
├── src/
│   ├── api/                   # FastAPI endpoints
│   ├── ingestion/             # PDF extraction, parsing, chunking
│   ├── retrieval/             # Embeddings, vector store, search
│   ├── reasoning/             # LLM integration, prompt engineering
│   └── models/                # Pydantic data models
├── data/
│   ├── raw/                   # Original PDFs (already present in root)
│   ├── processed/             # Extracted JSON text
│   └── embeddings/            # Vector data
├── tests/
├── docker/
└── scripts/
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.11+ |
| Framework | FastAPI |
| RAG | LlamaIndex |
| Vector DB | Qdrant |
| Embeddings | `intfloat/multilingual-e5-large` (1024 dims) |
| LLM | Groq (llama-3.3-70b-versatile) — primary |
| Relational DB | PostgreSQL 15+ |
| Cache | Redis 7+ |
| Frontend | Next.js 14+ (Phase 2 only) |

---

## Development Phases

| Phase | Focus | Status |
|-------|-------|--------|
| 1 | Project setup, Docker, config | Not started |
| 2 | Document ingestion pipeline | Not started |
| 3 | Embeddings & vector store | Not started |
| 4 | LLM reasoning engine | Not started |
| 5 | FastAPI endpoints | Not started |
| 6 | Testing & evaluation | Not started |
| 7 | Frontend (Next.js) | Not started |
| 8 | Deployment & DevOps | Not started |
| 9 | Launch & iteration | Not started |

---

## Phase 1 Laws (MVP)

Source PDFs are already in the project root:
- `constitution_bangladesh.pdf`
- `penal_code.pdf`
- `code_of_criminal_act.pdf`
- `cyber_security.pdf`
- `bangladesh_labour_act.pdf`
- `the_civil_courts_act.pdf`

---

## Key Conventions

### Code Style
- Python 3.11+ with full type hints
- `ruff` for linting, `black` for formatting
- `mypy` strict mode
- `loguru` for all logging (never `print`)
- Docstrings on all public functions

### Architecture Rules
- All components must be async-compatible
- No hardcoded secrets — use environment variables
- Every module must have a corresponding test file
- Zero hallucination: LLM responses must only cite retrieved sections

### Data Models
- All Pydantic v2 models live in `src/models/`
- Qdrant payload schema defined in spec — do not deviate without good reason
- PostgreSQL schema defined in spec — run migrations, never alter schema manually

### API Design
- Base path: `/v1/`
- All responses follow `LegalQueryResponse` or `ErrorResponse` schema
- Rate limiting via Redis
- API key auth via `X-API-Key` header

---

## Environment Variables

```env
# LLM
ANTHROPIC_API_KEY=

# Vector DB
QDRANT_HOST=localhost
QDRANT_PORT=6333

# PostgreSQL
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/lexbangla

# Redis
REDIS_URL=redis://localhost:6379

# App
ENVIRONMENT=development
LOG_LEVEL=INFO
```

---

## Embedding Model Notes

- Model: `intfloat/multilingual-e5-large`
- Dimensions: 1024
- Prefix queries with: `"query: "` and documents with `"passage: "` (E5 instruction format)
- Batch size: 32
- Normalize vectors before storing

---

## LLM Configuration

- Provider: Groq API
- Model: `llama-3.3-70b-versatile` (configured via `GROQ_MODEL` env var)
- Temperature: 0.1 (minimize creativity for legal accuracy)
- Max tokens: 2000
- Always validate citations against retrieved context before returning response

---

## Critical Rules

1. **Never hallucinate** — LLM must only reference sections present in retrieved context
2. **Always include disclaimer** — "This is AI-generated legal information, not legal advice"
3. **Bilingual support** — handle Bengali and English in all input/output paths
4. **Source PDFs are public domain** — sourced from Bangladesh government official portals
5. **No PII collection** — query logs must not store personally identifiable information
