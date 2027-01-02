from collections.abc import Generator
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
import pytest

from app.db import Base, get_db
from app.main import app
from app.quiz.assessment import assess_question
from app.quiz.schemas import AnswerRequest, AssessmentStatus, FeedbackPolicy, QuestionCreate, QuestionType, QuizCreate, QuizMode
from app.quiz.service import QuizService
from pydantic import ValidationError


def test_assessment_rules_preserve_unicode_and_numeric_safety():
    assert assess_question(QuestionType.SHORT_ANSWER, {"accepted_answers": ["こんにちは"]}, "  こんにちは ", 1).status == AssessmentStatus.CORRECT
    assert assess_question(QuestionType.MULTIPLE_CHOICE, {"correct_option_ids": ["a", "b"]}, ["b", "a"], 1).status == AssessmentStatus.CORRECT
    assert assess_question(QuestionType.NUMERICAL, {"correct": 10, "tolerance": 0.1}, "not-a-number", 1).status == AssessmentStatus.INCORRECT


def test_all_mandatory_question_types_and_pending_contracts():
    cases = [
        (QuestionType.SINGLE_CHOICE, {"correct_option_id": "a"}, "a", AssessmentStatus.CORRECT),
        (QuestionType.MULTIPLE_CHOICE, {"correct_option_ids": ["a", "b"]}, ["b", "a"], AssessmentStatus.CORRECT),
        (QuestionType.TRUE_FALSE, {"correct": True}, True, AssessmentStatus.CORRECT),
        (QuestionType.SHORT_ANSWER, {"accepted_answers": ["Xin chào", "こんにちは"], "case_sensitive": False}, "xin CHÀO", AssessmentStatus.CORRECT),
        (QuestionType.FILL_IN_THE_BLANK, {"blanks": [{"accepted_answers": ["một"]}, {"accepted_answers": ["二"]}]}, ["một", "二"], AssessmentStatus.CORRECT),
        (QuestionType.NUMERICAL, {"correct": 3.14, "tolerance": 0.01}, 3.145, AssessmentStatus.CORRECT),
    ]
    for question_type, specification, answer, expected in cases:
        assert assess_question(question_type, specification, answer, 1).status == expected
    pending = assess_question(QuestionType.ESSAY, {"manual_review": True}, "essay", 2)
    assert pending.status == AssessmentStatus.PENDING
    assert pending.earned_points == 0


def test_type_specific_validation_rejects_malformed_definitions():
    with pytest.raises(ValidationError):
        QuestionCreate(question_type=QuestionType.SINGLE_CHOICE, prompt="x", options=[{"id": "a", "label": "A"}], answer_spec={"correct_option_id": "missing"})
    with pytest.raises(ValidationError):
        QuestionCreate(question_type=QuestionType.NUMERICAL, prompt="x", answer_spec={"correct": float("inf")})
    with pytest.raises(ValidationError):
        QuestionCreate(question_type=QuestionType.ESSAY, prompt="x", answer_spec={})


def test_timed_sessions_expire_and_submission_is_idempotent(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'timed.db'}")
    Base.metadata.create_all(engine)
    now = [datetime(2027, 1, 2, tzinfo=timezone.utc)]
    service = QuizService(clock=lambda: now[0])
    with Session(engine) as db:
        question = service.create_question(db, QuestionCreate(question_type=QuestionType.TRUE_FALSE, prompt="Timed", answer_spec={"correct": True}))
        quiz = service.create_quiz(db, QuizCreate(title="Timed", question_ids=[question.id], time_limit_seconds=10, feedback_policy=FeedbackPolicy.AFTER_SUBMISSION))
        session = service.start_session(db, quiz.id, QuizMode.ASSESSMENT)
        assert session.remaining_seconds == 10
        now[0] += timedelta(seconds=10)
        expired = service.get_session(db, session.id)
        assert expired.state == "EXPIRED"
        first = service.submit(db, session.id)
        second = service.submit(db, session.id)
        assert first == second
        assert first.is_final is True
        assert service.get_session(db, session.id).remaining_seconds is None


def test_pending_assessment_is_provisional_and_not_incorrect(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'pending.db'}")
    Base.metadata.create_all(engine)
    service = QuizService()
    with Session(engine) as db:
        automatic = service.create_question(db, QuestionCreate(question_type=QuestionType.TRUE_FALSE, prompt="Automatic", answer_spec={"correct": True}))
        manual = service.create_question(db, QuestionCreate(question_type=QuestionType.ESSAY, prompt="Manual", answer_spec={"manual_review": True}, max_points=2))
        quiz = service.create_quiz(db, QuizCreate(title="Mixed", question_ids=[automatic.id, manual.id]))
        session = service.start_session(db, quiz.id, QuizMode.ASSESSMENT)
        automatic_row, manual_row = session.questions
        service.save_answer(db, session.id, AnswerRequest(session_question_id=automatic_row.id, answer=True))
        service.save_answer(db, session.id, AnswerRequest(session_question_id=manual_row.id, answer="Needs review"))
        result = service.submit(db, session.id)
        assert result.pending_count == 1
        assert result.incorrect_count == 0
        assert result.is_final is False
        assert result.percentage is None


def test_zero_point_quiz_has_safe_final_result(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'zero.db'}")
    Base.metadata.create_all(engine)
    service = QuizService()
    with Session(engine) as db:
        question = service.create_question(db, QuestionCreate(question_type=QuestionType.TRUE_FALSE, prompt="No points", answer_spec={"correct": True}, max_points=0))
        quiz = service.create_quiz(db, QuizCreate(title="Zero", question_ids=[question.id]))
        session = service.start_session(db, quiz.id, QuizMode.ASSESSMENT)
        result = service.submit(db, session.id)
        assert result.max_points == 0
        assert result.percentage is None
        assert result.is_final is True


def test_randomized_question_and_option_order_stays_stable_in_snapshot(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'randomized.db'}")
    Base.metadata.create_all(engine)
    service = QuizService()
    with Session(engine) as db:
        first = service.create_question(db, QuestionCreate(question_type=QuestionType.SINGLE_CHOICE, prompt="First", options=[{"id": "a", "label": "A"}, {"id": "b", "label": "B"}], answer_spec={"correct_option_id": "a"}))
        second = service.create_question(db, QuestionCreate(question_type=QuestionType.SINGLE_CHOICE, prompt="Second", options=[{"id": "c", "label": "C"}, {"id": "d", "label": "D"}], answer_spec={"correct_option_id": "c"}))
        quiz = service.create_quiz(db, QuizCreate(title="Randomized", question_ids=[first.id, second.id], randomize_questions=True, randomize_options=True))
        session = service.start_session(db, quiz.id, QuizMode.PRACTICE)
        resumed = service.get_session(db, session.id)
        assert [(item.question_id, [option.id for option in item.options]) for item in session.questions] == [(item.question_id, [option.id for option in item.options]) for item in resumed.questions]
        assert {option.id for option in session.questions[0].options} in ({"a", "b"}, {"c", "d"})


def test_assessment_session_hides_answer_key_until_result(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'security.db'}")
    Base.metadata.create_all(engine)
    service = QuizService()
    with Session(engine) as db:
        question = service.create_question(db, QuestionCreate(question_type=QuestionType.SINGLE_CHOICE, prompt="Protected", options=[{"id": "a", "label": "A"}, {"id": "b", "label": "B"}], answer_spec={"correct_option_id": "a"}, explanation="A is correct"))
        quiz = service.create_quiz(db, QuizCreate(title="Protected", question_ids=[question.id], feedback_policy=FeedbackPolicy.AFTER_SUBMISSION))
        session = service.start_session(db, quiz.id, QuizMode.ASSESSMENT)
        payload = session.model_dump()
        assert "answer_spec" not in str(payload)
        assert payload["questions"][0]["feedback_status"] is None
        service.save_answer(db, session.id, AnswerRequest(session_question_id=session.questions[0].id, answer="a"))
        before_submit = service.get_session(db, session.id).model_dump()
        assert before_submit["questions"][0]["feedback_status"] is None
        result = service.submit(db, session.id)
        assert result.items[0].correct_answer == "a"


def test_quiz_engine_persists_snapshot_answers_and_idempotent_results(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'quiz.db'}")
    Base.metadata.create_all(engine)

    def override_db() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    try:
        client = TestClient(app)
        created = client.post("/api/quiz/synthetic")
        assert created.status_code == 200
        quiz_id = created.json()["id"]
        started = client.post(f"/api/quiz/definitions/{quiz_id}/sessions", json={"mode": "PRACTICE"})
        assert started.status_code == 200
        session = started.json()
        assert len(session["questions"]) == 6
        first = session["questions"][0]
        assert "answer_spec" not in first
        answer = client.post(f"/api/quiz/sessions/{session['id']}/answers", json={"session_question_id": first["id"], "answer": "mars"})
        assert answer.status_code == 200
        result = client.post(f"/api/quiz/sessions/{session['id']}/submit")
        assert result.status_code == 200
        assert result.json()["unanswered_count"] == 5
        repeat = client.post(f"/api/quiz/sessions/{session['id']}/submit")
        assert repeat.status_code == 200
        assert repeat.json() == result.json()
        rejected = client.post(f"/api/quiz/sessions/{session['id']}/answers", json={"session_question_id": first["id"], "answer": "venus"})
        assert rejected.status_code == 400
    finally:
        app.dependency_overrides.clear()
