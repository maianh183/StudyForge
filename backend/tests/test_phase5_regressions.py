from test_vocabulary import client as client
import pytest
from app.quiz.assessment import assess_question
from test_vocabulary import Q, answer, manual, post, start


def test_effective_languages(client):
    path = manual(client, [("猫", ["ねこ"], ["mèo"])])
    explicit = post(
        client, path + "/entries", dict(word="犬", meanings=["chó"], source_language="ja", meaning_language="vi")
    )
    session = start(client, path, directions=["WORD_TO_MEANING"])
    for i, x in enumerate(["mèo", "chó"]):
        answer(client, session, i, x)
    url = Q + "/sessions/" + session["id"]
    previous = post(client, url + "/submit")
    assert previous["correct_count"] == 2
    assert client.put(path, json=dict(name="Changed", meaning_language="English")).is_success
    assert [x["entry_id"] for x in client.get(path + "/mastery").json()] == [explicit["id"]]
    assert client.get(url + "/results").json() == previous


def test_sensitive_pool(client):
    path = manual(client, [("Go", [], ["Ngôn ngữ"]), ("go", [], ["đi"]), ("C", [], ["API"]), ("c", [], ["api"])])
    config = dict(directions=["WORD_TO_MEANING"], case_sensitive=True)
    session = start(client, path, **config)
    answer(client, session, 0, "đi")
    assert post(client, Q + "/sessions/" + session["id"] + "/submit")["incorrect_count"] == 1
    choice = start(client, path, format="choice", **config)
    assert {o["label"] for o in choice["questions"][2]["options"]} == {"API", "api", "đi", "Ngôn ngữ"}


@pytest.mark.parametrize(
    "idx,value",
    [
        (1, [{}]),
        (1, [["red"]]),
        (1, ["unknown"]),
        (1, ["red", "red"]),
        (5, True),
        (5, "NaN"),
        (5, "inf"),
        (3, 42),
        (4, [{}]),
        (4, ["one"]),
        (0, "bad"),
    ],
)
def test_invalid_answer(client, idx, value):
    quiz = post(client, Q + "/synthetic")
    session = post(client, Q + "/definitions/" + quiz["id"] + "/sessions", {"mode": "ASSESSMENT"})
    path = Q + "/sessions/" + session["id"]
    res = client.post(
        path + "/answers", json=dict(session_question_id=session["questions"][idx]["id"], answer=value)
    )
    assert res.status_code in (400, 422)
    assert post(client, path + "/submit")["unanswered_count"] == 6


def test_defensive_assessment():
    assert assess_question("NUMERICAL", {"correct": 1}, True, 1).status == "INCORRECT"
    assert assess_question("MULTIPLE_CHOICE", {"correct_option_ids": ["a"]}, [{}], 1).status == "INCORRECT"
