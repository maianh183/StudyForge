"""add shared quiz engine tables"""
from alembic import op
import sqlalchemy as sa

revision = "0003_quiz"
down_revision = "0002_documents"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    # The foundation migration tests intentionally create all ORM tables first.
    # Treat an existing quiz schema as already applied so upgrades remain safe.
    if inspector.has_table("questions"):
        return
    op.create_table("questions", sa.Column("id", sa.String(36), primary_key=True), sa.Column("question_type", sa.String(32), nullable=False), sa.Column("prompt", sa.Text(), nullable=False), sa.Column("answer_spec", sa.JSON(), nullable=False), sa.Column("explanation", sa.Text()), sa.Column("max_points", sa.Float(), nullable=False), sa.Column("difficulty", sa.String(32)), sa.Column("tags", sa.JSON(), nullable=False), sa.Column("origin", sa.String(32), nullable=False), sa.Column("source_reference_id", sa.String(36)), sa.Column("learning_context", sa.JSON()), sa.Column("created_at", sa.DateTime(), nullable=False), sa.Column("updated_at", sa.DateTime(), nullable=False))
    op.create_index("ix_questions_question_type", "questions", ["question_type"])
    op.create_table("question_options", sa.Column("id", sa.String(36), primary_key=True), sa.Column("question_id", sa.String(36), sa.ForeignKey("questions.id", ondelete="CASCADE"), nullable=False), sa.Column("option_key", sa.String(64), nullable=False), sa.Column("label", sa.Text(), nullable=False), sa.Column("display_order", sa.Integer(), nullable=False), sa.UniqueConstraint("question_id", "option_key", name="uq_question_option_key"))
    op.create_index("ix_question_options_question_id", "question_options", ["question_id"])
    op.create_table("quizzes", sa.Column("id", sa.String(36), primary_key=True), sa.Column("title", sa.String(255), nullable=False), sa.Column("description", sa.Text()), sa.Column("question_count", sa.Integer(), nullable=False), sa.Column("randomize_questions", sa.Boolean(), nullable=False), sa.Column("randomize_options", sa.Boolean(), nullable=False), sa.Column("time_limit_seconds", sa.Integer()), sa.Column("feedback_policy", sa.String(32), nullable=False), sa.Column("scoring_policy", sa.JSON(), nullable=False), sa.Column("created_at", sa.DateTime(), nullable=False))
    op.create_table("quiz_questions", sa.Column("id", sa.String(36), primary_key=True), sa.Column("quiz_id", sa.String(36), sa.ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False), sa.Column("question_id", sa.String(36), sa.ForeignKey("questions.id", ondelete="RESTRICT"), nullable=False), sa.Column("position", sa.Integer(), nullable=False), sa.UniqueConstraint("quiz_id", "question_id", name="uq_quiz_question"))
    op.create_index("ix_quiz_questions_quiz_id", "quiz_questions", ["quiz_id"])
    op.create_index("ix_quiz_questions_question_id", "quiz_questions", ["question_id"])
    op.create_table("quiz_sessions", sa.Column("id", sa.String(36), primary_key=True), sa.Column("quiz_id", sa.String(36), sa.ForeignKey("quizzes.id", ondelete="RESTRICT"), nullable=False), sa.Column("mode", sa.String(32), nullable=False), sa.Column("state", sa.String(32), nullable=False), sa.Column("feedback_policy", sa.String(32), nullable=False), sa.Column("started_at", sa.DateTime(), nullable=False), sa.Column("submitted_at", sa.DateTime()))
    op.create_index("ix_quiz_sessions_quiz_id", "quiz_sessions", ["quiz_id"])
    op.create_index("ix_quiz_sessions_state", "quiz_sessions", ["state"])
    op.create_table("quiz_session_questions", sa.Column("id", sa.String(36), primary_key=True), sa.Column("session_id", sa.String(36), sa.ForeignKey("quiz_sessions.id", ondelete="CASCADE"), nullable=False), sa.Column("question_id", sa.String(36), sa.ForeignKey("questions.id", ondelete="RESTRICT"), nullable=False), sa.Column("position", sa.Integer(), nullable=False), sa.Column("snapshot", sa.JSON(), nullable=False), sa.Column("max_points", sa.Float(), nullable=False), sa.UniqueConstraint("session_id", "position", name="uq_session_question_position"))
    op.create_index("ix_quiz_session_questions_session_id", "quiz_session_questions", ["session_id"])
    op.create_table("user_answers", sa.Column("id", sa.String(36), primary_key=True), sa.Column("session_question_id", sa.String(36), sa.ForeignKey("quiz_session_questions.id", ondelete="CASCADE"), nullable=False, unique=True), sa.Column("answer", sa.JSON()), sa.Column("updated_at", sa.DateTime(), nullable=False))
    op.create_table("assessment_results", sa.Column("id", sa.String(36), primary_key=True), sa.Column("session_id", sa.String(36), sa.ForeignKey("quiz_sessions.id", ondelete="CASCADE"), nullable=False, unique=True), sa.Column("earned_points", sa.Float(), nullable=False), sa.Column("max_points", sa.Float(), nullable=False), sa.Column("percentage", sa.Float()), sa.Column("correct_count", sa.Integer(), nullable=False), sa.Column("incorrect_count", sa.Integer(), nullable=False), sa.Column("unanswered_count", sa.Integer(), nullable=False), sa.Column("pending_count", sa.Integer(), nullable=False), sa.Column("created_at", sa.DateTime(), nullable=False))
    op.create_table("question_assessment_results", sa.Column("id", sa.String(36), primary_key=True), sa.Column("assessment_result_id", sa.String(36), sa.ForeignKey("assessment_results.id", ondelete="CASCADE"), nullable=False), sa.Column("session_question_id", sa.String(36), sa.ForeignKey("quiz_session_questions.id", ondelete="RESTRICT"), nullable=False), sa.Column("status", sa.String(32), nullable=False), sa.Column("earned_points", sa.Float(), nullable=False), sa.Column("max_points", sa.Float(), nullable=False), sa.Column("answer", sa.JSON()), sa.Column("correct_answer", sa.JSON()), sa.Column("explanation", sa.Text()))
    op.create_index("ix_question_assessment_results_assessment_result_id", "question_assessment_results", ["assessment_result_id"])


def downgrade() -> None:
    op.drop_table("question_assessment_results")
    op.drop_table("assessment_results")
    op.drop_table("user_answers")
    op.drop_index("ix_quiz_session_questions_session_id", table_name="quiz_session_questions")
    op.drop_table("quiz_session_questions")
    op.drop_index("ix_quiz_sessions_state", table_name="quiz_sessions")
    op.drop_index("ix_quiz_sessions_quiz_id", table_name="quiz_sessions")
    op.drop_table("quiz_sessions")
    op.drop_index("ix_quiz_questions_question_id", table_name="quiz_questions")
    op.drop_index("ix_quiz_questions_quiz_id", table_name="quiz_questions")
    op.drop_table("quiz_questions")
    op.drop_table("quizzes")
    op.drop_index("ix_question_options_question_id", table_name="question_options")
    op.drop_table("question_options")
    op.drop_index("ix_questions_question_type", table_name="questions")
    op.drop_table("questions")
