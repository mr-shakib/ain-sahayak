"""
Manages the Qdrant vector store — collection setup, upload, and search.

Collection design:
  - One collection: "ain_sahayak_laws"
  - Each point = one chunk
  - Payload fields are indexed for fast filtering by law_id, section_number, etc.

Why one collection instead of one per law?
  Cross-law queries work naturally. When someone asks about "cyber harassment
  and criminal charges", we want results from both Cyber Security Act and
  Penal Code. With separate collections we'd need multiple round trips.
  With one collection we search once and filter by law_id when needed.
"""

from loguru import logger
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    HnswConfigDiff,
    MatchValue,
    PayloadSchemaType,
    PointStruct,
    QueryRequest,
    VectorParams,
)

from src.config import settings
from src.models.legal import LawChunk

COLLECTION_NAME = "ain_sahayak_laws"


def get_client() -> QdrantClient:
    return QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)


def create_collection(recreate: bool = False) -> None:
    """
    Create the Qdrant collection with the right vector config.

    HNSW (Hierarchical Navigable Small World) is the index algorithm.
    It builds a graph of vectors for fast approximate nearest-neighbor search.
    m=16 = each node connects to 16 neighbors (higher = more accurate but slower)
    ef_construct=100 = search depth during index build (higher = better index quality)
    """
    client = get_client()

    if recreate and client.collection_exists(COLLECTION_NAME):
        logger.warning(f"Deleting existing collection: {COLLECTION_NAME}")
        client.delete_collection(COLLECTION_NAME)

    if client.collection_exists(COLLECTION_NAME):
        logger.info(f"Collection '{COLLECTION_NAME}' already exists, skipping creation.")
        return

    logger.info(f"Creating collection: {COLLECTION_NAME}")
    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(
            size=settings.embedding_dimensions,  # 1024
            distance=Distance.COSINE,
        ),
        hnsw_config=HnswConfigDiff(
            m=16,
            ef_construct=100,
        ),
    )

    # Index payload fields we'll filter on — makes filtered search fast
    for field, schema in [
        ("law_id", PayloadSchemaType.KEYWORD),
        ("section_number", PayloadSchemaType.KEYWORD),
        ("chapter", PayloadSchemaType.KEYWORD),
    ]:
        client.create_payload_index(
            collection_name=COLLECTION_NAME,
            field_name=field,
            field_schema=schema,
        )

    logger.success(f"Collection '{COLLECTION_NAME}' created with payload indexes.")


def upload_chunks(chunks: list[LawChunk], vectors: list[list[float]], batch_size: int = 100) -> None:
    """
    Upload chunk+vector pairs to Qdrant in batches.

    Each Qdrant point has three parts:
      - id: unique identifier (UUID derived from chunk_id for collision-free IDs)
      - vector: the embedding (1024 floats)
      - payload: metadata (law_id, section_number, title, text, etc.)
    """
    import uuid
    client = get_client()

    points = [
        PointStruct(
            id=str(uuid.uuid5(uuid.NAMESPACE_DNS, chunk.chunk_id)),
            vector=vector,
            payload={
                "chunk_id": chunk.chunk_id,
                "law_id": chunk.law_id,
                "law_name": chunk.law_name,
                "section_number": chunk.section_number,
                "title": chunk.title,
                "chapter": chunk.chapter,
                "text": chunk.text,
                "chunk_index": chunk.chunk_index,
                "total_chunks": chunk.total_chunks,
                "page_number": chunk.page_number,
            },
        )
        for chunk, vector in zip(chunks, vectors)
    ]

    total = len(points)
    for i in range(0, total, batch_size):
        batch = points[i : i + batch_size]
        client.upsert(collection_name=COLLECTION_NAME, points=batch)
        logger.info(f"  Uploaded {min(i + batch_size, total)}/{total} points")

    logger.success(f"Uploaded {total} points to '{COLLECTION_NAME}'")


def search(
    query_vector: list[float],
    law_id: str | None = None,
    top_k: int = 5,
) -> list[dict]:
    """
    Search for the most relevant chunks given a query vector.

    Optionally filter by law_id to restrict search to one law.
    Returns a list of payload dicts with a 'score' field added.
    """
    client = get_client()

    query_filter = None
    if law_id:
        query_filter = Filter(
            must=[FieldCondition(key="law_id", match=MatchValue(value=law_id))]
        )

    results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        query_filter=query_filter,
        limit=top_k,
        with_payload=True,
    )

    return [
        {**hit.payload, "score": hit.score}
        for hit in results.points
    ]


def get_collection_stats() -> dict:
    client = get_client()
    info = client.get_collection(COLLECTION_NAME)
    return {
        "total_vectors": info.points_count,
        "status": str(info.status),
    }
