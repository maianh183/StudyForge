"""add quiz deadlines and provisional result status"""
from alembic import op
import sqlalchemy as sa

revision = "0004_quiz_acceptance"
down_revision = "0003_quiz"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    session_columns = {column["name"] for column in inspector.get_columns("quiz_sessions")}
    if "deadline_at" not in session_columns:
        op.add_column("quiz_sessions", sa.Column("deadline_at", sa.DateTime(), nullable=True))
    result_columns = {column["name"] for column in inspector.get_columns("assessment_results")}
    if "is_final" not in result_columns:
        op.add_column("assessment_results", sa.Column("is_final", sa.Boolean(), nullable=False, server_default=sa.true()))


def downgrade() -> None:
    op.drop_column("assessment_results", "is_final")
    op.drop_column("quiz_sessions", "deadline_at")
