from test_vocabulary import client as client, post
from app.ai.context import chunks
from app.courses.api import Outline
import pytest
from fastapi import HTTPException

C = "/api/courses"
TEXT = "# 日本語\n猫 means mèo.\nQ: What is cat in Japanese?\nA) 猫\nB) 犬\nAnswer: A\nExplanation: 猫 means cat.\nQ: Give a synonym.\n# Math\n$x^2$"


def document(client, text=TEXT):
    return post(client, "/api/documents/paste", dict(display_name="Notes", text=text))["document"]["id"]


def proposal(client, **kw):
    return post(client, C, dict(title="Test", documents=[document(client)], **kw))


def approve(client, d):
    r = client.put(C + "/" + d["id"], json={**{k: d[k] for k in ("title", "description", "objectives", "version", "chapters")}, "approve": True})
    assert r.status_code == 200, r.text
    return r.json()


def setup_course(client):
    d = approve(client, proposal(client))
    return C + "/" + d["id"], d["chapters"][0]


def test_outline(client):
    d = proposal(client)
    assert [x["title"] for x in d["chapters"]] == ["日本語", "Math"]
    assert d["id"] == proposal(client)["id"]
    path = C + "/" + d["id"]
    d["chapters"].reverse()
    d["chapters"][0]["lessons"][0]["title"] = "Numbers"
    final = approve(client, d)
    assert final["chapters"][0]["lessons"][0]["title"] == "Numbers"
    assert client.get(C + "?search=tes").json()[0]["lesson_count"] == 2
    doc = "/api/documents/" + next(iter(d["documents"]))
    assert client.delete(doc).status_code == 409
    assert client.delete(path).status_code == 200
    assert client.delete(doc).status_code == 204


def test_invalid_source(client, monkeypatch):
    d = proposal(client)
    d["chapters"][0]["lessons"][0]["sources"] = ["missing"]
    assert client.put(C + "/" + d["id"], json={k: d[k] for k in ("title", "description", "objectives", "version", "chapters")}).status_code == 422
    monkeypatch.setattr(Outline, "mock", staticmethod(lambda data: {"chapters": d["chapters"]}))
    assert client.post(C, json=dict(title="Different", documents=list(d["documents"]))).status_code == 422


def test_multiple_and_chunking(client):
    d = post(client, C, dict(title="Two", documents=[document(client), document(client, "Other\n$x^2$")]))
    assert len(d["chapters"]) == 3 and len(d["overlap"]) == 2
    with pytest.raises(HTTPException):
        list(chunks(d["sources"], 2))


def test_lesson_history(client):
    path, ch = setup_course(client)
    url = path + "/lessons/" + ch["lessons"][0]["id"]
    d = post(client, url, {})
    assert post(client, url, {}) == client.get(path).json()
    draft = d["chapters"][0]["lessons"][0]["draft"]
    content = draft["content"]
    assert "猫" in content["explanation"]
    assert client.put(url, json=dict(version=d["version"], content={**content, "sources": ["other"]})).status_code == 422
    content["explanation"] = "My edit"
    saved = client.put(url, json=dict(version=d["version"], content=content)).json()
    assert client.put(url, json=dict(version=d["version"], content=content)).status_code == 409
    assert client.put(url, json=dict(version=saved["version"], complete=True)).json()["completed"] == 1
    d = post(client, url, {"regenerate": True})
    lesson = d["chapters"][0]["lessons"][0]
    assert lesson["current"]["edited"] and lesson["draft"]["job"] != draft["job"]
    new = client.put(url, json=dict(version=d["version"], content=lesson["draft"]["content"])).json()
    assert new["chapters"][0]["lessons"][0]["history"][0]["content"]["explanation"] == "My edit"


def review(client, path, c, index=0):
    item = c["exercises"][index]
    return post(client, path + "/exercises/" + item["id"], dict(version=c["version"], approve=True, question=item["question"]))


def test_extraction_and_quiz(client):
    from test_vocabulary import answer, Q

    path, ch = setup_course(client)
    route = path + "/chapters/" + ch["id"] + "/extract"
    d = post(client, route)
    assert len(post(client, route)["exercises"]) == 2
    first, second = d["exercises"]
    assert first["question"]["options"][0] == dict(id="A", label="猫")
    assert first["question"]["explanation"] == "猫 means cat."
    assert second["key_state"] == "MISSING"
    assert client.post(path + "/exercises/" + second["id"], json=dict(version=d["version"], approve=True, question=second["question"])).status_code == 422
    d = review(client, path, d)
    d["exercises"][1]["question"]["answer_spec"] = {"accepted_answers": ["mèo"]}
    assert review(client, path, d, 1)["exercises"][1]["key_state"] == "USER_SUPPLIED"
    config = dict(count=1, mode="ASSESSMENT", chapter=ch["id"])
    quiz = post(client, path + "/quizzes", config)
    assert quiz == post(client, path + "/quizzes", config)
    session = post(client, Q + "/definitions/" + quiz["quiz_id"] + "/sessions", {"mode": "ASSESSMENT"})
    assert "answer_spec" not in str(session)
    answer(client, session, 0, "A")
    url = Q + "/sessions/" + session["id"]
    result = post(client, url + "/submit")
    assert result["percentage"] == 100 and result["items"][0]["source"]["origin"] == "SOURCE_EXTRACTED"
    client.delete(path)
    assert client.get(url + "/results").json() == result


def supplemental(client, path, ch, types):
    return post(client, path + "/chapters/" + ch["id"] + "/generate", dict(types=types, count=len(types), difficulty="easy"))


def test_supported_exercises(client):
    from app.courses.producers import Kind

    path, ch = setup_course(client)
    d = supplemental(client, path, ch, list(Kind.__args__))
    assert len(d["exercises"]) == 9
    for i in range(9):
        d = review(client, path, d, i)
    assert post(client, path + "/quizzes", dict(count=9, mode="PRACTICE"))["quiz_id"]
    assert client.post(path + "/quizzes", json=dict(count=10, mode="PRACTICE")).status_code == 422


def test_batched_outline(client):
    doc = document(client, "# Topic\n" + "\n".join(str(i) + "x" * 500 for i in range(55)))
    d = post(client, C, dict(title="Batch", documents=[doc]))
    assert len(d["jobs"]) > 1
    assert [s for ch in d["chapters"] for lesson in ch["lessons"] for s in lesson["sources"]] == [b["id"] for b in d["sources"]]
    assert d["id"] == post(client, C, dict(title="Batch", documents=[doc]))["id"]


@pytest.mark.parametrize(
    "kind,key",
    [
        ("MULTIPLE_CHOICE", {"correct_option_ids": [{}]}),
        ("FILL_IN_THE_BLANK", {"blanks": [{"accepted_answers": [[]]}]}),
        ("SHORT_ANSWER", {"accepted_answers": [1]}),
        ("NUMERICAL", {"correct": 1, "tolerance": False}),
    ],
)
def test_bad_question_contract(kind, key):
    from app.quiz.schemas import QuestionCreate

    with pytest.raises(ValueError):
        QuestionCreate(question_type=kind, prompt="Check", answer_spec=key, options=[dict(id="A", label="A"), dict(id="B", label="B")])
