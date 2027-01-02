from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable

from pydantic import BaseModel

from app.ai.contracts import AIProvider, GenerationResult, ProviderError, ProviderErrorCategory, TaskCategory


@dataclass
class ProviderRoute:
    primary: str | None = None
    fallbacks: list[str] | None = None


class AIProviderRouter:
    def __init__(
        self,
        providers: dict[str, AIProvider],
        *,
        primary: str,
        fallbacks: list[str] | None = None,
        allow_paid_fallback: bool = False,
        max_retries: int = 2,
        cooldown_seconds: int = 30,
    ):
        self.providers = {key.lower(): value for key, value in providers.items()}
        self.primary = primary.lower()
        self.fallbacks = [item.lower() for item in (fallbacks or [])]
        self.allow_paid_fallback = allow_paid_fallback
        self.max_retries = max(0, max_retries)
        self.cooldown_seconds = cooldown_seconds
        self.task_routes: dict[TaskCategory, ProviderRoute] = {}
        self.cooldowns: dict[str, float] = {}

    def configure_task(self, task: TaskCategory, route: ProviderRoute) -> None:
        self.task_routes[task] = route

    def _eligible(self, name: str, *, allow_paid: bool) -> AIProvider | None:
        provider = self.providers.get(name)
        if provider is None or not provider.is_available():
            return None
        if provider.paid and not allow_paid:
            return None
        if self.cooldowns.get(name, 0) > time.monotonic():
            return None
        return provider

    def _provider_names(self, task: TaskCategory, manual_provider: str | None) -> list[str]:
        route = self.task_routes.get(task)
        names = [manual_provider.lower()] if manual_provider else []
        if route:
            names.extend([route.primary.lower()] if route.primary else [])
            names.extend([item.lower() for item in (route.fallbacks or [])])
        names.extend([self.primary, *self.fallbacks])
        return list(dict.fromkeys(names))

    def run(self, operation: Callable[[AIProvider], GenerationResult], *, task: TaskCategory, manual_provider: str | None = None) -> GenerationResult:
        names = self._provider_names(task, manual_provider)
        last_error: ProviderError | None = None
        for index, name in enumerate(names):
            provider = self._eligible(name, allow_paid=index == 0 or self.allow_paid_fallback)
            if provider is None:
                continue
            for attempt in range(self.max_retries + 1):
                try:
                    result = operation(provider)
                    result.fallback_used = index > 0
                    return result
                except ProviderError as error:
                    last_error = error
                    if error.category in {ProviderErrorCategory.SAFETY_POLICY, ProviderErrorCategory.INVALID_REQUEST}:
                        raise
                    delay = max(0.25 * 2**attempt, getattr(error, "retry_after", 0))
                    if not error.retryable:
                        break
                    if attempt < min(3, self.max_retries) and delay <= 4:
                        time.sleep(delay)
                        continue
                    if error.category == ProviderErrorCategory.INVALID_OUTPUT:
                        break
                    self.cooldowns[name] = time.monotonic() + max(delay, self.cooldown_seconds)
                    break
        if last_error:
            raise last_error
        raise ProviderError("No eligible AI provider is available", ProviderErrorCategory.TEMPORARY_UNAVAILABLE, retryable=True)

    def generate_text(self, prompt: str, *, task: TaskCategory, provider: str | None = None) -> GenerationResult[str]:
        return self.run(lambda selected: selected.generate_text(prompt, task=task), task=task, manual_provider=provider)

    def generate_structured(self, prompt: str, response_model: type[BaseModel], *, task: TaskCategory, provider: str | None = None) -> GenerationResult[BaseModel]:
        return self.run(lambda selected: selected.generate_structured(prompt, response_model, task=task), task=task, manual_provider=provider)
