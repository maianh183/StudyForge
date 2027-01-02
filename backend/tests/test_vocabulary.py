from io import BytesIO

import pytest
from docx import Document
from fastapi.testclient import TestClient
from openpyxl import Workbook
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api import document_service
from app.core.config import Settings
from app.db import Base, get_db
from app.documents.service import DocumentService
from app.main import app
from test_pdf_tables import vocabulary_pdf

V = "/api/vocabulary"
C = V + "/collections"
Q = "/api/quiz"
ROWS = [["単語", "Cách đọc", "Nghĩa tiếng Việt"], ["学校", "がっこう", "Trường học"], ["猫", "", "Cat"]]


@pytest.fixture()
def client(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)

    def database():
        with Session(engine, autoflush=False) as db:
            yield db

    app.dependency_overrides[get_db] = database
    app.dependency_overrides[document_service] = lambda: DocumentService(
        Settings(storage_dir=str(tmp_path / "docs"))
    )
    try:
        with TestClient(app) as c:
            c.engine = engine
            yield c
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def fixture_bytes(ext):
    buf = BytesIO()
    if ext == "pdf":
        return vocabulary_pdf()
    if ext == "xlsx":
        book = Workbook()
        for row in ROWS:
            book.active.append(row)
        book.save(buf)
    elif ext == "docx":
        doc = Document()
        table = doc.add_table(rows=3, cols=3)
        for i, row in enumerate(ROWS):
            for j, value in enumerate(row):
                table.cell(i, j).text = value
        doc.save(buf)
    else:
        return "\n".join(",".join(r) for r in ROWS).encode()
    return buf.getvalue()


def post(client, path, data=None):
    response = client.post(path, json=data)
    assert response.status_code == 200, response.text
    return response.json()


def import_table(client, ext):
    response = client.post("/api/documents/upload", files={"files": ("words." + ext, fixture_bytes(ext))})
    doc = response.json()[0]["document"]
    table = client.get(f"{V}/documents/{doc['id']}/tables").json()["tables"][0]
    mapping = dict(document_id=doc["id"], table_id=table["id"], header=0)
    result = post(client, V + "/preview", mapping)
    assert result["columns"] == {"word": 0, "readings": 1, "meanings": 2}
    assert "Missing readings" in result["rows"][1]["issues"]
    entries = {str(r["index"]): r["entry"] for r in result["rows"]}
    entries["2"]["readings"] = ["ねこ"]
    item = post(client, V + "/import", dict(collection={"name": "Review"}, mapping=mapping, entries=entries))
    return C + "/" + item["id"]


@pytest.mark.parametrize("ext", ["xlsx", "docx", "csv", "pdf"])
def test_document_import(client, ext):
    path = import_table(client, ext)
    client.engine.dispose()
    rows = client.get(path).json()["entries"]
    assert rows[0]["meanings"] == ["Trường học"]
    assert rows[1]["readings"] == ["ねこ"] and rows[1]["source"]["original"][1] == ""
    if ext == "pdf":
        assert rows[0]["source"]["reference"]["page_number"] == 1
    assert client.get(C + "?search=Review").json()[0]["count"] == 2
    assert client.get(path + "?search=ねこ").json()["entries"] == [rows[1]]


def test_paste_headerless_selection_and_management(client):
    doc = post(
        client,
        "/api/documents/paste",
        dict(display_name="Rows", text="猫\tcat|kitty\tA\n猫\tcat|kitty\tA\nx\t\tB"),
    )["document"]
    mapping = dict(document_id=doc["id"], table_id="text", columns={"word": 0, "meanings": 1, "group": 2})
    preview = post(client, V + "/preview", mapping)
    assert "Exact duplicate row" in preview["rows"][0]["issues"]
    assert client.post(V + "/preview", json={**mapping, "columns": {"word": 0, "meanings": 0}}).status_code == 422
    entry = preview["rows"][0]["entry"]
    assert entry["meanings"] == ["cat", "kitty"]
    path = (
        C
        + "/"
        + post(client, V + "/import", dict(mapping=mapping, entries={"0": entry}, collection={"name": "Test"}))[
            "id"
        ]
    )
    detail = client.get(path + "?group=A").json()
    assert detail["count"] == 1
    key = path + "/entries/" + detail["entries"][0]["id"]
    assert client.put(key, json={**entry, "word": "ねこ"}).json()["source"]["original"][0] == "猫"
    assert client.delete(key).is_success
    assert client.put(path, json={"name": "New"}).json()["name"] == "New"
    assert client.delete(path).is_success
    assert client.get(path).status_code == 404


DIRECTIONS = ["WORD_TO_READING", "WORD_TO_MEANING", "READING_TO_WORD", "MEANING_TO_WORD"]


def start(client, path, **options):
    config = dict(directions=DIRECTIONS, format="typing", mode="ASSESSMENT", randomize_questions=False)
    config.update(options)
    quiz = post(client, path + "/quizzes", config)
    return post(client, Q + "/definitions/" + quiz["quiz_id"] + "/sessions", {"mode": config["mode"]})


def answer(client, session, i, value):
    return post(
        client,
        Q + "/sessions/" + session["id"] + "/answers",
        dict(session_question_id=session["questions"][i]["id"], answer=value),
    )


@pytest.mark.parametrize("ext", ["xlsx", "pdf"])
def test_end_to_end_and_review(client, ext):
    path = import_table(client, ext)
    assert post(client, path + "/eligible", dict(directions=DIRECTIONS))["eligible"] == 8
    session = start(client, path)
    url = Q + "/sessions/" + session["id"]
    answer(client, session, 0, "がっこう")
    client.engine.dispose()
    assert client.get(url).json()["questions"][0]["answer"] == "がっこう"
    for i, value in enumerate(["ねこ", "truong hoc", "cat", "学校", "猫", "学校", "猫"], 1):
        answer(client, session, i, value)
    result = post(client, url + "/submit")
    assert result["correct_count"] == 7 and result["incorrect_count"] == 1
    assert post(client, url + "/submit") == result
    stats = client.get(path + "/mastery").json()
    assert len(stats) == 8 and all(s["attempts"] == 1 for s in stats)
    weak = client.get(path + "/mastery?weak=true&recent=true").json()
    assert len(weak) == 1 and weak[0]["direction"] == "WORD_TO_MEANING"
    review = start(client, path, review="incorrect")
    assert len(review["questions"]) == 1
    assert client.get(path + "/mastery").json() == stats
    answer(client, review, 0, "  TRƯỜNG  học ")
    assert post(client, Q + "/sessions/" + review["id"] + "/submit")["correct_count"] == 1
    assert client.get(url + "/results").json() == result
    assert client.get(path + "/mastery?incorrect=true").json()[0]["accuracy"] == 0.5


def manual(client, rows):
    path = C + "/" + post(client, C, {"name": "Japanese"})["id"]
    for word, readings, meanings in rows:
        post(client, path + "/entries", dict(word=word, readings=readings, meanings=meanings))
    return path


def test_ambiguity_choices_and_alternatives(client):
    path = manual(
        client,
        [
            ("橋", ["はし", "きょう"], ["cầu", "cây cầu"]),
            ("箸", ["はし"], ["đũa"]),
            ("橋", ["はし"], ["bridge"]),
            ("別", ["べつ"], ["cầu"]),
            ("猫", ["ねこ"], ["mèo"]),
        ],
    )
    first = client.get(path).json()["entries"][0]["id"]
    config = {"entry_ids": [first], "seed": 42}
    typed = start(client, path, **config)
    for i, s in enumerate(["きょう", "bridge", "箸", "別"]):
        answer(client, typed, i, s)
    assert post(client, Q + "/sessions/" + typed["id"] + "/submit")["correct_count"] == 4
    choice = start(client, path, format="choice", **config)
    assert choice["quiz_id"] == start(client, path, format="choice", **config)["quiz_id"]
    for i, (q, expected, invalid) in enumerate(
        zip(choice["questions"], ["はし", "cầu", "橋", "橋"], [{"きょう"}, {"bridge", "cây cầu"}, {"箸"}, {"別"}])
    ):
        labels = {o["label"]: o["id"] for o in q["options"]}
        assert len(labels) == len(q["options"]) and 2 <= len(labels) <= 4
        assert not invalid.intersection(labels)
        answer(client, choice, i, labels[expected])
    assert post(client, Q + "/sessions/" + choice["id"] + "/submit")["correct_count"] == 4


def test_incomplete_fallback_edit_retire_and_history(client):
    path = manual(client, [("学校", ["がっこう"], [])])
    config = dict(directions=DIRECTIONS, format="choice")
    preview = post(client, path + "/eligible", config)
    assert preview["eligible"] == 2 and len(preview["warnings"]) == 4
    session = start(client, path, format="choice")
    assert session["questions"][0]["question_type"] == "SHORT_ANSWER"
    url = Q + "/sessions/" + session["id"]
    answer(client, session, 0, "gakkou")
    result = post(client, url + "/submit")
    assert result["incorrect_count"] == 1 and result["unanswered_count"] == 1
    assert len(client.get(path + "/mastery").json()) == 1
    active = start(client, path)
    entry = path + "/entries/" + client.get(path).json()["entries"][0]["id"]
    assert client.put(entry, json=dict(word="犬", meanings=["dog"])).is_success
    assert client.get(path + "/mastery").json() == []
    assert client.post(url + "/retake").status_code == 400
    assert "犬" in start(client, path)["questions"][0]["prompt"]
    assert client.delete(entry).is_success
    assert client.delete(path).is_success
    answer(client, active, 0, "がっこう")
    assert post(client, Q + "/sessions/" + active["id"] + "/submit")["correct_count"] == 1
    assert client.get(url + "/results").json() == result


def test_mixed_configuration_group_and_unanswered(client):
    path = manual(client, [("学校", ["がっこう"], ["Trường học"]), ("猫", ["ねこ"], ["mèo"])])
    row = post(
        client,
        path + "/entries",
        dict(word="犬", readings=["いぬ"], meanings=["chó"], tags=["pet"], group="lesson"),
    )
    assert client.get(path + "?tag=pet").json()["entries"][0]["id"] == row["id"]
    config = dict(groups=["lesson"], format="mixed", count=2)
    first = start(client, path, **config)
    assert [q["question_type"] for q in first["questions"]] == ["SINGLE_CHOICE", "SHORT_ANSWER"]
    answer(client, first, 1, "cho")
    result = post(client, Q + "/sessions/" + first["id"] + "/submit")
    assert result["incorrect_count"] == 1 and result["unanswered_count"] == 1
    assert len(client.get(path + "/mastery").json()) == 1
    assert client.post(path + "/quizzes", json={**config, "count": 5, "directions": DIRECTIONS}).status_code == 422


def test_conservative_normalization_and_case(client):
    path = manual(client, [("学校", ["がっこう"], ["Trường học", "School"])])
    for response, expected in [("ガッコウ", False), ("がっこう", True), ("gakkou", False)]:
        session = start(client, path, directions=["WORD_TO_READING"])
        answer(client, session, 0, response)
        assert post(client, Q + "/sessions/" + session["id"] + "/submit")["correct_count"] == int(expected)
    session = start(client, path, directions=["WORD_TO_MEANING"], case_sensitive=True)
    answer(client, session, 0, "school")
    assert post(client, Q + "/sessions/" + session["id"] + "/submit")["incorrect_count"] == 1


def test_generation_rollback(client, monkeypatch):
    from sqlalchemy import select
    from app.models import Question
    from app.quiz.service import QuizService

    path = manual(client, [("学校", ["がっこう"], ["Trường học"])])

    def fail(*args, **kwargs):
        raise RuntimeError("injected failure")

    monkeypatch.setattr(QuizService, "create_quiz", fail)
    with pytest.raises(RuntimeError, match="injected"):
        start(client, path)
    with Session(client.engine) as db:
        assert db.scalar(select(Question)) is None


def test_language_compatibility_and_historical_provenance(client):
    path = import_table(client, "pdf")
    rows = client.get(path).json()["entries"]
    post(
        client,
        path + "/entries",
        dict(word="school", meanings=["escuela"], source_language="English", meaning_language="Spanish"),
    )
    config = dict(entry_ids=[rows[0]["id"]], format="choice", directions=["WORD_TO_MEANING"])
    session = start(client, path, **config)
    q = session["questions"][0]
    assert {o["label"] for o in q["options"]} == {"Trường học", "Cat"}
    assert "source" not in q
    answer(client, session, 0, next(o["id"] for o in q["options"] if o["label"] == "Cat"))
    assert client.delete(path).is_success
    result = post(client, Q + "/sessions/" + session["id"] + "/submit")
    assert result["items"][0]["source"]["reference"]["page_number"] == 1
    assert result["items"][0]["source"]["row"] == 2
    assert result["incorrect_count"] == 1
