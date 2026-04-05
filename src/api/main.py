from datetime import datetime

import redis.asyncio as aioredis
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
from qdrant_client import AsyncQdrantClient

from src.api.routes import ask, feedback, laws, search
from src.config import settings

app = FastAPI(
    title="Ain Sahayak",
    description="AI-powered legal assistant for Bangladesh",
    version="0.1.0",
)

# CORS — allow the frontend origin to call the API.
# In development: localhost:3000 (Next.js dev server).
# In production: replace with your actual domain.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(ask.router, prefix="/v1")
app.include_router(search.router, prefix="/v1")
app.include_router(laws.router, prefix="/v1")
app.include_router(feedback.router, prefix="/v1")


@app.get("/v1/health")
async def health_check() -> dict:
    status = {
        "status": "healthy",
        "version": "0.1.0",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {
            "api": "up",
            "vector_db": "unknown",
            "cache": "unknown",
        },
    }

    # Check Qdrant
    try:
        client = AsyncQdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)
        await client.get_collections()
        status["services"]["vector_db"] = "up"
        await client.close()
    except Exception as e:
        logger.warning(f"Qdrant health check failed: {e}")
        status["services"]["vector_db"] = "down"
        status["status"] = "degraded"

    # Check Redis
    try:
        r = aioredis.from_url(settings.redis_url)
        await r.ping()
        status["services"]["cache"] = "up"
        await r.aclose()
    except Exception as e:
        logger.warning(f"Redis health check failed: {e}")
        status["services"]["cache"] = "down"
        status["status"] = "degraded"

    return status
