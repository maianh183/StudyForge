"""Read normalized blocks only. Preserve original rows separately from corrections."""

import csv
from collections import Counter

from fastapi import HTTPException
from sqlalchemy import select

from app.models import Document, DocumentContentBlock, DocumentSourceReference
from app.vocabulary.schemas import Mapping, normalize

ALIASES = {
    "word": "word|vocabulary|term|kanji|japanese|từ vựng|chữ|単語|漢字",
    "readings": "reading|pronunciation|kana|hiragana|romaji|cách đọc|phiên âm|読み方",
    "meanings": "meaning|translation|definition|vietnamese|nghĩa|nghĩa tiếng việt|意味",
    "group": "lesson|lesson id|group|bài|課",
    "tags": "tag|tags|nhãn",
    "notes": "note|notes|ghi chú|備考",
    "example": "example|example sentence|ví dụ|例文",
    "source_language": "source language",
    "meaning_language": "meaning language",
}


def suggest(row):
    assigned = {}
    for index, cell in enumerate(row):
        for key, aliases in ALIASES.items():
            if normalize(cell).casefold() in aliases.split("|"):
                assigned.setdefault(key, index)
    return assigned


def tables(db, document_id):
    doc = db.get(Document, document_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    if not doc.processing_status.startswith("COMPLETED"):
        raise HTTPException(409, "Finish processing the document first")
    warnings = list(doc.extraction_warnings or [])
    result, lines, numbers = [], [], []
    query = (
        select(DocumentContentBlock, DocumentSourceReference.reference_data)
        .outerjoin(DocumentSourceReference, DocumentContentBlock.source_reference_id == DocumentSourceReference.id)
        .where(DocumentContentBlock.document_id == document_id)
        .order_by(DocumentContentBlock.content_order)
        .limit(2001)
    )

    def add(key, source, rows):
        width = max(map(len, rows), default=0)
        if len(rows) > 500 or width > 100 or len(result) >= 50 or sum(len(r) for r in rows) > 20000:
            warnings.append(f"Table {key} exceeds import limits. Split the document to import it.")
            return
        if not width:
            return
        header = next((i for i, row in enumerate(rows[:10]) if len(suggest(row)) >= 2), None)
        result.append(
            dict(
                id=key,
                source=source,
                rows=rows,
                width=width,
                header=header,
                columns=suggest(rows[header]) if header is not None else {},
            )
        )

    for i, (block, ref) in enumerate(db.execute(query)):
        if i == 2000:
            warnings.append("Only the first 2000 blocks were inspected.")
            break
        if block.block_type == "TABLE":
            payload = block.payload or {}
            add(block.id, ref, [payload.get("headers", []), *payload.get("rows", [])])
        elif ref and "line_start" in ref and block.content:
            lines.append(block.content)
            numbers.append(ref["line_start"])
    if lines:
        delimiter = max("\t,;|", key=lambda sep: sum(sep in line for line in lines))
        if any(delimiter in line for line in lines):
            try:
                rows = [next(csv.reader([line], delimiter=delimiter, strict=True)) for line in lines]
                add("text", {"lines": numbers}, rows)
                warnings.append("Check the inferred delimiter and row alignment before import.")
            except csv.Error:
                warnings.append("Unclear quoting. Paste one tab-separated row per line.")
    if not result:
        warnings.append("No reliable table. Paste tab-separated rows or upload a spreadsheet.")
    return {"tables": result, "warnings": warnings}


def preview(db, mapping: Mapping):
    table = next((t for t in tables(db, mapping.document_id)["tables"] if t["id"] == mapping.table_id), None)
    if table is None:
        raise HTTPException(404, "Table unavailable")
    rows, header = table["rows"], mapping.header
    if header is not None and header >= len(rows):
        raise HTTPException(422, "Invalid header row")
    columns = mapping.columns
    if columns is None:
        columns = suggest(rows[header]) if header is not None else {}
    if len(set(columns.values())) != len(columns) or any(i >= table["width"] for i in columns.values()):
        raise HTTPException(422, "Use distinct columns within the table")
    extra = [i + 1 for i in range(table["width"]) if i not in columns.values()]
    warnings = [f"Unmapped columns {extra}. Original cells are retained."] if extra else []
    if header:
        warnings.append(f"Rows 1 through {header + 1} are excluded by the header selection.")
    candidates = []
    for i, row in enumerate(rows):
        if header is not None and i <= header:
            continue
        values = {"word": "", "readings": [], "meanings": []}
        for field, index in columns.items():
            raw = normalize(row[index]) if index < len(row) else ""
            values[field] = (
                [normalize(v) for v in raw.split("|") if v.strip()]
                if field in ("readings", "meanings", "tags")
                else raw
            )
        issues = [f"Missing {key}" for key in ("word", "readings", "meanings") if not values[key]]
        if len(row) != table["width"]:
            issues.append("Uneven row width")
        candidates.append(dict(index=i, original=row, entry=values, issues=issues))
    counts = Counter(tuple(c["original"]) for c in candidates)
    for c in candidates:
        if counts[tuple(c["original"])] > 1:
            c["issues"].append("Exact duplicate row")
    return dict(rows=candidates, warnings=warnings, columns=columns, source=table["source"])
