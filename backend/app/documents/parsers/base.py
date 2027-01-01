from abc import ABC, abstractmethod
from pathlib import Path

from app.documents.schemas import ParsedDocument


class DocumentParser(ABC):
    formats: tuple[str, ...] = ()

    @abstractmethod
    def parse(self, path: Path, *, document_id: str) -> ParsedDocument:
        raise NotImplementedError
