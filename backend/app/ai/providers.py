from __future__ import annotations

from pydantic import BaseModel

from app.ai.contracts import AIProvider, GenerationResult, ProviderCapability, ProviderError, ProviderErrorCategory, TaskCategory


class MockAIProvider(AIProvider):
    name = "mock"
    model = "mock-local"
    paid = False

    def __init__(self, *, fail_category: ProviderErrorCategory | None = None):
        self.fail_category = fail_category

    def capabilities(self) -> set[ProviderCapability]:
        return set(ProviderCapability)

    def is_available(self) -> bool:
        return True

    def is_configured(self) -> bool:
        return True

    def _check_failure(self) -> None:
        if self.fail_category:
            raise ProviderError("Mock provider failure", self.fail_category, retryable=self.fail_category not in {ProviderErrorCategory.INVALID_REQUEST, ProviderErrorCategory.SAFETY_POLICY})

    def generate_text(self, prompt: str, *, task: TaskCategory) -> GenerationResult[str]:
        self._check_failure()
        return GenerationResult(output=f"[MOCK] {prompt[:500]}", provider=self.name, model=self.model)

    def generate_structured(self, prompt: str, response_model: type[BaseModel], *, task: TaskCategory) -> GenerationResult[BaseModel]:
        self._check_failure()
        try:
            value = response_model.model_validate({})
        except Exception as exc:
            raise ProviderError(f"Mock output requires defaults for {response_model.__name__}", ProviderErrorCategory.INVALID_REQUEST) from exc
        return GenerationResult(output=value, provider=self.name, model=self.model)


class OpenAIProvider(AIProvider):
    name = "openai"
    paid = True
    implemented = False

    def __init__(self, api_key: str | None, model: str):
        self.api_key, self.model = api_key, model

    def capabilities(self) -> set[ProviderCapability]:
        return set(ProviderCapability)

    def is_available(self) -> bool:
        return bool(self.api_key)

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def is_operational(self) -> bool:
        return False

    def _not_implemented(self) -> None:
        raise ProviderError("OpenAI adapter is configured but network execution is not enabled in this foundation", ProviderErrorCategory.TEMPORARY_UNAVAILABLE, retryable=True)

    def generate_text(self, prompt: str, *, task: TaskCategory) -> GenerationResult[str]:
        self._not_implemented()

    def generate_structured(self, prompt: str, response_model: type[BaseModel], *, task: TaskCategory) -> GenerationResult[BaseModel]:
        self._not_implemented()


class GeminiProvider(OpenAIProvider):
    name = "gemini"

    def __init__(self, api_key: str | None, model: str):
        super().__init__(api_key, model)
