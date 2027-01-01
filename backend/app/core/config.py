import os
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel


def _load_local_env() -> None:
    """Load simple KEY=VALUE entries without adding a dotenv dependency."""
    for candidate in (Path.cwd() / ".env", Path(__file__).resolve().parents[2] / ".env"):
        if not candidate.exists():
            continue
        for line in candidate.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
        break


_load_local_env()


class Settings(BaseModel):
    app_name: str = os.getenv("APP_NAME", "StudyForge API")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./studyforge.db")
    ai_primary_provider: str = os.getenv("AI_PRIMARY_PROVIDER", "mock")
    ai_fallback_providers: str = os.getenv("AI_FALLBACK_PROVIDERS", "")
    ai_allow_paid_fallback: bool = os.getenv("AI_ALLOW_PAID_FALLBACK", "false").lower() == "true"
    ai_max_retries: int = int(os.getenv("AI_MAX_RETRIES", "2"))
    ai_request_timeout_seconds: int = int(os.getenv("AI_REQUEST_TIMEOUT_SECONDS", "30"))
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY") or None
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    gemini_api_key: str | None = os.getenv("GEMINI_API_KEY") or None
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    storage_dir: str = os.getenv("STORAGE_DIR", "./storage/documents")
    max_upload_size_mb: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "25"))
    max_archive_size_mb: int = int(os.getenv("MAX_ARCHIVE_SIZE_MB", "100"))

    def model_post_init(self, __context: object) -> None:
        backend_root = Path(__file__).resolve().parents[2]
        if self.database_url.startswith("sqlite:///./"):
            database_path = (backend_root / self.database_url.removeprefix("sqlite:///./")).resolve()
            self.database_url = f"sqlite:///{database_path.as_posix()}"
        storage_path = Path(self.storage_dir)
        if not storage_path.is_absolute():
            self.storage_dir = str((backend_root / storage_path).resolve())

    @property
    def fallback_providers(self) -> list[str]:
        return [item.strip().lower() for item in self.ai_fallback_providers.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
