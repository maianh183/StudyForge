import sqlalchemy as sa
from alembic import op

revision = "0008_reviews"
down_revision = "0007_courses"


def upgrade():
    if not sa.inspect(op.get_bind()).has_table("grade_revisions"):
        op.create_table(
            "grade_revisions",
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column("outcome", sa.String(36), sa.ForeignKey("question_assessment_results.id"), nullable=False),
            sa.Column("data", sa.JSON, nullable=False),
            sa.Column("created_at", sa.DateTime, nullable=False),
        )


def downgrade():
    op.drop_table("grade_revisions")
