from __future__ import annotations

import hashlib
import uuid
import zipfile
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.documents.registry import ParserRegistry
from app.documents.schemas import DocumentResponse, ProcessingStatus
from app.models import Document, DocumentContentBlock, DocumentSourceReference


ALLOWED_FORMATS = {"pdf", "docx", "txt", "xlsx", "csv", "pptx"}
OFFICE_FORMATS = {"docx", "xlsx", "pptx"}


class DocumentValidationError(ValueError):
    pass


class DocumentService:
    def __init__(self, settings: Settings | None = None, registry: ParserRegistry | None = None):
        self.settings = settings or get_settings()
        self.registry = registry or ParserRegistry()
        self.storage_root = Path(self.settings.storage_dir).resolve()
        self.storage_root.mkdir(parents=True, exist_ok=True)

    def _validate_name(self, filename: str) -> tuple[str, str]:
        safe_name = Path(filename).name
        if not filename or safe_name != filename or filename in {".", ".."}:
            raise DocumentValidationError("Filename contains an unsafe path")
        extension = Path(safe_name).suffix.lower().lstrip(".")
        if extension not in ALLOWED_FORMATS:
            raise DocumentValidationError(f"Unsupported file format: {extension or 'unknown'}")
        return safe_name, extension

    def _validate_content(self, extension: str, data: bytes) -> None:
        max_bytes = self.settings.max_upload_size_mb * 1024 * 1024
        if len(data) > max_bytes:
            raise DocumentValidationError(f"File exceeds the {self.settings.max_upload_size_mb} MB upload limit")
        if extension == "pdf" and not data.startswith(b"%PDF"):
            raise DocumentValidationError("PDF content signature is invalid")
        if extension in OFFICE_FORMATS:
            if not data.startswith(b"PK"):
                raise DocumentValidationError("Office document content signature is invalid")
            try:
                with zipfile.ZipFile(__import__("io").BytesIO(data)) as archive:
                    total_uncompressed = sum(max(0, entry.file_size) for entry in archive.infolist())
                    if total_uncompressed > self.settings.max_archive_size_mb * 1024 * 1024:
                        raise DocumentValidationError("Document archive expands beyond the configured limit")
                    for entry in archive.infolist():
                        normalized = Path(entry.filename)
                        if normalized.is_absolute() or ".." in normalized.parts:
                            raise DocumentValidationError("Document archive contains an unsafe path")
            except zipfile.BadZipFile as exc:
                raise DocumentValidationError("Document archive is malformed") from exc

    def _stored_path(self, relative_path: str) -> Path:
        candidate = (self.storage_root / relative_path).resolve()
        if self.storage_root not in candidate.parents:
            raise DocumentValidationError("Stored path is outside the document storage directory")
        return candidate

    def _response(self, document: Document) -> DocumentResponse:
        return DocumentResponse(id=document.id, original_filename=document.original_filename, display_name=document.display_name, file_type=document.file_type, file_size=document.file_size, file_hash=document.file_hash, processing_status=document.processing_status, extraction_warnings=document.extraction_warnings or [], error_message=document.error_message, created_at=document.created_at, updated_at=document.updated_at)

    def create_from_bytes(self, session: Session, filename: str, data: bytes, display_name: str | None = None) -> tuple[Document, bool]:
        safe_name, extension = self._validate_name(filename)
        self._validate_content(extension, data)
        file_hash = hashlib.sha256(data).hexdigest()
        duplicate = session.scalar(select(Document).where(Document.file_hash == file_hash))
        if duplicate:
            return duplicate, True
        document = Document(original_filename=safe_name, display_name=display_name or Path(safe_name).stem, file_type=extension, file_size=len(data), file_hash=file_hash, processing_status=ProcessingStatus.PENDING)
        relative_path = f"{uuid.uuid4().hex}.{extension}"
        target = self._stored_path(relative_path)
        target.write_bytes(data)
        document.storage_path = relative_path
        session.add(document)
        session.commit()
        session.refresh(document)
        self.process(session, document)
        return document, False

    def process(self, session: Session, document: Document) -> Document:
        document.processing_status = ProcessingStatus.PROCESSING
        document.error_message = None
        session.commit()
        try:
            if not document.storage_path:
                raise DocumentValidationError("Document has no stored file")
            parsed = self.registry.get(document.file_type).parse(self._stored_path(document.storage_path), document_id=document.id)
            session.execute(delete(DocumentContentBlock).where(DocumentContentBlock.document_id == document.id))
            session.execute(delete(DocumentSourceReference).where(DocumentSourceReference.document_id == document.id))
            for order, block in enumerate(parsed.blocks):
                source_id = None
                if block.source_reference:
                    source = DocumentSourceReference(document_id=document.id, reference_type=block.source_reference.reference_type, reference_data=block.source_reference.reference_data)
                    session.add(source)
                    session.flush()
                    source_id = source.id
                session.add(DocumentContentBlock(document_id=document.id, block_type=block.block_type, content_order=order, content=block.content, payload=block.payload, source_reference_id=source_id, extraction_warnings=block.warnings or None))
            document.extraction_warnings = parsed.warnings
            document.processing_status = ProcessingStatus.COMPLETED_WITH_WARNINGS if parsed.warnings or any(block.warnings for block in parsed.blocks) else ProcessingStatus.COMPLETED
            session.commit()
        except Exception as exc:
            session.rollback()
            document = session.get(Document, document.id)
            if document:
                document.processing_status = ProcessingStatus.FAILED
                document.error_message = str(exc)[:1000]
                session.commit()
        session.refresh(document)
        return document

    def retry(self, session: Session, document: Document) -> Document:
        if document.processing_status != ProcessingStatus.FAILED:
            raise DocumentValidationError("Only failed documents can be retried")
        return self.process(session, document)

    def delete(self, session: Session, document: Document) -> None:
        stored_path = self._stored_path(document.storage_path) if document.storage_path else None
        session.execute(delete(DocumentContentBlock).where(DocumentContentBlock.document_id == document.id))
        session.execute(delete(DocumentSourceReference).where(DocumentSourceReference.document_id == document.id))
        session.delete(document)
        session.commit()
        if stored_path and stored_path.exists():
            stored_path.unlink()

    def content(self, session: Session, document: Document) -> list[dict]:
        blocks = session.scalars(select(DocumentContentBlock).where(DocumentContentBlock.document_id == document.id).order_by(DocumentContentBlock.content_order)).all()
        references = {reference.id: reference for reference in session.scalars(select(DocumentSourceReference).where(DocumentSourceReference.document_id == document.id)).all()}
        return [{"id": block.id, "block_type": block.block_type, "content_order": block.content_order, "content": block.content, "payload": block.payload, "source_reference": (references[block.source_reference_id].reference_data if block.source_reference_id in references else None), "warnings": block.extraction_warnings or []} for block in blocks]
