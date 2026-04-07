"""
OpenAI embedding client -- text-embedding-3-small (1536-dim).
"""
import logging
from typing import Optional

from openai import OpenAI

from app.config import get_settings

logger = logging.getLogger("careiq.embeddings")
settings = get_settings()

_client: Optional[OpenAI] = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=settings.openai_api_key)
    return _client


def embed_text(text: str) -> list[float]:
    """Embed a single text string → 1536-dim vector."""
    if not settings.openai_api_key:
        logger.warning("OpenAI API key not set. Returning zero vector.")
        return [0.0] * 1536

    client = _get_client()
    response = client.embeddings.create(
        input=text,
        model=settings.openai_embedding_model,
    )
    return response.data[0].embedding


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed multiple texts in a single batch call."""
    if not settings.openai_api_key:
        logger.warning("OpenAI API key not set. Returning zero vectors.")
        return [[0.0] * 1536 for _ in texts]

    if not texts:
        return []

    client = _get_client()
    response = client.embeddings.create(
        input=texts,
        model=settings.openai_embedding_model,
    )
    return [item.embedding for item in response.data]
