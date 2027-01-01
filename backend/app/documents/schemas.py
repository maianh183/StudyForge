from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class ProcessingStatus(StrEnum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    COMPLETED_WITH_WARNINGS = "COMPLETED_WITH_WARNINGS"
    FAILED = "FAILED"


class BlockType(StrEnum):
    HEADING = "HEADING"
    PARAGRAPH = "PARAGRAPH"
    LIST = "LIST"
    TABLE = "TABLE"
    CODE = "CODE"
    FORMULA = "FORMULA"
    IMAGE_REFERENCE = "IMAGE_REFERENCE"
    PAGE_BOUNDARY = "PAGE_BOUNDARY"
    SECTION_BOUNDARY = "SECTION_BOUNDARY"
    UNKNOWN = "UNKNOWN"


class SourceReference(BaseModel):
    reference_type: str
    reference_data: dict[str, Any]


class ParsedBlock(BaseModel):
    block_type: BlockType
    content: str | None = None
    payload: dict[str, Any] | None = None
    source_reference: SourceReference | None = None
    warnings: list[str] = Field(default_factory=list)


class ParsedDocument(BaseModel):
    blocks: list[ParsedBlock] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class DocumentResponse(BaseModel):
    id: str
    original_filename: str
    display_name: str
    file_type: str
    file_size: int
    file_hash: str
    processing_status: ProcessingStatus
    extraction_warnings: list[str] = Field(default_factory=list)
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime


class DocumentUploadResponse(BaseModel):
    document: DocumentResponse
    duplicate: bool = False


class DocumentContentResponse(BaseModel):
    document: DocumentResponse
    blocks: list[dict[str, Any]]


class PasteTextRequest(BaseModel):
    display_name: str = Field(min_length=1, max_length=255)
    text: str = Field(min_length=1, max_length=5_000_000)


class RenameDocumentRequest(BaseModel):
    display_name: str = Field(min_length=1, max_length=255)
