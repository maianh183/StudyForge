"""add document processing tables"""
from alembic import op
import sqlalchemy as sa

revision = "0002_documents"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table("documents"):
        op.create_table(
            "documents",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("original_filename", sa.String(length=255), nullable=False),
            sa.Column("display_name", sa.String(length=255), nullable=False),
            sa.Column("file_type", sa.String(length=16), nullable=False),
            sa.Column("file_size", sa.Integer(), nullable=False),
            sa.Column("file_hash", sa.String(length=64), nullable=False),
            sa.Column("storage_path", sa.String(length=512), nullable=True),
            sa.Column("processing_status", sa.String(length=32), nullable=False),
            sa.Column("extraction_warnings", sa.JSON(), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("file_hash"),
        )
        op.create_index("ix_documents_file_hash", "documents", ["file_hash"], unique=True)
    if not inspector.has_table("document_source_references"):
        op.create_table(
            "document_source_references",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("document_id", sa.String(length=36), nullable=False),
            sa.Column("reference_type", sa.String(length=32), nullable=False),
            sa.Column("reference_data", sa.JSON(), nullable=False),
            sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_document_source_references_document_id", "document_source_references", ["document_id"])
    if not inspector.has_table("document_content_blocks"):
        op.create_table(
            "document_content_blocks",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("document_id", sa.String(length=36), nullable=False),
            sa.Column("block_type", sa.String(length=32), nullable=False),
            sa.Column("content_order", sa.Integer(), nullable=False),
            sa.Column("content", sa.Text(), nullable=True),
            sa.Column("payload", sa.JSON(), nullable=True),
            sa.Column("source_reference_id", sa.String(length=36), nullable=True),
            sa.Column("extraction_warnings", sa.JSON(), nullable=True),
            sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["source_reference_id"], ["document_source_references.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_document_content_blocks_document_id", "document_content_blocks", ["document_id"])


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if inspector.has_table("document_content_blocks"):
        op.drop_index("ix_document_content_blocks_document_id", table_name="document_content_blocks")
        op.drop_table("document_content_blocks")
    if inspector.has_table("document_source_references"):
        op.drop_index("ix_document_source_references_document_id", table_name="document_source_references")
        op.drop_table("document_source_references")
    if inspector.has_table("documents"):
        op.drop_index("ix_documents_file_hash", table_name="documents")
        op.drop_table("documents")
