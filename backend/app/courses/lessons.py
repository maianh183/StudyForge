from copy import deepcopy

from fastapi import Depends, HTTPException
from pydantic import Field
from sqlalchemy.orm import Session

from app.ai.context import blocks
from app.ai.jobs import Consent, Strict, Task, generate, now
from app.courses.api import course, persist, router, Title
from app.db import get_db


class Content(Strict):
    """Teach the lesson grounded in the supplied blocks. Give objectives, prerequisites,
    definitions, examples and a Markdown explanation with fenced code, GFM tables and
    $math$ where relevant. Put outside knowledge only in supplemental. List block ids
    actually used in sources. Describe insufficient material in limitations, otherwise empty."""

    objectives: list[Title] = Field(min_length=1, max_length=20)
    prerequisites: str
    definitions: str
    explanation: str = Field(min_length=1, max_length=50000)
    examples: str
    supplemental: str
    limitations: str
    summary: Title
    sources: list[str] = Field(min_length=1)

    @staticmethod
    def mock(data):
        items = data["blocks"]
        content = [b["text"] for b in items if b["kind"] != "HEADING"]
        return dict(
            objectives=data["objectives"] or [data["title"]],
            prerequisites="",
            definitions="",
            explanation="\n".join(b["text"] for b in items),
            examples="",
            supplemental="",
            limitations="Only a heading was supplied." if not content else "",
            summary=(content or [data["title"]])[0].strip()[:200],
            sources=[b["id"] for b in items],
        )


class Revision(Strict):
    version: int
    content: Content | None = None
    complete: bool | None = None


def locate(db, cid, lid):
    c = course(db, cid, True)
    data = deepcopy(c.data)
    for ch in data["chapters"]:
        for lesson in ch["lessons"]:
            if lesson["id"] == lid:
                return data, lesson, c.version
    raise HTTPException(404, "Lesson not found")


def check(value, lesson):
    if not set(value.sources) <= set(lesson["sources"]):
        raise ValueError("Invalid lesson source")


@router.post("/{cid}/lessons/{lid}")
def draft(cid: str, lid: str, options: Consent, db: Session = Depends(get_db)):
    data, lesson, version = locate(db, cid, lid)
    if not options.regenerate and (lesson.get("draft") or lesson.get("current")):
        return persist(db, cid, version, data)
    items = blocks(db, data["documents"], lesson["sources"])
    value, job = generate(
        db,
        Task.LESSON_GENERATION,
        dict(title=lesson["title"], objectives=data["objectives"], blocks=items),
        Content,
        options,
        dict(course=cid, lesson=lid),
        lambda output: check(output, lesson),
    )
    lesson["draft"] = dict(content=value.model_dump(), job=job.id, provider=job.provider, model=job.model, created=now().isoformat(), edited=False)
    return persist(db, cid, version, data)


@router.put("/{cid}/lessons/{lid}")
def replace(cid: str, lid: str, body: Revision, db: Session = Depends(get_db)):
    data, lesson, version = locate(db, cid, lid)
    if body.version != version:
        raise HTTPException(409, "Reload current course before replacing content")
    if body.content:
        try:
            check(body.content, lesson)
        except ValueError as e:
            raise HTTPException(422, str(e)) from None
        base = lesson.pop("draft", None) or lesson.get("current")
        if not base:
            raise HTTPException(409, "Generate a draft first")
        content = body.content.model_dump()
        if old := lesson.get("current"):
            lesson.setdefault("history", []).append(old)
        lesson.update(current={**base, "edited": base["edited"] or base["content"] != content, "content": content, "updated": now().isoformat()}, complete=False)
    elif body.complete is not None and lesson.get("current"):
        lesson["complete"] = body.complete
    else:
        raise HTTPException(409, "Select content to publish or an approved lesson to mark complete")
    return persist(db, cid, version, data)
