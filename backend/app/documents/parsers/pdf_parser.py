from pathlib import Path

import pymupdf as fitz

from app.documents.parsers.base import DocumentParser
from app.documents.schemas import BlockType, ParsedBlock, ParsedDocument, SourceReference


def _grid(table, page_number):
    # Reject merged or partial grids. An outlined blank cell still has a rectangle.
    cells = [row.cells for row in table.rows]
    if len(cells) < 2 or table.col_count < 2 or any(len(row) != table.col_count or None in row for row in cells):
        return None
    values = [[(cell or "").strip() for cell in row] for row in table.extract()]
    if not any(any(row) for row in values):
        return None
    # Keep row one selectable even when the header is ambiguous.
    source = {"page_number": page_number, "bbox": list(table.bbox)}
    return ParsedBlock(
        block_type=BlockType.TABLE,
        payload={
            "headers": values[0],
            "rows": values[1:],
            "column_count": table.col_count,
            "row_count": len(values) - 1,
            "cells": cells,
            "header_candidate": True,
        },
        source_reference=SourceReference(reference_type="pdf", reference_data=source),
    )


class PdfParser(DocumentParser):
    formats = ("pdf",)

    def parse(self, path: Path, *, document_id: str) -> ParsedDocument:
        blocks: list[ParsedBlock] = []
        warnings: list[str] = []
        with fitz.open(path) as document:
            for page_number, page in enumerate(document, start=1):
                source = SourceReference(reference_type="pdf", reference_data={"page_number": page_number})
                blocks.append(
                    ParsedBlock(
                        block_type=BlockType.PAGE_BOUNDARY, payload=source.reference_data, source_reference=source
                    )
                )
                if not page.get_text().strip():
                    warnings.append(f"Page {page_number} contains no extractable text")
                    continue
                ordered = []
                boxes = []
                try:
                    for table in page.find_tables(strategy="lines_strict").tables:
                        block = _grid(table, page_number)
                        if block is None:
                            warnings.append(f"Page {page_number} has ambiguous cells. Check the preserved text.")
                            continue
                        boxes.append(fitz.Rect(table.bbox))
                        ordered.append((table.bbox[1], block))
                except Exception:
                    warnings.append(f"Table detection failed on page {page_number}. Review source text.")
                if not boxes:
                    warnings.append(
                        f"Page {page_number} has no reliable ruled grid. Paste tab-separated text to map columns manually."
                    )
                for part in page.get_text("dict", flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES)[
                    "blocks"
                ]:
                    for line in part.get("lines", []):
                        spans = []
                        for span in line["spans"]:
                            x, y = span["origin"]
                            if not any(fitz.Point(x, y) in box for box in boxes):
                                spans.append(span["text"])
                        value = "".join(spans).strip()
                        if value:
                            ordered.append(
                                (
                                    line["bbox"][1],
                                    ParsedBlock(
                                        block_type=BlockType.PARAGRAPH, content=value, source_reference=source
                                    ),
                                )
                            )
                blocks.extend(block for _, block in sorted(ordered, key=lambda item: item[0]))
        return ParsedDocument(blocks=blocks, warnings=warnings)
