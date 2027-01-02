"""Only normalized fields from explicitly selected documents cross the provider boundary."""

import json
import re
from fastapi import HTTPException
from sqlalchemy import select
from app.models import Document, DocumentContentBlock as Block


def blocks(db, ids, selection=None):
    result = []
    for doc_id in dict.fromkeys(ids):
        doc = db.get(Document, doc_id)
        if not doc or not doc.processing_status.startswith("COMPLETED"):
            raise HTTPException(422, "Select processed source documents")
        query = select(Block).where(Block.document_id == doc_id).order_by(Block.content_order)
        if selection is not None:
            query = query.where(Block.id.in_(selection))
        for b in db.scalars(query):
            text = b.content or ""
            table = b.payload or {}
            if b.block_type == "TABLE":
                rows = [table.get("headers", []), *table.get("rows", [])]
                width = max(map(len, rows))
                rows.insert(1, ["---"] * width)
                text = "\n".join("| " + " | ".join(str("" if v is None else v).replace("|", r"\|").replace("\n", " ") for v in row) + " |" for row in rows)
            if text.strip():
                result.append(dict(id=b.id, document=doc_id, kind=b.block_type, text=text))
            if len(result) > 3000:
                raise HTTPException(422, "Select a smaller source (up to 3000 blocks)")
    if not result or selection is not None and set(selection) != {b["id"] for b in result}:
        raise HTTPException(422, "Missing or invalid source blocks")
    return result


def chunks(items, limit):
    """Keep tables intact and carry a heading into each continuation."""
    batch = []
    heading = None
    size = 0
    for b in items:
        title = b["kind"] == "HEADING" or re.match(r"^(chapter|chương|section)\s+\d", b["text"], re.I)
        if title or batch and batch[-1]["document"] != b["document"]:
            heading = b if title else None
            if batch:
                yield batch
                batch = []
                size = 0
        weight = len(json.dumps(b, ensure_ascii=False).encode()) + 2
        if size + weight > limit and batch:
            yield batch
            batch = []
            size = 0
            if heading:
                b = {**b, "section_heading": heading["text"][:200]}
                weight = len(json.dumps(b, ensure_ascii=False).encode()) + 2
        if size + weight > limit:
            raise HTTPException(422, "A block exceeds the context budget. Select a smaller source.")
        batch.append(b)
        size += weight
    if batch:
        yield batch


def batches(items, limit):
    """Pack complete sections into bounded requests. Source IDs occur exactly once."""
    current = []
    size = 0
    for section in chunks(items, limit):
        weight = len(json.dumps(section, ensure_ascii=False).encode())
        if current and size + weight > limit:
            yield current
            current = []
            size = 0
        current.append(section)
        size += weight
    if current:
        yield current
