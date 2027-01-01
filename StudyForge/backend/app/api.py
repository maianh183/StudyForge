from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.ai.contracts import ProviderStatus
from app.ai.providers import GeminiProvider, MockAIProvider, OpenAIProvider
from app.ai.router import AIProviderRouter
from app.core.config import Settings, get_settings
from app.db import get_db

router = APIRouter(prefix="/api")


def build_router(settings: Settings) -> AIProviderRouter:
    providers = {
        "mock": MockAIProvider(),
        "openai": OpenAIProvider(settings.openai_api_key, settings.openai_model),
        "gemini": GeminiProvider(settings.gemini_api_key, settings.gemini_model),
    }
    return AIProviderRouter(providers, primary=settings.ai_primary_provider, fallbacks=settings.fallback_providers, allow_paid_fallback=settings.ai_allow_paid_fallback, max_retries=settings.ai_max_retries)


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok", "service": "studyforge-api"}


@router.get("/ai/providers", response_model=list[ProviderStatus])
def provider_status(settings: Settings = Depends(get_settings)) -> list[ProviderStatus]:
    return [provider.status() for provider in build_router(settings).providers.values()]


@router.get("/ai/settings")
def ai_settings(settings: Settings = Depends(get_settings)) -> dict[str, object]:
    return {"primary_provider": settings.ai_primary_provider, "fallback_providers": settings.fallback_providers, "allow_paid_fallback": settings.ai_allow_paid_fallback, "max_retries": settings.ai_max_retries, "request_timeout_seconds": settings.ai_request_timeout_seconds}
