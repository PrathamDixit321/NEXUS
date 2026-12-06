from app.services.storage import LocalStorage


def test_local_storage_round_trip_and_materialization(tmp_path) -> None:
    storage = LocalStorage(tmp_path)

    storage.put("test-object.pdf", b"document contents", "application/pdf")

    assert storage.get("test-object.pdf") == b"document contents"
    with storage.materialize("test-object.pdf", ".pdf") as path:
        assert path.read_bytes() == b"document contents"


def test_local_storage_health_check(tmp_path) -> None:
    storage = LocalStorage(tmp_path)

    storage.check()

    assert not (tmp_path / ".healthcheck").exists()
