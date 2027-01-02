from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class GenerationJob(Base):
    __tablename__ = "generation_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    task_category: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING")
    provider: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    fingerprint:Mapped[str|None]=mapped_column(String(64))
    model:Mapped[str|None]=mapped_column(String(128))
    stage:Mapped[str|None]=mapped_column(String(64))
    related:Mapped[dict|None]=mapped_column(JSON)
    output:Mapped[dict|None]=mapped_column(JSON)
    completed_at:Mapped[datetime|None]
    input_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[str] = mapped_column(String(16), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    storage_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    processing_status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING")
    extraction_warnings: Mapped[list | None] = mapped_column(JSON, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)


class DocumentSourceReference(Base):
    __tablename__ = "document_source_references"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    reference_type: Mapped[str] = mapped_column(String(32), nullable=False)
    reference_data: Mapped[dict] = mapped_column(JSON, nullable=False)


class DocumentContentBlock(Base):
    __tablename__ = "document_content_blocks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    block_type: Mapped[str] = mapped_column(String(32), nullable=False)
    content_order: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    source_reference_id: Mapped[str | None] = mapped_column(ForeignKey("document_source_references.id", ondelete="SET NULL"), nullable=True)
    extraction_warnings: Mapped[list | None] = mapped_column(JSON, nullable=True)


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    question_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    answer_spec: Mapped[dict] = mapped_column(JSON, nullable=False)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    max_points: Mapped[float] = mapped_column(Float, nullable=False, default=1)
    difficulty: Mapped[str | None] = mapped_column(String(32), nullable=True)
    tags: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    origin: Mapped[str] = mapped_column(String(32), nullable=False)
    source_reference_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    learning_context: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)


class QuestionOption(Base):
    __tablename__ = "question_options"
    __table_args__ = (UniqueConstraint("question_id", "option_key", name="uq_question_option_key"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    question_id: Mapped[str] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True)
    option_key: Mapped[str] = mapped_column(String(64), nullable=False)
    label: Mapped[str] = mapped_column(Text, nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class Quiz(Base):
    __tablename__ = "quizzes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    question_count: Mapped[int] = mapped_column(Integer, nullable=False)
    randomize_questions: Mapped[bool] = mapped_column(nullable=False, default=False)
    randomize_options: Mapped[bool] = mapped_column(nullable=False, default=False)
    time_limit_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    feedback_policy: Mapped[str] = mapped_column(String(32), nullable=False, default="AFTER_SUBMISSION")
    archived: Mapped[bool] = mapped_column(default=False, server_default="0")
    scoring_policy: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"
    __table_args__ = (UniqueConstraint("quiz_id", "question_id", name="uq_quiz_question"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    quiz_id: Mapped[str] = mapped_column(ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id: Mapped[str] = mapped_column(ForeignKey("questions.id", ondelete="RESTRICT"), nullable=False, index=True)
    position: Mapped[int] = mapped_column(Integer, nullable=False)


class QuizSession(Base):
    __tablename__ = "quiz_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    quiz_id: Mapped[str] = mapped_column(ForeignKey("quizzes.id", ondelete="RESTRICT"), nullable=False, index=True)
    mode: Mapped[str] = mapped_column(String(32), nullable=False)
    state: Mapped[str] = mapped_column(String(32), nullable=False, default="CREATED", index=True)
    feedback_policy: Mapped[str] = mapped_column(String(32), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    deadline_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class QuizSessionQuestion(Base):
    __tablename__ = "quiz_session_questions"
    __table_args__ = (UniqueConstraint("session_id", "position", name="uq_session_question_position"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    session_id: Mapped[str] = mapped_column(ForeignKey("quiz_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id: Mapped[str] = mapped_column(ForeignKey("questions.id", ondelete="RESTRICT"), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[dict] = mapped_column(JSON, nullable=False)
    max_points: Mapped[float] = mapped_column(Float, nullable=False)


class UserAnswer(Base):
    __tablename__ = "user_answers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    session_question_id: Mapped[str] = mapped_column(ForeignKey("quiz_session_questions.id", ondelete="CASCADE"), nullable=False, unique=True)
    answer: Mapped[object | None] = mapped_column(JSON, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)


class AssessmentResult(Base):
    __tablename__ = "assessment_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    session_id: Mapped[str] = mapped_column(ForeignKey("quiz_sessions.id", ondelete="CASCADE"), nullable=False, unique=True)
    earned_points: Mapped[float] = mapped_column(Float, nullable=False)
    max_points: Mapped[float] = mapped_column(Float, nullable=False)
    percentage: Mapped[float | None] = mapped_column(Float, nullable=True)
    correct_count: Mapped[int] = mapped_column(Integer, nullable=False)
    incorrect_count: Mapped[int] = mapped_column(Integer, nullable=False)
    unanswered_count: Mapped[int] = mapped_column(Integer, nullable=False)
    pending_count: Mapped[int] = mapped_column(Integer, nullable=False)
    is_final: Mapped[bool] = mapped_column(nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)


class QuestionAssessmentResult(Base):
    __tablename__ = "question_assessment_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    assessment_result_id: Mapped[str] = mapped_column(ForeignKey("assessment_results.id", ondelete="CASCADE"), nullable=False, index=True)
    session_question_id: Mapped[str] = mapped_column(ForeignKey("quiz_session_questions.id", ondelete="RESTRICT"), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    earned_points: Mapped[float] = mapped_column(Float, nullable=False)
    max_points: Mapped[float] = mapped_column(Float, nullable=False)
    answer: Mapped[object | None] = mapped_column(JSON, nullable=True)
    correct_answer: Mapped[object | None] = mapped_column(JSON, nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)


class VocabularyBase:
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    data: Mapped[dict] = mapped_column(JSON)
    source: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class VocabularyCollection(VocabularyBase, Base):
    __tablename__ = "vocabulary_collections"


class VocabularyEntry(VocabularyBase, Base):
    __tablename__ = "vocabulary_entries"
    collection_id: Mapped[str] = mapped_column(ForeignKey("vocabulary_collections.id"), index=True)
    revision: Mapped[int] = mapped_column(default=1)


class VocabularyQuestionLink(Base):
    __tablename__ = "vocabulary_questions"
    fingerprint: Mapped[str] = mapped_column(String(64), primary_key=True)
    question_id: Mapped[str] = mapped_column(ForeignKey("questions.id"), unique=True)
    # Immutable provenance survives source deletion.
    entry_id: Mapped[str] = mapped_column(String(36), index=True)
    revision: Mapped[int]
    direction: Mapped[str] = mapped_column(String(32))


class VocabularyQuiz(Base):
    __tablename__ = "vocabulary_quizzes"
    quiz_id: Mapped[str] = mapped_column(ForeignKey("quizzes.id"), primary_key=True)
    collection_id: Mapped[str] = mapped_column(String(36), index=True)
    fingerprint: Mapped[str] = mapped_column(String(64), unique=True)

class AIPolicy(Base):
    __tablename__="ai_policy"
    id:Mapped[int]=mapped_column(primary_key=True)
    data:Mapped[dict]=mapped_column(JSON)


class Usage(Base):
    __tablename__="generation_usage"
    id:Mapped[int]=mapped_column(primary_key=True)
    job_id:Mapped[str]=mapped_column(ForeignKey("generation_jobs.id"))
    data:Mapped[dict]=mapped_column(JSON)
    reserved:Mapped[float]=mapped_column(Float)
    external:Mapped[bool]
    created_at:Mapped[datetime]=mapped_column(default=lambda:datetime.now(timezone.utc))

class Course(Base):
    """Chapters and lessons are ordered, identified members of this aggregate."""
    __tablename__="courses"
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid4()))
    title:Mapped[str]=mapped_column(String(200))
    data:Mapped[dict]=mapped_column(JSON)
    version:Mapped[int]=mapped_column(Integer,nullable=False)
    __mapper_args__={"version_id_col":version}
    created_at:Mapped[datetime]=mapped_column(default=lambda:datetime.now(timezone.utc))
    updated_at:Mapped[datetime]=mapped_column(default=lambda:datetime.now(timezone.utc),onupdate=lambda:datetime.now(timezone.utc))


class CourseSource(Base):
    __tablename__="course_sources"
    course_id:Mapped[str]=mapped_column(ForeignKey("courses.id"),primary_key=True)
    document_id:Mapped[str]=mapped_column(ForeignKey("documents.id"),primary_key=True)

class GradeRevision(Base):
    __tablename__="grade_revisions"
    id:Mapped[int]=mapped_column(primary_key=True)
    outcome:Mapped[str]=mapped_column(ForeignKey("question_assessment_results.id"))
    data:Mapped[dict]=mapped_column(JSON)
    created_at:Mapped[datetime]=mapped_column(default=lambda:datetime.now(timezone.utc))
