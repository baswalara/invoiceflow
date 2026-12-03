from __future__ import annotations

from pathlib import Path
from typing import Protocol

from supabase import Client, create_client

from app.core.config import Settings, get_settings


class StorageBackend(Protocol):
    def upload_pdf(self, object_path: str, content: bytes) -> None: ...
    def download_pdf(self, object_path: str) -> bytes: ...
    def create_signed_url(self, object_path: str, expires_in: int = 300) -> str | None: ...


class SupabaseStorageBackend:
    """Private Supabase Storage bucket backend."""

    def __init__(self, url: str, service_key: str, bucket: str) -> None:
        self._client: Client = create_client(url, service_key)
        self._bucket = bucket

    def upload_pdf(self, object_path: str, content: bytes) -> None:
        self._client.storage.from_(self._bucket).upload(
            path=object_path,
            file=content,
            file_options={"content-type": "application/pdf", "upsert": "true"},
        )

    def download_pdf(self, object_path: str) -> bytes:
        data = self._client.storage.from_(self._bucket).download(object_path)
        return bytes(data)

    def create_signed_url(self, object_path: str, expires_in: int = 300) -> str | None:
        res = self._client.storage.from_(self._bucket).create_signed_url(object_path, expires_in)
        if isinstance(res, dict):
            return res.get("signedURL") or res.get("signedUrl")
        return None


class LocalDevStorageBackend:
    """Local filesystem storage fallback for development/testing when Supabase is not configured."""

    def __init__(self, root_dir: str) -> None:
        self._root = Path(root_dir).resolve()
        self._root.mkdir(parents=True, exist_ok=True)

    def _resolve(self, object_path: str) -> Path:
        target = (self._root / object_path).resolve()
        if not str(target).startswith(str(self._root)):
            raise ValueError("Invalid storage object path")
        return target

    def upload_pdf(self, object_path: str, content: bytes) -> None:
        target = self._resolve(object_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)

    def download_pdf(self, object_path: str) -> bytes:
        target = self._resolve(object_path)
        return target.read_bytes()

    def create_signed_url(self, object_path: str, expires_in: int = 300) -> str | None:
        return None


def get_storage_service(settings: Settings | None = None) -> StorageBackend:
    cfg = settings or get_settings()
    if cfg.use_supabase_storage:
        return SupabaseStorageBackend(
            url=cfg.supabase_url,
            service_key=cfg.supabase_service_role_key,
            bucket=cfg.supabase_storage_bucket,
        )
    return LocalDevStorageBackend(cfg.local_storage_dir)
