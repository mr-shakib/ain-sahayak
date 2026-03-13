from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Application
    app_env: str = "development"
    app_debug: bool = True
    log_level: str = "INFO"

    # Groq
    groq_api_key: str = "not-set"
    groq_model: str = "llama-3.3-70b-versatile"

    # Qdrant
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333

    # PostgreSQL
    database_url: str = "postgresql+asyncpg://ain_sahayak:ain_sahayak_pass@localhost:5432/ain_sahayak"

    # Redis
    redis_url: str = "redis://localhost:6379"

    # Embedding model
    embedding_model: str = "intfloat/multilingual-e5-large"
    embedding_dimensions: int = 1024

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",  # ignore Docker-only vars (POSTGRES_USER, etc.)
    )


settings = Settings()  # type: ignore[call-arg]
