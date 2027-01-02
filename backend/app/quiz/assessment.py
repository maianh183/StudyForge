from dataclasses import dataclass
import math
import unicodedata
from typing import Any

from app.quiz.schemas import AssessmentStatus, QuestionType


@dataclass(frozen=True)
class Assessment:
    status: AssessmentStatus
    earned_points: float
    max_points: float
    answer: Any
    correct_answer: Any
    explanation: str | None


def normalize_text(
    value: Any, *, case_sensitive: bool = False, collapse_whitespace: bool = True, form: str = "NFKC"
) -> str:
    text = unicodedata.normalize(form, str(value))
    if collapse_whitespace:
        text = " ".join(text.split())
    return text if case_sensitive else text.casefold()


def assess_question(
    question_type: QuestionType | str,
    answer_spec: dict[str, Any],
    answer: Any,
    max_points: float,
    explanation: str | None = None,
) -> Assessment:
    qtype = QuestionType(question_type)
    if not valid_answer(qtype, answer_spec, answer):
        return Assessment(
            AssessmentStatus.INCORRECT, 0, max_points, answer, _public_correct(qtype, answer_spec), explanation
        )
    if answer is None or answer == "" or answer == []:
        return Assessment(
            AssessmentStatus.UNANSWERED, 0, max_points, answer, _public_correct(qtype, answer_spec), explanation
        )
    if qtype in {QuestionType.ESSAY, QuestionType.CODE_WRITING, QuestionType.CODE_ANALYSIS}:
        return Assessment(AssessmentStatus.PENDING, 0, max_points, answer, None, explanation)
    correct = False
    public_correct: Any = _public_correct(qtype, answer_spec)
    if qtype == QuestionType.SINGLE_CHOICE:
        correct = isinstance(answer, str) and answer == answer_spec["correct_option_id"]
    elif qtype == QuestionType.MULTIPLE_CHOICE:
        correct = isinstance(answer, list) and set(answer) == set(answer_spec["correct_option_ids"])
    elif qtype == QuestionType.TRUE_FALSE:
        correct = isinstance(answer, bool) and answer is answer_spec["correct"]
    elif qtype == QuestionType.SHORT_ANSWER:
        case_sensitive = bool(answer_spec.get("case_sensitive", False))
        collapse = bool(answer_spec.get("normalize_whitespace", True))
        form = answer_spec.get("unicode_form", "NFKC")
        expected = {
            normalize_text(item, case_sensitive=case_sensitive, collapse_whitespace=collapse, form=form)
            for item in answer_spec["accepted_answers"]
        }
        correct = (
            normalize_text(answer, case_sensitive=case_sensitive, collapse_whitespace=collapse, form=form)
            in expected
        )
    elif qtype == QuestionType.FILL_IN_THE_BLANK:
        if isinstance(answer, list) and len(answer) == len(answer_spec["blanks"]):
            correct = all(
                normalize_text(given) in {normalize_text(item) for item in blank["accepted_answers"]}
                for given, blank in zip(answer, answer_spec["blanks"])
            )
    elif qtype == QuestionType.NUMERICAL:
        try:
            candidate = float(answer)
            expected = float(answer_spec["correct"])
            tolerance = float(answer_spec.get("tolerance", 0))
            correct = (
                math.isfinite(candidate)
                and math.isfinite(expected)
                and math.isfinite(tolerance)
                and abs(candidate - expected) <= tolerance
            )
        except (TypeError, ValueError, OverflowError):
            correct = False
    elif qtype == QuestionType.MATCHING:
        correct = isinstance(answer, dict) and answer == answer_spec["pairs"]
    elif qtype == QuestionType.ORDERING:
        correct = isinstance(answer, list) and answer == answer_spec["correct_order"]
    status = AssessmentStatus.CORRECT if correct else AssessmentStatus.INCORRECT
    return Assessment(status, max_points if correct else 0, max_points, answer, public_correct, explanation)


def _public_correct(question_type: QuestionType, answer_spec: dict[str, Any]) -> Any:
    if question_type == QuestionType.SINGLE_CHOICE:
        return answer_spec.get("correct_option_id")
    if question_type == QuestionType.MULTIPLE_CHOICE:
        return answer_spec.get("correct_option_ids")
    if question_type == QuestionType.TRUE_FALSE:
        return answer_spec.get("correct")
    if question_type == QuestionType.SHORT_ANSWER:
        return answer_spec.get("accepted_answers")
    if question_type == QuestionType.FILL_IN_THE_BLANK:
        return [blank.get("accepted_answers") for blank in answer_spec.get("blanks", [])]
    if question_type == QuestionType.NUMERICAL:
        return {"correct": answer_spec.get("correct"), "tolerance": answer_spec.get("tolerance", 0)}
    if question_type == QuestionType.MATCHING:
        return answer_spec.get("pairs")
    if question_type == QuestionType.ORDERING:
        return answer_spec.get("correct_order")
    return None


def valid_answer(kind, spec, answer, options=None):
    if answer is None:
        return True
    if kind == "NUMERICAL":
        try:
            return not isinstance(answer, bool) and math.isfinite(float(answer))
        except (TypeError, ValueError, OverflowError):
            return False
    if kind == "TRUE_FALSE":
        return isinstance(answer, bool)
    if kind in ("MULTIPLE_CHOICE", "ORDERING"):
        return (
            isinstance(answer, list)
            and all(isinstance(x, str) and (options is None or x in options) for x in answer)
            and len(answer) == len(set(answer))
        )
    if kind == "MATCHING":
        return isinstance(answer, dict) and all(isinstance(v, str) for v in answer.values())
    if kind == "FILL_IN_THE_BLANK":
        return (
            isinstance(answer, list)
            and len(answer) == len(spec["blanks"])
            and all(isinstance(x, str) for x in answer)
        )
    return (
        isinstance(answer, str)
        and len(answer) <= 30000
        and (kind != "SINGLE_CHOICE" or options is None or answer in options)
    )
