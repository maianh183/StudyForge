"""Deterministic templates. Session order and assessment belong to the quiz service."""

from collections import defaultdict
import hashlib
import json
import random

from fastapi import HTTPException
from sqlalchemy import select

from app.models import Quiz, VocabularyQuestionLink as Link, VocabularyQuiz
from app.quiz.assessment import normalize_text
from app.quiz.schemas import QuestionCreate, QuizCreate
from app.quiz.service import QuizService
from app.vocabulary.collections import entries
from app.vocabulary.mastery import mastery, matches

FIELDS = {
    "WORD_TO_READING": ("word", "readings", "Give the reading"),
    "WORD_TO_MEANING": ("word", "meanings", "Give the meaning"),
    "READING_TO_WORD": ("readings", "word", "Write the word for this reading"),
    "MEANING_TO_WORD": ("meanings", "word", "Write the word for this meaning"),
}


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def values(entry, field):
    return [entry.data[field]] if field == "word" else entry.data[field]


def key(text):
    return normalize_text(text, form="NFC")


def languages(collection, entry, direction):
    source = entry.data["source_language"] or collection.data["source_language"]
    meaning = entry.data["meaning_language"] or collection.data["meaning_language"]
    return key(source), key(meaning) if "MEANING" in direction else ""


def plan(collection, rows, config, progress):
    def canonical(value):
        return normalize_text(value,form="NFC",case_sensitive=config.case_sensitive)

    selected = set(config.entry_ids)
    if selected.difference(e.id for e in rows):
        raise HTTPException(422, "Selection contains unknown entries")
    stats = {(r["entry_id"], r["direction"]): r for r in progress}
    warnings, output = [], []
    for direction in dict.fromkeys(config.directions):
        source, target, label = FIELDS[direction]
        # Build the equivalence index before filtering, including every alternate prompt.
        valid = defaultdict(dict)
        pools = defaultdict(dict)
        for entry in rows:
            pair = languages(collection, entry, direction)
            answers = values(entry, target)
            for answer in answers:
                pools[pair].setdefault(canonical(answer), answer)
            for prompt in values(entry, source):
                valid[pair, canonical(prompt)].update(dict.fromkeys(answers))
        for entry in rows:
            if (selected and entry.id not in selected) or (
                config.groups and entry.data["group"] not in config.groups
            ):
                continue
            if not matches(stats.get((entry.id, direction)), config.review):
                continue
            prompts, answers = values(entry, source), values(entry, target)
            note = f"{entry.data['word']} · {direction}"
            if not prompts or not answers:
                warnings.append(f"{note} skipped (missing value)")
                continue
            prompt = prompts[0]
            pair = languages(collection, entry, direction)
            accepted = list(valid[pair, canonical(prompt)])
            pool = pools[pair]
            context = dict(
                collection_id=collection.id,
                entry_id=entry.id,
                revision=entry.revision,
                direction=direction,
                source={k: v for k, v in (entry.source or {}).items() if k != "original"} or None,
            )
            base = dict(
                origin="TEMPLATE_GENERATED",
                prompt=f"{label} — {prompt}",
                learning_context=context,
                source_reference_id=(entry.source or {}).get("table_id"),
            )
            if len(pools) > 1:
                base["prompt"] += (
                    " ("
                    + " / ".join(lang or "unspecified" for lang in pair if lang or "MEANING" in direction)
                    + ")"
                )
            choice = config.format == "choice" or (config.format == "mixed" and len(output) % 2 == 0)
            if choice:
                excluded = set(map(canonical, accepted))
                distractors = [v for k, v in pool.items() if k not in excluded]
                if distractors:
                    rng = random.Random(f"{config.seed}:{entry.id}:{direction}")
                    rng.shuffle(distractors)
                    distractors.sort(key=lambda word: abs(len(word) - len(answers[0])))
                    labels = [answers[0], *distractors[:3]]
                    rng.shuffle(labels)
                    options = [dict(id=digest(value), label=value) for value in labels]
                    output.append(
                        QuestionCreate(
                            **base,
                            question_type="SINGLE_CHOICE",
                            options=options,
                            answer_spec={"correct_option_id": digest(answers[0])},
                        )
                    )
                    continue
                warnings.append(f"{note} uses typing (no safe distractors)")
            output.append(
                QuestionCreate(
                    **base,
                    question_type="SHORT_ANSWER",
                    answer_spec=dict(
                        accepted_answers=accepted,
                        case_sensitive=config.case_sensitive,
                        normalize_whitespace=True,
                        unicode_form="NFC",
                    ),
                )
            )
    return output, warnings


def generate(db, collection, config, *, preview):
    rows = entries(db, collection.id)
    questions, warnings = plan(collection, rows, config, mastery(db, collection.id))
    available = len(questions)
    count = config.count or min(available, 500)
    response = dict(eligible=available, count=count, warnings=warnings)
    if preview:
        return response
    if not count or count > available:
        raise HTTPException(422, "Choose a question count within the eligible range")
    # The shared engine accepts banks of up to 500. Seed the larger pool's subset first.
    if len(questions) > 500 and config.randomize_questions:
        random.Random(config.seed).shuffle(questions)
    engine = QuizService()
    ids = []
    for question in questions[:500]:
        fingerprint = digest(question.model_dump())
        link = db.get(Link, fingerprint)
        if not link:
            saved = engine.create_question(db, question, commit=False)
            context = question.learning_context
            link = Link(
                fingerprint=fingerprint,
                question_id=saved.id,
                entry_id=context["entry_id"],
                revision=context["revision"],
                direction=context["direction"],
            )
            db.add(link)
        ids.append(link.question_id)
    title = collection.data["name"][:220] + (" · Review" if config.review != "all" else " · Vocabulary")
    definition = QuizCreate(
        title=title,
        question_ids=ids,
        question_count=count,
        randomize_options=config.randomize_options,
        randomize_questions=config.randomize_questions,
        feedback_policy="IMMEDIATE" if config.mode == "PRACTICE" else "AFTER_SUBMISSION",
    )
    fingerprint = digest(definition.model_dump())
    existing = db.scalar(select(VocabularyQuiz).where(VocabularyQuiz.fingerprint == fingerprint))
    if existing:
        quiz = db.get(Quiz, existing.quiz_id)
        quiz.archived = False
        quiz_id = quiz.id
    else:
        quiz_id = engine.create_quiz(db, definition, commit=False).id
        db.add(VocabularyQuiz(quiz_id=quiz_id, collection_id=collection.id, fingerprint=fingerprint))
    db.commit()
    return dict(**response, quiz_id=quiz_id)
