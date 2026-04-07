"""
Indexing Celery task -- re-index resident data in Pinecone.
"""
import logging
from app.tasks.celery_app import celery_app

logger = logging.getLogger("careiq.tasks.indexing")


@celery_app.task(name="app.tasks.indexing.reindex_resident", bind=True, max_retries=3)
def reindex_resident(self, resident_id: str, tenant_id: str) -> dict:
    """Re-index a resident's data in Pinecone."""
    try:
        from app.ai.rag import index_resident
        from app.middleware.redis_client import get_redis

        count = index_resident(resident_id, tenant_id)

        # Log completion to Redis
        redis = get_redis()
        redis.hset(
            f"indexing_status:{tenant_id}",
            resident_id,
            f"completed:{count}",
        )
        redis.expire(f"indexing_status:{tenant_id}", 86400)

        logger.info(f"Re-indexed {count} chunks for resident {resident_id}")
        return {"status": "success", "chunks": count}

    except Exception as e:
        logger.error(f"Failed to re-index resident {resident_id}: {e}")
        raise self.retry(exc=e, countdown=60)
