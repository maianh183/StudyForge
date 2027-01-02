from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy import delete, select, update
from app.models import Quiz, VocabularyCollection as Collection, VocabularyEntry as Entry, VocabularyQuiz
from app.vocabulary.extraction import preview


def collection(db, key):
    item = db.get(Collection, key)
    if not item:
        raise HTTPException(404, "Collection not found")
    return item


def entries(db, key):
    return db.scalars(
        select(Entry).where(Entry.collection_id == key).order_by(Entry.created_at, Entry.id).limit(500)
    ).all()


def serialize(item):
    return dict(
        id=item.id, **item.data, source=item.source, created_at=item.created_at, updated_at=item.updated_at
    )


def retire(db, item):
    # Keep session snapshots and results available. Prevent new starts on stale definitions.
    ids = select(VocabularyQuiz.quiz_id).where(VocabularyQuiz.collection_id == item.id)
    db.execute(update(Quiz).where(Quiz.id.in_(ids)).values(archived=True))
    item.updated_at = datetime.now(timezone.utc)


def import_rows(db, data):
    mapped = preview(db, data.mapping)
    rows = {row["index"]: row for row in mapped["rows"]}
    if not data.entries.keys() <= rows.keys():
        raise HTTPException(422, "Select data rows only")
    source = dict(**data.mapping.model_dump(), reference=mapped["source"])
    item = Collection(data=data.collection.model_dump(), source=source)
    db.add(item)
    db.flush()
    for index, entry in data.entries.items():
        reference = dict(
            document_id=data.mapping.document_id,
            table_id=data.mapping.table_id,
            row=index + 1,
            original=rows[index]["original"],
            reference=mapped["source"],
        )
        if "lines" in (mapped["source"] or {}):
            reference["reference"] = {"line": mapped["source"]["lines"][index]}
        db.add(Entry(collection_id=item.id, data=entry.model_dump(), source=reference))
    db.commit()
    return serialize(item)


def change_entry(db, item, entry_id, data):
    if entry_id:
        entry = db.get(Entry, entry_id)
        if not entry or entry.collection_id != item.id:
            raise HTTPException(404, "Entry not found")
    else:
        if len(entries(db, item.id)) >= 500:
            raise HTTPException(409, "Collection limit reached (500 entries)")
        entry = Entry(collection_id=item.id)
        db.add(entry)
    if data:
        values = data.model_dump()
        if entry.data and any(
            entry.data[k] != values[k]
            for k in ("word", "readings", "meanings", "source_language", "meaning_language")
        ):
            entry.revision += 1
        entry.data = values
    else:
        db.delete(entry)
    retire(db, item)
    db.commit()
    return serialize(entry) if data else {"deleted": True}


def remove(db, item):
    retire(db, item)
    db.execute(delete(Entry).where(Entry.collection_id == item.id))
    db.delete(item)
    db.commit()
    return {"deleted": True}
