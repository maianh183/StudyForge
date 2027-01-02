"""Read model over durable finalized outcomes. No second submission counter."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import case, func, select

from app.models import (
    AssessmentResult,
    QuestionAssessmentResult as Outcome,
    QuizSessionQuestion,
    VocabularyEntry as Entry,
    VocabularyQuestionLink as Link,
)


def mastery(db, collection_id):
    stamp = AssessmentResult.created_at
    correct = Outcome.status == "CORRECT"
    query = (
        select(
            Link.entry_id,
            Link.direction,
            func.count(),
            func.sum(case((correct, 1), else_=0)),
            func.max(stamp),
            func.max(case((correct, stamp))),
            func.max(case((Outcome.status == "INCORRECT", stamp))),
        )
        .select_from(Link)
        .join(Entry, Entry.id == Link.entry_id)
        .join(QuizSessionQuestion, QuizSessionQuestion.question_id == Link.question_id)
        .join(Outcome, Outcome.session_question_id == QuizSessionQuestion.id)
        .join(AssessmentResult, AssessmentResult.id == Outcome.assessment_result_id)
        .where(
            Entry.collection_id == collection_id,
            Entry.revision == Link.revision,
            AssessmentResult.is_final.is_(True),
            Outcome.status.in_(["CORRECT", "INCORRECT"]),
        )
        .group_by(Link.entry_id, Link.direction)
    )
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=7)
    return [
        dict(
            entry_id=e,
            direction=d,
            attempts=n,
            correct=c,
            incorrect=n - c,
            accuracy=c / n,
            last_attempt=last,
            last_correct=good,
            last_incorrect=bad,
            weak=c / n < 0.75,
            recent=bool(bad and bad >= cutoff),
        )
        for e, d, n, c, last, good, bad in db.execute(query)
    ]


def matches(row, review):
    return review == "all" or bool(row and row[review])
