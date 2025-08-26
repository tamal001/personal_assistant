from __future__ import annotations
import os
from pydantic import BaseModel


class Settings(BaseModel):
    app_name: str = "Gemini RAG Assistant"
    environment: str = os.getenv("ENV", "dev")
    google_api_key: str = os.getenv("GOOGLE_API_KEY", "")
    # Example: postgresql+asyncpg://postgres:postgres@localhost:5432/assistant
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@localhost:5432/assistant",
    )
    embed_dim: int = int(os.getenv("EMBED_DIM", 768))  # Gemini text-embedding-004 -> 768
    retrieval_top_k: int = int(os.getenv("RETRIEVAL_TOP_K", 8))


settings = Settings()
