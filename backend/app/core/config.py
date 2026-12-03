from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: str = "development"
    database_url: str = "sqlite:///./invoiceflow_dev.db"

    supabase_url: str = ""
    supabase_service_role_key: str = ""
    supabase_storage_bucket: str = "invoice-documents"
    local_storage_dir: str = str(Path(__file__).resolve().parents[2] / ".local_storage")

    frontend_origin: str = "http://localhost:5173"
    demo_password: str = "demo_login_admin"
    session_secret: str = "dev-insecure-secret-change-in-production-32bytes"
    session_cookie_name: str = "invoiceflow_session"
    session_max_age_seconds: int = 60 * 60 * 24 * 7  # 7 days

    max_upload_mb: int = 10
    max_pdf_pages: int = 10
    ocr_dpi: int = 150
    ocr_language: str = "eng"
    field_confidence_threshold: float = 0.90
    field_medium_confidence_threshold: float = 0.75
    min_native_text_chars_per_page: int = 40
    duplicate_date_window_days: int = 2

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def use_supabase_storage(self) -> bool:
        return bool(self.supabase_url.strip() and self.supabase_service_role_key.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
