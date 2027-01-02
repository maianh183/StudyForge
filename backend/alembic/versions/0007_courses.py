from alembic import op
import sqlalchemy as sa

revision = "0007_courses"
down_revision = "0006_generation"


def upgrade():
    check = sa.inspect(op.get_bind())
    if not check.has_table("courses"):
        op.create_table(
            "courses",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("title", sa.String(200), nullable=False),
            sa.Column("data", sa.JSON, nullable=False),
            sa.Column("version", sa.Integer, nullable=False),
            sa.Column("created_at", sa.DateTime, nullable=False),
            sa.Column("updated_at", sa.DateTime, nullable=False),
        )
    if not check.has_table("course_sources"):
        op.create_table(
            "course_sources",
            sa.Column("course_id", sa.String(36), sa.ForeignKey("courses.id"), primary_key=True),
            sa.Column("document_id", sa.String(36), sa.ForeignKey("documents.id"), primary_key=True),
        )


def downgrade():
    op.drop_table("course_sources")
    op.drop_table("courses")
