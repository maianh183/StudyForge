from __future__ import annotations

from abc import ABC, abstractmethod
from enum import StrEnum
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field


class TaskCategory(StrEnum):
    DOCUMENT_ANALYSIS = "DOCUMENT_ANALYSIS"
    COURSE_STRUCTURE_GENERATION = "COURSE_STRUCTURE_GENERATION"
    LESSON_GENERATION = "LESSON_GENERATION"
    EXERCISE_EXTRACTION = "EXERCISE_EXTRACTION"
    EXERCISE_GENERATION = "EXERCISE_GENERATION"
    VOCABULARY_EXTRACTION = "VOCABULARY_EXTRACTION"
    ANSWER_VALIDATION = "ANSWER_VALIDATION"
    AI_ASSISTED_ASSESSMENT = "AI_ASSISTED_ASSESSMENT"


class ProviderCapability(StrEnum):
    TEXT_GENERATION = "TEXT_GENERATION"
    STRUCTURED_OUTPUT = "STRUCTURED_OUTPUT"
    DOCUMENT_ANALYSIS = "DOCUMENT_ANALYSIS"


class ProviderErrorCategory(StrEnum):
    RATE_LIMIT = "RATE_LIMIT"
    QUOTA_EXHAUSTED = "QUOTA_EXHAUSTED"
    BILLING = "BILLING"
    TIMEOUT = "TIMEOUT"
    TEMPORARY_UNAVAILABLE = "TEMPORARY_UNAVAILABLE"
    INVALID_REQUEST = "INVALID_REQUEST"
    SAFETY_POLICY = "SAFETY_POLICY"
    AUTHENTICATION = "AUTHENTICATION"
    MISSING_CREDENTIALS = "MISSING_CREDENTIALS"
    UNSUPPORTED_MODEL = "UNSUPPORTED_MODEL"
    INVALID_OUTPUT = "INVALID_OUTPUT"
    LIMIT = "LIMIT"
    UNKNOWN = "UNKNOWN"


class ProviderError(Exception):
    def __init__(self, message: str, category: ProviderErrorCategory, *, retryable: bool = False):
        super().__init__(message)
        self.category = category
        self.retryable = retryable


class TokenUsage(BaseModel):
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None


OutputT = TypeVar("OutputT")


class GenerationResult(BaseModel, Generic[OutputT]):
    output: Any
    provider: str
    model: str
    usage: TokenUsage | None = None
    estimated_cost: float | None = None
    latency_ms: int | None = None
    fallback_used: bool = False


class ProviderStatus(BaseModel):
    provider: str
    registered: bool
    configured: bool
    enabled: bool
    implemented: bool
    operational: bool
    available: bool
    model: str
    capabilities: list[ProviderCapability] = Field(default_factory=list)
    tasks: list[TaskCategory] = Field(default_factory=lambda: list(TaskCategory))
    context_limit: int | None = None
    output_limit: int | None = None
    temporarily_unavailable: bool = False
    detail: str | None = None


class AIProvider(ABC):
    name: str
    model: str
    paid: bool = False
    registered: bool = True
    implemented: bool = True

    @abstractmethod
    def capabilities(self) -> set[ProviderCapability]:
        raise NotImplementedError

    @abstractmethod
    def is_available(self) -> bool:
        raise NotImplementedError

    def is_configured(self) -> bool:
        return True

    def is_operational(self) -> bool:
        return self.implemented and self.is_configured() and self.is_available()

    @abstractmethod
    def generate_text(self, prompt: str, *, task: TaskCategory) -> GenerationResult[str]:
        raise NotImplementedError

    @abstractmethod
    def generate_structured(self, prompt: str, response_model: type[BaseModel], *, task: TaskCategory) -> GenerationResult[BaseModel]:
        raise NotImplementedError

    def analyze_document(self, content: str, *, task: TaskCategory = TaskCategory.DOCUMENT_ANALYSIS) -> GenerationResult[str]:
        if ProviderCapability.DOCUMENT_ANALYSIS not in self.capabilities():
            raise ProviderError("Provider does not support document analysis", ProviderErrorCategory.INVALID_REQUEST)
        return self.generate_text(content, task=task)

    def status(self) -> ProviderStatus:
        configured = self.is_configured()
        operational = self.is_operational()
        return ProviderStatus(
            provider=self.name,
            registered=self.registered,
            configured=configured,
            enabled=configured,
            implemented=self.implemented,
            operational=operational,
            available=operational,
            model=self.model,
            capabilities=list(self.capabilities()),
            detail=None if operational else "Provider is not operational",
        )
