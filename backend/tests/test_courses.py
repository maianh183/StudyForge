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
