"""Vocabulary provenance, reusable templates and definition retirement."""

import sqlalchemy as sa
from alembic import op

revision = "0005_vocabulary"
down_revision = "0004_quiz_acceptance"
branch_labels = depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())
    if "archived" not in {c["name"] for c in inspector.get_columns("quizzes")}:
        op.add_column("quizzes", sa.Column("archived", sa.Boolean(), nullable=False, server_default=sa.false()))
    for name in ("vocabulary_collections", "vocabulary_entries"):
        if inspector.has_table(name):
            continue
        columns = [
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("data", sa.JSON(), nullable=False),
            sa.Column("source", sa.JSON()),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        ]
        if name == "vocabulary_entries":
            columns.extend(
                [
                    sa.Column(
                        "collection_id",
                        sa.String(36),
                        sa.ForeignKey("vocabulary_collections.id"),
                        nullable=False,
                        index=True,
                    ),
                    sa.Column("revision", sa.Integer(), nullable=False),
                ]
            )
        op.create_table(name, *columns)
    if not inspector.has_table("vocabulary_questions"):
        op.create_table(
            "vocabulary_questions",
            sa.Column("fingerprint", sa.String(64), primary_key=True),
            sa.Column("question_id", sa.String(36), sa.ForeignKey("questions.id"), unique=True, nullable=False),
            sa.Column("entry_id", sa.String(36), nullable=False, index=True),
            sa.Column("revision", sa.Integer(), nullable=False),
            sa.Column("direction", sa.String(32), nullable=False),
        )
    if not inspector.has_table("vocabulary_quizzes"):
        op.create_table(
            "vocabulary_quizzes",
            sa.Column("quiz_id", sa.String(36), sa.ForeignKey("quizzes.id"), primary_key=True),
            sa.Column("collection_id", sa.String(36), nullable=False, index=True),
            sa.Column("fingerprint", sa.String(64), nullable=False, unique=True),
        )


def downgrade():
    for table in ("vocabulary_quizzes", "vocabulary_questions", "vocabulary_entries", "vocabulary_collections"):
        op.drop_table(table)
    op.drop_column("quizzes", "archived")
