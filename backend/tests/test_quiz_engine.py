from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import Base, get_db
from app.main import app
from app.quiz.assessment import assess_question
from app.quiz.schemas import AssessmentStatus, QuestionType


def test_assessment_rules_preserve_unicode_and_numeric_safety():
    assert assess_question(QuestionType.SHORT_ANSWER, {"accepted_answers": ["こんにちは"]}, "  こんにちは ", 1).status == AssessmentStatus.CORRECT
    assert assess_question(QuestionType.MULTIPLE_CHOICE, {"correct_option_ids": ["a", "b"]}, ["b", "a"], 1).status == AssessmentStatus.CORRECT
    assert assess_question(QuestionType.NUMERICAL, {"correct": 10, "tolerance": 0.1}, "not-a-number", 1).status == AssessmentStatus.INCORRECT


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
