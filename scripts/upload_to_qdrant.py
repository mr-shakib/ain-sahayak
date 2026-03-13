"""
Script: upload_to_qdrant.py

Reads all chunks from data/processed/, generates embeddings,
and uploads everything to Qdrant.

Run with:
  poetry run python scripts/upload_to_qdrant.py

Re-running is safe — uses upsert (insert or update).
Pass --recreate to wipe and rebuild the collection from scratch.
"""

import json
import sys
import time
from pathlib import Path

from loguru import logger

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models.legal import LawChunk
from src.retrieval.embedder import embed_passages
from src.retrieval.vector_store import create_collection, get_collection_stats, upload_chunks

PROCESSED_DIR = Path(__file__).parent.parent / "data" / "processed"


def load_all_chunks() -> list[LawChunk]:
    all_chunks: list[LawChunk] = []
    for chunks_file in sorted(PROCESSED_DIR.glob("*/chunks.json")):
        raw = json.loads(chunks_file.read_text(encoding="utf-8"))
        chunks = [LawChunk(**c) for c in raw]
        all_chunks.extend(chunks)
        logger.info(f"Loaded {len(chunks)} chunks from {chunks_file.parent.name}")
    return all_chunks


def main(recreate: bool = False) -> None:
    logger.info("Starting Qdrant upload pipeline")

    # Step 1: Create collection
    create_collection(recreate=recreate)

    # Step 2: Load all chunks
    chunks = load_all_chunks()
    logger.info(f"\nTotal chunks to embed and upload: {len(chunks)}")

    # Step 3: Generate embeddings
    # We embed the text field of each chunk (already has law name prefix from Phase 2)
    texts = [chunk.text for chunk in chunks]

    start = time.time()
    vectors = embed_passages(texts)
    elapsed = time.time() - start
    logger.success(f"Embeddings generated in {elapsed:.1f}s")

    # Step 4: Upload to Qdrant
    logger.info("Uploading to Qdrant...")
    upload_chunks(chunks, vectors)

    # Step 5: Stats
    stats = get_collection_stats()
    logger.info("\n" + "=" * 50)
    logger.info("Upload complete.")
    logger.info(f"Total vectors in Qdrant: {stats['total_vectors']}")
    logger.info(f"Collection status:       {stats['status']}")
    logger.info("=" * 50)


if __name__ == "__main__":
    recreate = "--recreate" in sys.argv
    main(recreate=recreate)
