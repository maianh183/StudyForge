import hashlib
import json
from copy import deepcopy
from typing import Literal
from uuid import uuid4
from fastapi import Depends, HTTPException
from pydantic import Field
from sqlalchemy.orm import Session
from app.ai.context import blocks
from app.ai.jobs import Consent, Strict, Task, generate
from app.courses.api import course, router, persist
from app.courses.producers import extracted, Kind, SetOutput, OPEN
from app.db import get_db
from app.quiz.schemas import QuestionCreate, QuizCreate
from app.quiz.service import QuizService

Difficulty = Literal["easy", "medium", "hard"]


class Generate(Strict):
    types: list[Kind] = Field(min_length=1, max_length=9)
    count: int = Field(ge=1, le=30)
    difficulty: Difficulty
    options: Consent = Consent()


class Decision(Strict):
    version: int
    approve: bool
    question: QuestionCreate | None = None


class Selection(Strict):
    chapter: str | None = None
    types: list[Kind] = []
    count: int = Field(ge=1, le=500)
    origin: Literal["SOURCE_EXTRACTED", "AI_GENERATED"] | None = None
    difficulty: Difficulty | None = None
    mode: Literal["ASSESSMENT", "PRACTICE"]
    seconds: int | None = Field(default=None, ge=1, le=86400)


def material(db, cid, chapter):
    c = course(db, cid, True)
    d = deepcopy(c.data)
    ch = next((x for x in d["chapters"] if x["id"] == chapter), None)
    if not ch:
        raise HTTPException(404, "Chapter not found")
    ids = [s for lesson in ch["lessons"] for s in lesson["sources"]]
    return d, c.version, ch, blocks(db, d["documents"], ids)


def normalized(q):
    return " ".join(q["prompt"].casefold().split())


def add(d, chapter, items):
    known = {normalized(x["question"]) for x in d["exercises"] if x["chapter"] == chapter and x["status"] != "REJECTED"}
    for item in items:
        key = normalized(item["question"])
        if key not in known:
            d["exercises"].append(dict(**item, chapter=chapter, status="DRAFT", id=str(uuid4())))
            known.add(key)


@router.post("/{cid}/chapters/{chapter}/extract")
def extract(cid: str, chapter: str, db: Session = Depends(get_db)):
    d, v, ch, items = material(db, cid, chapter)
    found = list(extracted(items))
    if not found:
        raise HTTPException(422, "No labeled exercises found. Try supplemental generation.")
    add(d, chapter, found)
    return persist(db, cid, v, d)


def checked(q):
    if not q.prompt.strip() or q.max_points <= 0 or q.question_type not in (Kind.__args__) or q.options and q.question_type not in ("SINGLE_CHOICE", "MULTIPLE_CHOICE"):
        raise ValueError("Unsupported or inconsistent exercise")
    if q.question_type in OPEN and not isinstance(q.answer_spec.get("reference", ""), str):
        raise ValueError("Invalid reference")
    json.dumps(q.answer_spec, allow_nan=False)
    return q.model_dump(mode="json")


@router.post("/{cid}/chapters/{chapter}/generate")
def supplemental(cid: str, chapter: str, body: Generate, db: Session = Depends(get_db)):
    d, v, ch, items = material(db, cid, chapter)
    data = dict(
        title=ch["title"],
        blocks=items,
        lessons=[lesson["current"]["content"] for lesson in ch["lessons"] if lesson.get("current")],
        objectives=d["objectives"],
        types=body.types,
        count=body.count,
        difficulty=body.difficulty,
    )

    def validate(output):
        prompts = set()
        if len(output.questions) != body.count:
            raise ValueError
        for i, item in enumerate(output.questions):
            q = checked(item.question(body.difficulty))
            if item.source not in {b["id"] for b in items} or item.question_type != body.types[i % len(body.types)] or normalized(q) in prompts:
                raise ValueError
            prompts.add(normalized(q))

    result, job = generate(db, Task.EXERCISE_GENERATION, data, SetOutput, body.options, dict(course=cid, chapter=chapter), validate)
    if body.options.regenerate:
        d["exercises"] = [x for x in d["exercises"] if not (x["chapter"] == chapter and x["status"] == "DRAFT" and x.get("job"))]
    add(
        d,
        chapter,
        [
            dict(
                question=checked(item.question(body.difficulty)),
                key_state="AI_SUGGESTED" if job.provider != "mock" else "MOCK_SUGGESTED",
                provider=job.provider,
                job=job.id,
                links=[item.source],
            )
            for item in result.questions
        ],
    )
    return persist(db, cid, v, d)


@router.post("/{cid}/exercises/{eid}")
def decide(cid: str, eid: str, body: Decision, db: Session = Depends(get_db)):
    c = course(db, cid, True)
    d = deepcopy(c.data)
    item = next((x for x in d["exercises"] if x["id"] == eid), None)
    if c.version != body.version or not item or item["status"] != "DRAFT":
        raise HTTPException(409, "Reload exercise drafts before review")
    if body.approve:
        q = body.question
        old = item["question"]
        if not q or q.source_reference_id != old["source_reference_id"] or q.origin != old["origin"]:
            raise HTTPException(422, "Preserve source and origin")
        try:
            value = checked(q)
        except ValueError:
            raise HTTPException(422, "Check exercise fields and scoring") from None
        if any(x["id"] != eid and x["status"] == "APPROVED" and normalized(x["question"]) == normalized(value) for x in d["exercises"]):
            raise HTTPException(409, "Duplicate approved question")
        if q.answer_spec != old["answer_spec"]:
            item["key_state"] = "USER_SUPPLIED"
        source = dict(course=cid, chapter=item["chapter"], blocks=item["links"], origin=q.origin.value, key_state=item["key_state"], provider=item.get("provider"))
        q.learning_context = {"source": source}
        item.update(original=old, question=value, question_id=QuizService().create_question(db, q, commit=False).id, status="APPROVED")
    else:
        item["status"] = "REJECTED"
    return persist(db, cid, c.version, d)


@router.post("/{cid}/quizzes")
def quiz(cid: str, body: Selection, db: Session = Depends(get_db)):
    c = course(db, cid, True)
    d = deepcopy(c.data)
    eligible = [
        x
        for x in d["exercises"]
        if x["status"] == "APPROVED"
        and (not body.chapter or x["chapter"] == body.chapter)
        and (not body.origin or x["question"]["origin"] == body.origin)
        and (not body.types or x["question"]["question_type"] in body.types)
        and (not body.difficulty or x["question"].get("difficulty") == body.difficulty)
    ]
    eligible.sort(key=lambda x: x["question"]["origin"] != "SOURCE_EXTRACTED")
    if len(eligible) < body.count:
        raise HTTPException(422, f"Only {len(eligible)} approved questions match. Adjust filters or approve more.")
    ids = [x["question_id"] for x in eligible[: body.count]]
    scope = next((x["title"] for x in d["chapters"] if x["id"] == body.chapter), "Final assessment")
    definition = QuizCreate(
        title=(c.title + " · " + scope)[:255],
        question_ids=ids,
        randomize_options=True,
        time_limit_seconds=body.seconds,
        feedback_policy="IMMEDIATE" if body.mode == "PRACTICE" else "AFTER_SUBMISSION",
    )
    key = hashlib.sha256(definition.model_dump_json().encode()).hexdigest()
    if key not in d["quizzes"]:
        d["quizzes"][key] = QuizService().create_quiz(db, definition, commit=False).id
        c.data = d
        db.commit()
    return {"quiz_id": d["quizzes"][key]}
