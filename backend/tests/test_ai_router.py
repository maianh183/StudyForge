from pydantic import BaseModel

import pytest

from app.ai.contracts import ProviderError, ProviderErrorCategory, TaskCategory
from app.ai.providers import MockAIProvider, OpenAIProvider
from app.ai.router import AIProviderRouter


class EmptyPayload(BaseModel):
    label: str = "ok"


def test_manual_selection_uses_requested_provider():
    router = AIProviderRouter({"mock": MockAIProvider()}, primary="mock")
    result = router.generate_text("hello", task=TaskCategory.DOCUMENT_ANALYSIS, provider="mock")
    assert result.provider == "mock"
    assert result.output.startswith("[MOCK]")


def test_retryable_failure_falls_back_to_mock():
    failing = MockAIProvider(fail_category=ProviderErrorCategory.RATE_LIMIT)
    router = AIProviderRouter({"openai": failing, "mock": MockAIProvider()}, primary="openai", fallbacks=["mock"], allow_paid_fallback=True, max_retries=0)
    result = router.generate_text("hello", task=TaskCategory.DOCUMENT_ANALYSIS)
    assert result.provider == "mock"
    assert result.fallback_used is True


def test_paid_fallback_is_blocked_without_authorization():
    failing = MockAIProvider(fail_category=ProviderErrorCategory.RATE_LIMIT)
    failing.paid = True
    router = AIProviderRouter({"paid": failing, "mock": MockAIProvider()}, primary="paid", fallbacks=["mock"], allow_paid_fallback=False, max_retries=0)
    result = router.generate_text("hello", task=TaskCategory.DOCUMENT_ANALYSIS)
    assert result.provider == "mock"


def test_structured_output_is_provider_neutral():
    router = AIProviderRouter({"mock": MockAIProvider()}, primary="mock")
    result = router.generate_structured("hello", EmptyPayload, task=TaskCategory.COURSE_STRUCTURE_GENERATION)
    assert result.output.label == "ok"


def test_non_operational_provider_is_not_selected():
    router = AIProviderRouter({"openai": OpenAIProvider("configured-key", "test-model")}, primary="openai")
    with pytest.raises(ProviderError) as error:
        router.generate_text("hello", task=TaskCategory.DOCUMENT_ANALYSIS)
    assert error.value.category == ProviderErrorCategory.TEMPORARY_UNAVAILABLE
