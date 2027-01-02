import random
from datetime import datetime, timedelta, timezone
from math import ceil
from typing import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AssessmentResult, Question, QuestionAssessmentResult, QuestionOption, Quiz, QuizQuestion, QuizSession, QuizSessionQuestion, UserAnswer
from app.quiz.assessment import assess_question
from app.quiz.schemas import AssessmentItemResponse, AssessmentResultResponse, AnswerRequest, FeedbackPolicy, QuestionCreate, QuestionOptionInput, QuestionResponse, QuestionType, QuizCreate, QuizResponse, QuizSessionQuestionResponse, QuizSessionResponse, QuizMode, SessionState


class QuizServiceError(ValueError):
    pass


class QuizService:
    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    def _now(self) -> datetime:
        current = self.clock()
        return current.astimezone(timezone.utc).replace(tzinfo=None) if current.tzinfo else current

    def question_response(self, question: Question, db: Session) -> QuestionResponse:
        options = db.scalars(select(QuestionOption).where(QuestionOption.question_id == question.id).order_by(QuestionOption.display_order)).all()
        return QuestionResponse(id=question.id, question_type=question.question_type, prompt=question.prompt, options=[QuestionOptionInput(id=o.option_key, label=o.label) for o in options], explanation=question.explanation, max_points=question.max_points, difficulty=question.difficulty, tags=question.tags or [], origin=question.origin, source_reference_id=question.source_reference_id, learning_context=question.learning_context, created_at=question.created_at, updated_at=question.updated_at)

    def create_question(self, db: Session, data: QuestionCreate, *, commit: bool = True) -> QuestionResponse:
        question = Question(question_type=data.question_type.value, prompt=data.prompt, answer_spec=data.answer_spec, explanation=data.explanation, max_points=data.max_points, difficulty=data.difficulty, tags=data.tags, origin=data.origin.value, source_reference_id=data.source_reference_id, learning_context=data.learning_context)
        db.add(question)
        db.flush()
        db.add_all([QuestionOption(question_id=question.id, option_key=option.id, label=option.label, display_order=index) for index, option in enumerate(data.options)])
        db.flush()
        if commit:
            db.commit()
        return self.question_response(question, db)

    def list_questions(self, db: Session, limit: int = 100) -> list[QuestionResponse]:
        return [self.question_response(item, db) for item in db.scalars(select(Question).order_by(Question.created_at.desc()).limit(limit)).all()]

    def create_quiz(self, db: Session, data: QuizCreate, *, commit: bool = True) -> QuizResponse:
        questions = db.scalars(select(Question).where(Question.id.in_(data.question_ids))).all()
        found = {item.id for item in questions}
        if found != set(data.question_ids):
            raise QuizServiceError("One or more question identifiers do not exist")
        quiz = Quiz(title=data.title, description=data.description, question_count=data.question_count or len(data.question_ids), randomize_questions=data.randomize_questions, randomize_options=data.randomize_options, time_limit_seconds=data.time_limit_seconds, feedback_policy=data.feedback_policy.value, scoring_policy=data.scoring_policy)
        db.add(quiz)
        db.flush()
        db.add_all([QuizQuestion(quiz_id=quiz.id, question_id=question_id, position=index) for index, question_id in enumerate(data.question_ids)])
        db.flush()
        if commit:
            db.commit()
        return self.quiz_response(quiz)

    @staticmethod
    def quiz_response(quiz: Quiz) -> QuizResponse:
        return QuizResponse(id=quiz.id, title=quiz.title, description=quiz.description, question_count=quiz.question_count, randomize_questions=quiz.randomize_questions, randomize_options=quiz.randomize_options, time_limit_seconds=quiz.time_limit_seconds, feedback_policy=quiz.feedback_policy, scoring_policy=quiz.scoring_policy or {"type": "EXACT"}, created_at=quiz.created_at)

    def list_quizzes(self, db: Session) -> list[QuizResponse]:
        return [self.quiz_response(quiz) for quiz in db.scalars(select(Quiz).where(Quiz.archived.is_(False)).order_by(Quiz.created_at.desc()).limit(100)).all()]

    def seed_synthetic(self, db: Session) -> QuizResponse:
        existing = db.scalar(select(Quiz).where(Quiz.title == "Synthetic Practice Set"))
        if existing:
            return self.quiz_response(existing)
        definitions = [
            (QuestionType.SINGLE_CHOICE, "Which planet is known as the Red Planet?", [{"id": "mars", "label": "Mars"}, {"id": "venus", "label": "Venus"}], {"correct_option_id": "mars"}),
            (QuestionType.MULTIPLE_CHOICE, "Select the primary colors in this set.", [{"id": "red", "label": "Red"}, {"id": "green", "label": "Green"}, {"id": "blue", "label": "Blue"}], {"correct_option_ids": ["red", "blue"]}),
            (QuestionType.TRUE_FALSE, "Water freezes at 0°C at standard pressure.", [], {"correct": True}),
            (QuestionType.SHORT_ANSWER, "Type the Japanese greeting for hello.", [], {"accepted_answers": ["こんにちは"]}),
            (QuestionType.FILL_IN_THE_BLANK, "Complete: StudyForge turns documents into __ and __.", [], {"blanks": [{"accepted_answers": ["learning"]}, {"accepted_answers": ["practice"]}]}),
            (QuestionType.NUMERICAL, "What is 6 × 7?", [], {"correct": 42, "tolerance": 0}),
        ]
        ids = []
        for question_type, prompt, options, answer_spec in definitions:
            data = QuestionCreate(question_type=question_type, prompt=prompt, options=options, answer_spec=answer_spec, explanation="Synthetic practice feedback", origin="TEMPLATE_GENERATED")
            ids.append(self.create_question(db, data).id)
        return self.create_quiz(db, QuizCreate(title="Synthetic Practice Set", description="Synthetic questions for Phase 3 engine verification.", question_ids=ids, randomize_questions=False, randomize_options=False, feedback_policy=FeedbackPolicy.IMMEDIATE))

    def start_session(self, db: Session, quiz_id: str, mode: QuizMode) -> QuizSessionResponse:
        quiz = db.get(Quiz, quiz_id)
        if not quiz:
            raise QuizServiceError("Quiz not found")
        if quiz.archived:
            raise QuizServiceError("Source changed. Generate a new quiz from the collection.")
        links = db.scalars(select(QuizQuestion).where(QuizQuestion.quiz_id == quiz.id).order_by(QuizQuestion.position)).all()
        questions = {item.id: item for item in db.scalars(select(Question).where(Question.id.in_([link.question_id for link in links]))).all()}
        ordered = [questions[link.question_id] for link in links]
        started_at = self._now()
        session = QuizSession(quiz_id=quiz.id, mode=mode.value, state=SessionState.IN_PROGRESS.value, feedback_policy=FeedbackPolicy.IMMEDIATE.value if mode == QuizMode.PRACTICE and quiz.feedback_policy == FeedbackPolicy.IMMEDIATE else FeedbackPolicy.AFTER_SUBMISSION.value, started_at=started_at, deadline_at=started_at + timedelta(seconds=quiz.time_limit_seconds) if quiz.time_limit_seconds else None)
        db.add(session)
        db.flush()
        rng = random.Random(session.id)
        if quiz.randomize_questions:
            rng.shuffle(ordered)
        for position, question in enumerate(ordered[: quiz.question_count]):
            options = db.scalars(select(QuestionOption).where(QuestionOption.question_id == question.id).order_by(QuestionOption.display_order)).all()
            snapshot_options = [{"id": option.option_key, "label": option.label} for option in options]
            if quiz.randomize_options:
                rng.shuffle(snapshot_options)
            snapshot = {"learning_context": question.learning_context, "question_type": question.question_type, "prompt": question.prompt, "options": snapshot_options, "answer_spec": question.answer_spec, "explanation": question.explanation, "max_points": question.max_points, "origin": question.origin, "source_reference_id": question.source_reference_id}
            db.add(QuizSessionQuestion(session_id=session.id, question_id=question.id, position=position, snapshot=snapshot, max_points=question.max_points))
        db.commit()
        db.refresh(session)
        return self.session_response(db, session)

    def _expired(self, session: QuizSession) -> bool:
        return session.deadline_at is not None and self._now() >= session.deadline_at

    def get_session(self, db: Session, session_id: str) -> QuizSessionResponse:
        session = db.get(QuizSession, session_id)
        if not session:
            raise QuizServiceError("Session not found")
        self._enforce_deadline(db, session)
        return self.session_response(db, session)

    def _enforce_deadline(self, db: Session, session: QuizSession) -> None:
        if session.state == SessionState.IN_PROGRESS.value and self._expired(session):
            self._finalize(db, session, SessionState.EXPIRED.value)

    def session_response(self, db: Session, session: QuizSession, disclose: bool = False) -> QuizSessionResponse:
        rows = db.scalars(select(QuizSessionQuestion).where(QuizSessionQuestion.session_id == session.id).order_by(QuizSessionQuestion.position)).all()
        answers = {item.session_question_id: item.answer for item in db.scalars(select(UserAnswer).where(UserAnswer.session_question_id.in_([row.id for row in rows]))).all()}
        items = []
        for row in rows:
            snap = row.snapshot
            feedback_status = None
            feedback_correct = None
            feedback_explanation = None
            if session.feedback_policy == FeedbackPolicy.IMMEDIATE.value and row.id in answers:
                feedback = assess_question(snap["question_type"], snap["answer_spec"], answers[row.id], row.max_points, snap.get("explanation"))
                feedback_status = feedback.status
                feedback_correct = feedback.correct_answer
                feedback_explanation = feedback.explanation
            items.append(QuizSessionQuestionResponse(id=row.id, position=row.position, question_id=row.question_id, question_type=snap["question_type"], prompt=snap["prompt"], options=snap.get("options", []), answer=answers.get(row.id), max_points=row.max_points, feedback_status=feedback_status, feedback_correct_answer=feedback_correct, feedback_explanation=feedback_explanation))
        remaining = None
        if session.deadline_at is not None and session.state == SessionState.IN_PROGRESS.value:
            remaining = max(0, ceil((session.deadline_at - self._now()).total_seconds()))
        return QuizSessionResponse(id=session.id, quiz_id=session.quiz_id, mode=session.mode, state=session.state, feedback_policy=session.feedback_policy, questions=items, started_at=session.started_at, deadline_at=session.deadline_at, remaining_seconds=remaining, submitted_at=session.submitted_at)

    def save_answer(self, db: Session, session_id: str, data: AnswerRequest) -> QuizSessionResponse:
        session = db.get(QuizSession, session_id)
        if not session:
            raise QuizServiceError("Session not found")
        self._enforce_deadline(db, session)
        if session.state != SessionState.IN_PROGRESS.value:
            raise QuizServiceError("Answers cannot be changed after submission")
        row = db.get(QuizSessionQuestion, data.session_question_id)
        if not row or row.session_id != session.id:
            raise QuizServiceError("Session question not found")
        if data.answer is not None:
            if row.snapshot["question_type"] == "SHORT_ANSWER" and (not isinstance(data.answer, str) or len(data.answer) > 10000):
                raise QuizServiceError("Expected a short text answer")
            if row.snapshot["question_type"] == "SINGLE_CHOICE" and data.answer not in [o["id"] for o in row.snapshot["options"]]:
                raise QuizServiceError("Invalid option")
        current = db.scalar(select(UserAnswer).where(UserAnswer.session_question_id == row.id))
        if current:
            current.answer = data.answer
        else:
            db.add(UserAnswer(session_question_id=row.id, answer=data.answer))
        db.commit()
        return self.session_response(db, session)

    def submit(self, db: Session, session_id: str) -> AssessmentResultResponse:
        session = db.get(QuizSession, session_id)
        if not session:
            raise QuizServiceError("Session not found")
        self._enforce_deadline(db, session)
        existing = db.scalar(select(AssessmentResult).where(AssessmentResult.session_id == session.id))
        if existing:
            return self.result_response(db, session, existing)
        return self._finalize(db, session, SessionState.COMPLETED.value)

    def _finalize(self, db: Session, session: QuizSession, target_state: str) -> AssessmentResultResponse:
        existing = db.scalar(select(AssessmentResult).where(AssessmentResult.session_id == session.id))
        if existing:
            session.state = target_state
            db.commit()
            return self.result_response(db, session, existing)
        rows = db.scalars(select(QuizSessionQuestion).where(QuizSessionQuestion.session_id == session.id).order_by(QuizSessionQuestion.position)).all()
        answers = {item.session_question_id: item.answer for item in db.scalars(select(UserAnswer).where(UserAnswer.session_question_id.in_([row.id for row in rows]))).all()}
        results = [assess_question(row.snapshot["question_type"], row.snapshot["answer_spec"], answers.get(row.id), row.max_points, row.snapshot.get("explanation")) for row in rows]
        earned = sum(item.earned_points for item in results)
        maximum = sum(item.max_points for item in results)
        pending_count = sum(item.status.value == "PENDING" for item in results)
        summary = AssessmentResult(session_id=session.id, earned_points=earned, max_points=maximum, percentage=(earned / maximum * 100 if maximum and pending_count == 0 else None), correct_count=sum(item.status.value == "CORRECT" for item in results), incorrect_count=sum(item.status.value == "INCORRECT" for item in results), unanswered_count=sum(item.status.value == "UNANSWERED" for item in results), pending_count=pending_count, is_final=pending_count == 0)
        db.add(summary)
        db.flush()
        for row, item in zip(rows, results):
            db.add(QuestionAssessmentResult(assessment_result_id=summary.id, session_question_id=row.id, status=item.status.value, earned_points=item.earned_points, max_points=item.max_points, answer=item.answer, correct_answer=item.correct_answer, explanation=item.explanation))
        session.state = target_state
        session.submitted_at = self._now()
        db.commit()
        return self.result_response(db, session, summary)

    def result_response(self, db: Session, session: QuizSession, summary: AssessmentResult) -> AssessmentResultResponse:
        rows = db.execute(
            select(QuestionAssessmentResult, QuizSessionQuestion.snapshot)
            .join(QuizSessionQuestion, QuizSessionQuestion.id == QuestionAssessmentResult.session_question_id)
            .where(QuestionAssessmentResult.assessment_result_id == summary.id)
            .order_by(QuizSessionQuestion.position)
        )
        items = [
            AssessmentItemResponse(
                session_question_id=item.session_question_id, status=item.status,
                earned_points=item.earned_points, max_points=item.max_points,
                answer=item.answer, correct_answer=item.correct_answer, explanation=item.explanation,
                source=(snapshot.get("learning_context") or {}).get("source")
                if isinstance((snapshot.get("learning_context") or {}).get("source"),dict) else None,
            )
            for item, snapshot in rows
        ]
        return AssessmentResultResponse(session_id=session.id, earned_points=summary.earned_points, max_points=summary.max_points, percentage=summary.percentage, correct_count=summary.correct_count, incorrect_count=summary.incorrect_count, unanswered_count=summary.unanswered_count, pending_count=summary.pending_count, is_final=summary.is_final, score_status="FINAL" if summary.is_final else "PENDING_REVIEW", items=items)

    def results(self, db: Session, session_id: str) -> AssessmentResultResponse:
        session = db.get(QuizSession, session_id)
        if session:
            self._enforce_deadline(db, session)
        summary = db.scalar(select(AssessmentResult).where(AssessmentResult.session_id == session_id)) if session else None
        if not session or not summary:
            raise QuizServiceError("Assessment results are not available")
        return self.result_response(db, session, summary)

    def retake(self, db: Session, session_id: str) -> QuizSessionResponse:
        session = db.get(QuizSession, session_id)
        if not session:
            raise QuizServiceError("Session not found")
        return self.start_session(db, session.quiz_id, QuizMode(session.mode))
