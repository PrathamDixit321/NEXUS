from unittest.mock import MagicMock, patch

from app.services import task_queue


def test_document_queue_is_disabled_by_default(monkeypatch) -> None:
    monkeypatch.setattr(task_queue.settings, "task_queue_enabled", False)

    assert task_queue.enqueue_document_processing("document-123") is False


def test_document_queue_enqueues_when_enabled(monkeypatch) -> None:
    monkeypatch.setattr(task_queue.settings, "task_queue_enabled", True)
    redis_connection = MagicMock()
    queue = MagicMock()

    with patch.object(task_queue.Redis, "from_url", return_value=redis_connection), patch.object(task_queue, "Queue", return_value=queue):
        assert task_queue.enqueue_document_processing("document-123") is True

    redis_connection.ping.assert_called_once()
    queue.enqueue.assert_called_once_with(
        "app.services.document_service.process_document_background",
        "document-123",
        job_timeout="10m",
        result_ttl=86400,
        failure_ttl=604800,
    )
