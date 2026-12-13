import pytest

from tests.conftest import CODE

PICK = {"choice": 0}


def start(client, topic="Python", difficulty="Medium"):
    return client.post("/api/v1/interviews", json={"topic": topic, "difficulty": difficulty})


def test_full_flow_and_cap(client):
    r = start(client)
    assert r.status_code == 201
    body = r.json()
    sid = body["session_id"]
    assert body["question_number"] == 1 and body["max_questions"] == 6
    seen = [body["question"]["text"]]
    for n in range(2, 7):
        a = client.post(f"/api/v1/interviews/{sid}/answers", json=PICK).json()
        assert a["question_number"] == n and a["finished"] is False
        seen.append(a["question"]["text"])
    assert len(set(seen)) == 6
    last = client.post(f"/api/v1/interviews/{sid}/answers", json=PICK).json()
    assert last["finished"] is True and last["question"] is None
    again = client.post(f"/api/v1/interviews/{sid}/answers", json=PICK)
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "interview_finished"


@pytest.mark.parametrize(
    "payload",
    [
        {"topic": "", "difficulty": "Easy"},
        {"topic": "   ", "difficulty": "Easy"},
        {"topic": "a" * 81, "difficulty": "Easy"},
        {"topic": "Python", "difficulty": "Extreme"},
        {"topic": "Python"},
    ],
)
def test_start_validation(client, payload):
    r = client.post("/api/v1/interviews", json=payload)
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"


def test_unknown_topic_rejected(client):
    r = start(client, topic="Cooking")
    assert r.status_code == 422


def test_unknown_session(client):
    for r in (
        client.get("/api/v1/interviews/nope"),
        client.post("/api/v1/interviews/nope/answers", json=PICK),
        client.post("/api/v1/interviews/nope/report"),
    ):
        assert r.status_code == 404
        assert r.json()["error"]["code"] == "session_not_found"


def test_mcq_answer_validation(client):
    sid = start(client).json()["session_id"]
    url = f"/api/v1/interviews/{sid}/answers"
    for bad in ({}, {"choice": 4}, {"choice": -1}, {"choice": "1"}, CODE):
        assert client.post(url, json=bad).status_code == 422, bad


def test_code_answer_validation(client):
    sid = start(client, topic="DSA").json()["session_id"]
    url = f"/api/v1/interviews/{sid}/answers"
    for bad in (PICK, {"code": "  ", "language": "python"}, {"code": "x"},
                {"code": "x", "language": "ruby"}, {"code": "a" * 10001, "language": "java"}):
        assert client.post(url, json=bad).status_code == 422, bad
    assert client.post(url, json=CODE).status_code == 200


def test_question_shapes(client):
    mcq = start(client, topic="SQL").json()["question"]
    assert mcq["type"] == "mcq" and len(set(mcq["options"])) == 4 and mcq["starter"] is None
    code = start(client, topic="DSA").json()["question"]
    assert code["type"] == "code" and code["options"] is None
    assert set(code["starter"]) == {"python", "javascript", "java"}


def test_answers_hidden_until_finished(client):
    sid = start(client).json()["session_id"]
    url = f"/api/v1/interviews/{sid}"
    client.post(f"{url}/answers", json=PICK)
    state = client.get(url).json()
    assert state["question_number"] == 2 and state["answered"][0]["choice"] == 0
    assert state["answered"][0]["correct_choice"] is None
    assert state["answered"][0]["explanation"] is None
    assert "correct" not in state["question"]
    for _ in range(5):
        client.post(f"{url}/answers", json=PICK)
    done = client.get(url).json()["answered"]
    assert all(a["correct_choice"] is not None and a["explanation"] for a in done)
