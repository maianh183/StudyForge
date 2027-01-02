import sqlalchemy as sa
from alembic import op

revision = "0006_generation"
down_revision = "0005_vocabulary"


def upgrade():
    check = sa.inspect(op.get_bind())
    cols = {c["name"] for c in check.get_columns("generation_jobs")}
    for name, t in (
        ("fingerprint", sa.String(64)),
        ("model", sa.String(128)),
        ("stage", sa.String(64)),
        ("related", sa.JSON()),
        ("output", sa.JSON()),
        ("completed_at", sa.DateTime()),
    ):
        if name not in cols:
            op.add_column("generation_jobs", sa.Column(name, t))
    if not check.has_table("ai_policy"):
        op.create_table("ai_policy", sa.Column("id", sa.Integer, primary_key=True), sa.Column("data", sa.JSON, nullable=False))
    if not check.has_table("generation_usage"):
        op.create_table(
            "generation_usage",
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column("job_id", sa.String(36), sa.ForeignKey("generation_jobs.id"), nullable=False),
            sa.Column("data", sa.JSON, nullable=False),
            sa.Column("reserved", sa.Float, nullable=False),
            sa.Column("external", sa.Boolean, nullable=False),
            sa.Column("created_at", sa.DateTime, nullable=False),
        )


def downgrade():
    op.drop_table("generation_usage")
    op.drop_table("ai_policy")
    for col in ("fingerprint", "model", "stage", "related", "output", "completed_at"):
        op.drop_column("generation_jobs", col)
