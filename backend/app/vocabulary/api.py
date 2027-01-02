from typing import Annotated
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import VocabularyCollection as Collection
from app.vocabulary import collections as store
from app.vocabulary import extraction, generation
from app.vocabulary.mastery import mastery
from app.vocabulary.schemas import Practice, Direction
from app.vocabulary.schemas import Entry, Import, Mapping, Metadata

router = APIRouter(prefix="/api/vocabulary", tags=["Vocabulary"])
Database = Annotated[Session, Depends(get_db)]


@router.get("/documents/{document_id}/tables")
def available(document_id: str, db: Database):
    return extraction.tables(db, document_id)


@router.post("/preview")
def preview(data: Mapping, db: Database):
    return extraction.preview(db, data)


@router.post("/import")
def import_collection(data: Import, db: Database):
    return store.import_rows(db, data)


@router.post("/collections")
def create(data: Metadata, db: Database):
    item = Collection(data=data.model_dump())
    db.add(item)
    db.commit()
    return store.serialize(item)


@router.get("/collections")
def library(
    db: Database,
    search: str = Query("", max_length=200),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    query = select(Collection).order_by(Collection.updated_at.desc(), Collection.id).offset(skip).limit(limit)
    if search:
        query = query.where(Collection.data["name"].as_string().icontains(search, autoescape=True))
    return [summary(db, item, store.entries(db, item.id)) for item in db.scalars(query)]


def summary(db, item, rows):
    stats = mastery(db, item.id)
    return dict(
        **store.serialize(item),
        attempts=sum(s["attempts"] for s in stats),
        correct=sum(s["correct"] for s in stats),
        count=len(rows),
        groups=sorted({e.data["group"] for e in rows if e.data["group"]}),
    )


@router.get("/collections/{key}")
def detail(
    key: str,
    db: Database,
    search: str = Query("", max_length=200),
    group: str = Query("", max_length=500),
    tag: str = Query("", max_length=500),
):
    item = store.collection(db, key)
    rows = store.entries(db, key)
    filtered = [
        store.serialize(row)
        for row in rows
        if (not group or row.data["group"] == group)
        and (not tag or tag in row.data["tags"])
        and search.casefold() in str(row.data).casefold()
    ]
    return dict(**summary(db, item, rows), entries=filtered)


@router.put("/collections/{key}")
def rename(key: str, data: Metadata, db: Database):
    item = store.collection(db, key)
    for row in store.entries(db,key):
        if any(not row.data[field] and item.data[field]!=getattr(data,field)
               for field in ("source_language","meaning_language")):
            row.revision += 1
    item.data = data.model_dump()
    store.retire(db, item)
    db.commit()
    return store.serialize(item)


@router.delete("/collections/{key}")
def delete_collection(key: str, db: Database):
    return store.remove(db, store.collection(db, key))


@router.post("/collections/{key}/entries")
def add_entry(key: str, data: Entry, db: Database):
    return store.change_entry(db, store.collection(db, key), None, data)


@router.put("/collections/{key}/entries/{entry_id}")
def edit_entry(key: str, entry_id: str, data: Entry, db: Database):
    return store.change_entry(db, store.collection(db, key), entry_id, data)


@router.delete("/collections/{key}/entries/{entry_id}")
def delete_entry(key: str, entry_id: str, db: Database):
    return store.change_entry(db, store.collection(db, key), entry_id, None)


@router.get("/collections/{key}/mastery")
def progress(
    key: str,
    db: Database,
    direction: Direction | None = None,
    entry_id: str | None = None,
    incorrect: bool = False,
    recent: bool = False,
    weak: bool = False,
):
    store.collection(db, key)
    return [
        item
        for item in mastery(db, key)
        if (not direction or item["direction"] == direction)
        and (not entry_id or item["entry_id"] == entry_id)
        and (not incorrect or item["incorrect"])
        and (not recent or item["recent"])
        and (not weak or item["weak"])
    ]


@router.post("/collections/{key}/eligible")
def eligible(key: str, data: Practice, db: Database):
    return generation.generate(db, store.collection(db, key), data, preview=True)


@router.post("/collections/{key}/quizzes")
def generate(key: str, data: Practice, db: Database):
    return generation.generate(db, store.collection(db, key), data, preview=False)
