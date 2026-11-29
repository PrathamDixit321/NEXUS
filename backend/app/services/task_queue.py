"""Optional Redis/RQ dispatch for long-running application work."""

import logging

from redis import Redis
from rq import Queue

from app.core.config import get_settings


logger = logging.getLogger("nexusai.task_queue")
settings = get_settings()


def enqueue_document_processing(document_id: str) -> bool:
    """Queue document processing when Redis workers are enabled and reachable.

    Returning ``False`` deliberately lets local development fall back to
    FastAPI's in-process background task without needing Redis.
    """
    if not settings.task_queue_enabled:
        return False

    try:
        connection = Redis.from_url(
            settings.redis_url,
            socket_connect_timeout=1,
            socket_timeout=1,
        )
        connection.ping()
        queue = Queue(settings.document_queue_name, connection=connection)
        queue.enqueue(
            "app.services.document_service.process_document_background",
            document_id,
            job_timeout="10m",
            result_ttl=86400,
            failure_ttl=604800,
        )
        return True
    except Exception as error:
        logger.warning("Document queue unavailable; using local fallback: %s", error)
        return False
