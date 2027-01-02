from collections import Counter
from copy import deepcopy
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field, StringConstraints
from sqlalchemy import select, delete, update
from sqlalchemy.orm import Session

from app.ai.context import blocks, chunks
from app.ai.jobs import Consent, Strict, Task, generate, policy
from app.db import get_db
from app.models import Course, CourseSource, Document, Quiz

router = APIRouter(prefix="/api/courses")
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class Create(Strict):
    documents: list[Title] = Field(min_length=1, max_length=10)
    title: Title
    description: str = Field(default="", max_length=2000)
    objectives: list[Title] = Field(default_factory=list, max_length=20)
    options: Consent = Consent()


class Lesson(Strict):
    title: Title
    sources: list[str] = Field(min_length=1, max_length=1000)


class Chapter(Strict):
    title: Title
    lessons: list[Lesson] = Field(min_length=1, max_length=100)


class Outline(Strict):
    """Propose ordered chapters from sections. Preserve existing headings, group coherent topics
    without duplication, split long topics into lessons. Cover all supplied block ids in order,
    copying each id exactly once into lesson sources. Never combine unrelated documents."""

    chapters: list[Chapter] = Field(min_length=1, max_length=200)

    @staticmethod
    def mock(data):
        chapters = []
        for section in data["sections"]:
            title = section[0]["text"].lstrip("# ").strip()[:80] or "Study notes"
            lessons = []
            for i in range(0, len(section), 30):
                lessons.append(dict(title=title if not i else f"{title} · {i // 30 + 1}", sources=[b["id"] for b in section[i : i + 30]]))
            chapters.append(dict(title=title, lessons=lessons))
        return dict(chapters=chapters)


class Edit(Strict):
    title: Title
    description: str = Field(max_length=2000)
    objectives: list[Title] = Field(max_length=20)
    chapters: list[Chapter] | None = None
    approve: bool = False
    version: int


def course(db, cid, approved=False):
    item = db.get(Course, cid)
    if not item:
        raise HTTPException(404, "Course not found")
    if approved and item.data["status"] != "APPROVED":
        raise HTTPException(409, "Approve the outline first")
    return item


def sources(chapters):
    return [s for ch in chapters for lesson in ch.lessons for s in lesson.sources]


def summary(db, c):
    d = c.data
    lessons = [lesson for ch in d["chapters"] for lesson in ch["lessons"]]
    return dict(
        id=c.id,
        title=c.title,
        version=c.version,
        description=d["description"],
        status=d["status"],
        chapter_count=len(d["chapters"]),
        lesson_count=len(lessons),
        completed=sum(bool(x.get("complete")) for x in lessons),
        documents={doc: db.get(Document, doc).display_name for doc in d["documents"]},
        created_at=c.created_at,
        updated_at=c.updated_at,
    )


def detail(db, c):
    d = c.data
    return {**d, **summary(db, c), "sources": blocks(db, d["documents"])}


def persist(db, cid, version, data):
    c = course(db, cid)
    db.refresh(c)
    if c.version != version:
        raise HTTPException(409, "Course changed. Reload before retrying.")
    c.data = data
    db.commit()
    return detail(db, c)


@router.get("")
def library(search: str = Query("", max_length=100), skip: int = Query(0, ge=0), db: Session = Depends(get_db)):
    return [summary(db, c) for c in db.scalars(select(Course).where(Course.title.icontains(search, autoescape=True)).order_by(Course.updated_at.desc()).offset(skip).limit(50))]


@router.get("/{cid}")
def read(cid: str, db: Session = Depends(get_db)):
    return detail(db, course(db, cid))


@router.post("")
def propose(body: Create, db: Session = Depends(get_db)):
    ids = list(dict.fromkeys(body.documents))
    items = blocks(db, ids)
    cfg = policy(db)
    sections = list(chunks(items, min(10000, cfg.context_limit - cfg.output_limit)))

    def validate(value):
        if sources(value.chapters) != [b["id"] for b in items]:
            raise ValueError("Structure must preserve source order")
        by_id = {b["id"]: b["document"] for b in items}
        if any(len({by_id[x] for x in sources([ch])}) != 1 for ch in value.chapters):
            raise ValueError("Mixed documents")

    proposal, job = generate(
        db,
        Task.COURSE_STRUCTURE_GENERATION,
        dict(title=body.title, objectives=body.objectives, description=body.description, sections=sections),
        Outline,
        body.options,
        {"documents": ids},
        validate,
    )
    previous = db.scalar(select(Course).where(Course.data["job"].as_string() == job.id))
    if previous:
        return detail(db, previous)
    overlaps = Counter(b["text"].strip().casefold() for b in items)
    data = dict(
        status="PROPOSED",
        documents=ids,
        description=body.description,
        objectives=body.objectives,
        chapters=proposal.model_dump()["chapters"],
        job=job.id,
        provider=job.provider,
        overlap=[b["id"] for b in items if overlaps[b["text"].strip().casefold()] > 1],
        exercises=[],
        quizzes={},
    )
    c = Course(title=body.title, data=data)
    db.add(c)
    db.flush()
    for doc in ids:
        if not db.get(Document, doc):
            raise HTTPException(409, "Source removed during generation")
        db.add(CourseSource(course_id=c.id, document_id=doc))
    db.commit()
    return detail(db, c)


@router.put("/{cid}")
def edit(cid: str, body: Edit, db: Session = Depends(get_db)):
    c = course(db, cid)
    if body.version != c.version:
        raise HTTPException(409, "Course changed. Reload first.")
    d = deepcopy(c.data)
    if body.chapters is not None or body.approve:
        if d["status"] != "PROPOSED" or not body.chapters:
            raise HTTPException(409, "Supply a draft with chapters")
        links = sources(body.chapters)
        blocks(db, d["documents"], links)
        d["chapters"] = [ch.model_dump() for ch in body.chapters]
        if body.approve:
            for ch in d["chapters"]:
                ch["id"] = str(uuid4())
                for lesson in ch["lessons"]:
                    lesson["id"] = str(uuid4())
            d["status"] = "APPROVED"
    d.update(description=body.description, objectives=body.objectives)
    c.title, c.data = body.title, d
    db.commit()
    return detail(db, c)


@router.delete("/{cid}")
def remove(cid: str, db: Session = Depends(get_db)):
    c = course(db, cid)
    db.execute(update(Quiz).where(Quiz.id.in_(list(c.data["quizzes"].values()))).values(archived=True))
    db.execute(delete(CourseSource).where(CourseSource.course_id == cid))
    db.delete(c)
    db.commit()
    return {"removed": cid}
