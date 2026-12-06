"""Document storage backends for local development and Supabase Storage."""

from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Iterator

import httpx

from app.core.config import get_settings


class StorageError(RuntimeError):
    """Raised when an object cannot be stored or retrieved."""


class LocalStorage:
    def __init__(self, root: Path) -> None:
        self.root = root

    def put(self, key: str, payload: bytes, _: str) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / key).write_bytes(payload)

    def get(self, key: str) -> bytes:
        path = self.root / key
        if not path.exists():
            raise StorageError("Document storage file not found")
        return path.read_bytes()

    def check(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        probe = self.root / ".healthcheck"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()

    @contextmanager
    def materialize(self, key: str, _: str) -> Iterator[Path]:
        path = self.root / key
        if not path.exists():
            raise StorageError("Document storage file not found")
        yield path


class SupabaseStorage:
    def __init__(self, base_url: str, service_role_key: str, bucket: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.service_role_key = service_role_key
        self.bucket = bucket

    @property
    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.service_role_key}", "apikey": self.service_role_key}

    def object_url(self, key: str) -> str:
        return f"{self.base_url}/storage/v1/object/{self.bucket}/{key}"

    def put(self, key: str, payload: bytes, content_type: str) -> None:
        headers = {**self.headers, "Content-Type": content_type, "x-upsert": "false"}
        try:
            response = httpx.post(self.object_url(key), content=payload, headers=headers, timeout=30.0)
            response.raise_for_status()
        except httpx.HTTPError as error:
            raise StorageError("Could not upload document to Supabase Storage") from error

    def get(self, key: str) -> bytes:
        try:
            response = httpx.get(self.object_url(key), headers=self.headers, timeout=30.0)
            response.raise_for_status()
            return response.content
        except httpx.HTTPError as error:
            raise StorageError("Could not retrieve document from Supabase Storage") from error

    def check(self) -> None:
        try:
            response = httpx.get(
                f"{self.base_url}/storage/v1/bucket/{self.bucket}",
                headers=self.headers,
                timeout=10.0,
            )
            response.raise_for_status()
        except httpx.HTTPError as error:
            raise StorageError("Supabase Storage health check failed") from error

    @contextmanager
    def materialize(self, key: str, suffix: str) -> Iterator[Path]:
        temporary = NamedTemporaryFile(delete=False, suffix=suffix)
        path = Path(temporary.name)
        try:
            temporary.write(self.get(key))
            temporary.close()
            yield path
        finally:
            temporary.close()
            path.unlink(missing_ok=True)


def get_storage():
    """Return the configured document storage implementation."""
    settings = get_settings()
    if settings.storage_backend == "supabase":
        return SupabaseStorage(
            base_url=settings.supabase_url or "",
            service_role_key=settings.supabase_service_role_key or "",
            bucket=settings.supabase_storage_bucket,
        )
    return LocalStorage(settings.storage_path)
