from datetime import datetime
from enum import StrEnum
import math
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator


class QuestionType(StrEnum):
    SINGLE_CHOICE = "SINGLE_CHOICE"
    MULTIPLE_CHOICE = "MULTIPLE_CHOICE"
    TRUE_FALSE = "TRUE_FALSE"
    SHORT_ANSWER = "SHORT_ANSWER"
    FILL_IN_THE_BLANK = "FILL_IN_THE_BLANK"
    NUMERICAL = "NUMERICAL"
    MATCHING = "MATCHING"
    ORDERING = "ORDERING"
    ESSAY = "ESSAY"
    CODE_WRITING = "CODE_WRITING"
    CODE_ANALYSIS = "CODE_ANALYSIS"


class QuestionOrigin(StrEnum):
    SOURCE_EXTRACTED = "SOURCE_EXTRACTED"
    AI_GENERATED = "AI_GENERATED"
    TEMPLATE_GENERATED = "TEMPLATE_GENERATED"
    USER_CREATED = "USER_CREATED"


class QuizMode(StrEnum):
    PRACTICE = "PRACTICE"
    ASSESSMENT = "ASSESSMENT"


class FeedbackPolicy(StrEnum):
    IMMEDIATE = "IMMEDIATE"
    AFTER_SUBMISSION = "AFTER_SUBMISSION"


class SessionState(StrEnum):
    CREATED = "CREATED"
    IN_PROGRESS = "IN_PROGRESS"
    SUBMITTED = "SUBMITTED"
    COMPLETED = "COMPLETED"
    ABANDONED = "ABANDONED"
    EXPIRED = "EXPIRED"


class AssessmentStatus(StrEnum):
    PARTIAL = "PARTIAL"
    CORRECT = "CORRECT"
    INCORRECT = "INCORRECT"
    UNANSWERED = "UNANSWERED"
    PENDING = "PENDING"


class QuestionOptionInput(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    label: str = Field(min_length=1, max_length=5000)


class QuestionCreate(BaseModel):
    question_type: QuestionType
    prompt: str = Field(min_length=1, max_length=10000)
    options: list[QuestionOptionInput] = Field(default_factory=list, max_length=100)
    answer_spec: dict[str, Any]
    explanation: str | None = Field(default=None, max_length=10000)
    max_points: float = Field(default=1, ge=0, le=1000)
    difficulty: str | None = Field(default=None, max_length=32)
    tags: list[str] = Field(default_factory=list, max_length=50)
    origin: QuestionOrigin = QuestionOrigin.USER_CREATED
    source_reference_id: str | None = None
    learning_context: dict[str, Any] | None = None

    @field_validator("options")
    @classmethod
    def unique_option_ids(cls, value: list[QuestionOptionInput]) -> list[QuestionOptionInput]:
        ids = [option.id for option in value]
        if len(ids) != len(set(ids)):
            raise ValueError("Question option identifiers must be unique")
        return value

    @model_validator(mode="after")
    def validate_answer_spec(self):
        validate_question_definition(self.question_type, self.options, self.answer_spec)
        return self


class QuestionResponse(BaseModel):
    id: str
    question_type: QuestionType
    prompt: str
    options: list[QuestionOptionInput]
    explanation: str | None
    max_points: float
    difficulty: str | None
    tags: list[str]
    origin: QuestionOrigin
    source_reference_id: str | None
    learning_context: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime


class QuizCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=5000)
    question_ids: list[str] = Field(min_length=1, max_length=500)
    question_count: int | None = Field(default=None, ge=1, le=500)
    randomize_questions: bool = False
    randomize_options: bool = False
    time_limit_seconds: int | None = Field(default=None, ge=1, le=86400)
    feedback_policy: FeedbackPolicy = FeedbackPolicy.AFTER_SUBMISSION
    scoring_policy: dict[str, Any] = Field(default_factory=lambda: {"type": "EXACT"})

    @field_validator("scoring_policy")
    @classmethod
    def supported_scoring_policy(cls, value: dict[str, Any]) -> dict[str, Any]:
        if value.get("type", "EXACT") != "EXACT":
            raise ValueError("Only the EXACT scoring policy is supported in Phase 3")
        return {"type": "EXACT"}


class QuizResponse(BaseModel):
    id: str
    title: str
    description: str | None
    question_count: int
    randomize_questions: bool
    randomize_options: bool
    time_limit_seconds: int | None
    feedback_policy: FeedbackPolicy
    scoring_policy: dict[str, Any]
    created_at: datetime


class StartSessionRequest(BaseModel):
    mode: QuizMode = QuizMode.PRACTICE


class AnswerRequest(BaseModel):
    session_question_id: str
    answer: Any = None


class QuizSessionQuestionResponse(BaseModel):
    id: str
    position: int
    question_id: str
    question_type: QuestionType
    prompt: str
    options: list[QuestionOptionInput]
    answer: Any = None
    max_points: float
    feedback_status: AssessmentStatus | None = None
    feedback_correct_answer: Any = None
    feedback_explanation: str | None = None


class QuizSessionResponse(BaseModel):
    id: str
    quiz_id: str
    mode: QuizMode
    state: SessionState
    feedback_policy: FeedbackPolicy
    questions: list[QuizSessionQuestionResponse]
    started_at: datetime
    deadline_at: datetime | None = None
    remaining_seconds: int | None = None
    submitted_at: datetime | None = None


class AssessmentItemResponse(BaseModel):
    source: dict[str, Any] | None = None
    session_question_id: str
    status: AssessmentStatus
    earned_points: float
    max_points: float
    answer: Any = None
    correct_answer: Any = None
    explanation: str | None = None


class AssessmentResultResponse(BaseModel):
    session_id: str
    earned_points: float
    max_points: float
    percentage: float | None
    correct_count: int
    incorrect_count: int
    unanswered_count: int
    pending_count: int
    is_final: bool
    score_status: str
    items: list[AssessmentItemResponse]


def _require_option_ids(options: list[QuestionOptionInput], ids: list[str]) -> None:
    available = {option.id for option in options}
    if not ids or any(not isinstance(identifier,str) or identifier not in available for identifier in ids):
        raise ValueError("Answer specification references invalid option identifiers")


def validate_question_definition(question_type: QuestionType, options: list[QuestionOptionInput], answer_spec: dict[str, Any]) -> None:
    if any(not x.id.strip() or not x.label.strip() for x in options):
        raise ValueError("Options cannot be blank")
    if question_type in (QuestionType.SHORT_ANSWER,QuestionType.FILL_IN_THE_BLANK):
        specs=[answer_spec] if question_type==QuestionType.SHORT_ANSWER else answer_spec.get("blanks")
        if not isinstance(specs,list):
            raise ValueError("Missing blanks")
        for spec in specs:
            if not isinstance(spec,dict) or not isinstance(spec.get("accepted_answers"),list) or any(not isinstance(a,str) or not a.strip() for a in spec["accepted_answers"]):
                raise ValueError("Expected nonempty text alternatives")
            if spec.get("unicode_form","NFKC") not in ("NFKC","NFC") or any(type(spec.get(k,False)) is not bool for k in ("case_sensitive","normalize_whitespace")):
                raise ValueError("Invalid normalization policy")
    if question_type == QuestionType.SINGLE_CHOICE:
        if len(options) < 2 or not isinstance(answer_spec.get("correct_option_id"), str):
            raise ValueError("SINGLE_CHOICE requires at least two options and one correct_option_id")
        _require_option_ids(options, [answer_spec["correct_option_id"]])
    elif question_type == QuestionType.MULTIPLE_CHOICE:
        if len(options) < 2 or not isinstance(answer_spec.get("correct_option_ids"), list):
            raise ValueError("MULTIPLE_CHOICE requires options and correct_option_ids")
        _require_option_ids(options,answer_spec["correct_option_ids"])
        if len(answer_spec["correct_option_ids"]) != len(set(answer_spec["correct_option_ids"])):
            raise ValueError("MULTIPLE_CHOICE correct option identifiers must be unique")
        _require_option_ids(options, answer_spec["correct_option_ids"])
    elif question_type == QuestionType.TRUE_FALSE:
        if not isinstance(answer_spec.get("correct"), bool):
            raise ValueError("TRUE_FALSE requires a boolean correct value")
    elif question_type == QuestionType.SHORT_ANSWER:
        if answer_spec.get("unicode_form", "NFKC") not in ("NFKC", "NFC"):
            raise ValueError("Unsupported Unicode normalization")
        if not isinstance(answer_spec.get("accepted_answers"), list) or not answer_spec["accepted_answers"]:
            raise ValueError("SHORT_ANSWER requires accepted_answers")
    elif question_type == QuestionType.FILL_IN_THE_BLANK:
        blanks = answer_spec.get("blanks")
        if not isinstance(blanks, list) or not blanks or any(not isinstance(item, dict) or not isinstance(item.get("accepted_answers"), list) or not item["accepted_answers"] for item in blanks):
            raise ValueError("FILL_IN_THE_BLANK requires accepted answers for each blank")
    elif question_type == QuestionType.NUMERICAL:
        if not isinstance(answer_spec.get("correct"), (int, float)) or abs(answer_spec["correct"])>1.79e308 or isinstance(answer_spec.get("correct"), bool) or not math.isfinite(float(answer_spec["correct"])):
            raise ValueError("NUMERICAL requires a finite numeric correct value")
        tolerance = answer_spec.get("tolerance", 0)
        if isinstance(tolerance,bool) or not isinstance(tolerance, (int, float)) or abs(tolerance)>1.79e308 or not math.isfinite(float(tolerance)) or tolerance < 0:
            raise ValueError("NUMERICAL tolerance must be non-negative")
    elif question_type == QuestionType.MATCHING:
        pairs = answer_spec.get("pairs")
        if not isinstance(pairs, dict) or not pairs:
            raise ValueError("MATCHING requires pairs")
    elif question_type == QuestionType.ORDERING:
        correct_order = answer_spec.get("correct_order")
        if not isinstance(correct_order, list) or not correct_order:
            raise ValueError("ORDERING requires correct_order")
        _require_option_ids(options, correct_order)
    elif question_type in {QuestionType.ESSAY, QuestionType.CODE_WRITING, QuestionType.CODE_ANALYSIS}:
        if answer_spec.get("manual_review") is not True:
            raise ValueError("Unsupported open-ended types require manual_review=true")
