"""
Generates vector embeddings for text using multilingual-e5-large.

Key concept — E5 instruction format:
  - Passages (stored documents): prefixed with "passage: "
  - Queries (user search input):  prefixed with "query: "

This asymmetry is intentional. The model was fine-tuned to match
query-style text against passage-style text, not passage-to-passage.
Skipping the prefix degrades retrieval quality significantly.
"""

from loguru import logger
from sentence_transformers import SentenceTransformer

from src.config import settings

_model: SentenceTransformer | None = None


def get_model() -> SentenceTransformer:
    """Load model once and reuse (lazy singleton)."""
    global _model
    if _model is None:
        logger.info(f"Loading embedding model: {settings.embedding_model}")
        logger.info("This may take a moment on first run (downloading ~2.24GB)...")
        _model = SentenceTransformer(settings.embedding_model)
        logger.success("Embedding model loaded.")
    return _model


def embed_passages(texts: list[str], batch_size: int = 32) -> list[list[float]]:
    """
    Embed a list of document passages for storage in Qdrant.
    Adds the required "passage: " prefix.
    """
    model = get_model()
    prefixed = [f"passage: {text}" for text in texts]

    logger.info(f"Embedding {len(prefixed)} passages in batches of {batch_size}...")
    vectors = model.encode(
        prefixed,
        batch_size=batch_size,
        show_progress_bar=True,
        normalize_embeddings=True,  # required for cosine similarity
    )
    return [v.tolist() for v in vectors]


def embed_query(query: str) -> list[float]:
    """
    Embed a single user query for similarity search.
    Adds the required "query: " prefix.
    """
    model = get_model()
    vector = model.encode(
        f"query: {query}",
        normalize_embeddings=True,
    )
    return vector.tolist()
