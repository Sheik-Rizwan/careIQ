"""
Pinecone vector store client -- namespaced per tenant:resident.
"""
import logging
from typing import Optional

from pinecone import Pinecone, ServerlessSpec

from app.config import get_settings

logger = logging.getLogger("careiq.pinecone")
settings = get_settings()

_pinecone: Optional[Pinecone] = None
_index = None


def _get_pinecone() -> Pinecone:
    global _pinecone
    if _pinecone is None:
        if not settings.pinecone_api_key:
            logger.warning("Pinecone API key not set.")
            return None
        _pinecone = Pinecone(api_key=settings.pinecone_api_key)
    return _pinecone


def _get_index():
    global _index
    if _index is None:
        pc = _get_pinecone()
        if pc is None:
            return None

        index_name = settings.pinecone_index_name
        existing = [idx.name for idx in pc.list_indexes()]

        if index_name not in existing:
            pc.create_index(
                name=index_name,
                dimension=1536,
                metric="cosine",
                spec=ServerlessSpec(cloud="aws", region=settings.pinecone_environment),
            )
            logger.info(f"Created Pinecone index: {index_name}")

        _index = pc.Index(index_name)
    return _index


def get_namespace(tenant_id: str, resident_id: str) -> str:
    """Build namespace string for tenant:resident isolation."""
    return f"{tenant_id}:{resident_id}"


def upsert_vectors(
    tenant_id: str,
    resident_id: str,
    vectors: list[dict],
) -> bool:
    """Upsert vectors into the tenant:resident namespace.
    
    Each vector dict: {id, values, metadata}
    """
    index = _get_index()
    if index is None:
        logger.warning("Pinecone not available. Skipping upsert.")
        return False

    namespace = get_namespace(tenant_id, resident_id)

    # Batch upsert in chunks of 100
    batch_size = 100
    for i in range(0, len(vectors), batch_size):
        batch = vectors[i : i + batch_size]
        upsert_data = [
            (v["id"], v["values"], v.get("metadata", {})) for v in batch
        ]
        index.upsert(vectors=upsert_data, namespace=namespace)

    logger.info(
        f"Upserted {len(vectors)} vectors to namespace {namespace}"
    )
    return True


def query_vectors(
    tenant_id: str,
    resident_id: str,
    query_vector: list[float],
    top_k: int = 5,
    filter_dict: Optional[dict] = None,
) -> list[dict]:
    """Query vectors from the tenant:resident namespace."""
    index = _get_index()
    if index is None:
        logger.warning("Pinecone not available. Returning empty results.")
        return []

    namespace = get_namespace(tenant_id, resident_id)

    results = index.query(
        vector=query_vector,
        top_k=top_k,
        namespace=namespace,
        include_metadata=True,
        filter=filter_dict,
    )

    return [
        {
            "id": match.id,
            "score": match.score,
            "metadata": match.metadata,
        }
        for match in results.matches
    ]


def delete_namespace(tenant_id: str, resident_id: str) -> bool:
    """Delete all vectors in a tenant:resident namespace."""
    index = _get_index()
    if index is None:
        return False

    namespace = get_namespace(tenant_id, resident_id)
    index.delete(delete_all=True, namespace=namespace)
    logger.info(f"Deleted namespace: {namespace}")
    return True
