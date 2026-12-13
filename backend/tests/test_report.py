import json

from app.core.errors import model_busy, model_unavailable
from app.services.question_bank import DATA_FILE

GOOD = json.dumps(
    {"score": 72, "strengths": ["a"], "improvements": ["b"], "revise_topics": ["c"]}
)


def report(client, sid):
    return client.post(f"/api/v1/interviews/{sid}/report")


def test_report_too_early(client):
    sid = client.post("/api/v1/interviews", json={"topic": "SQL", "difficulty": "Easy"}).json()[
        "session_id"
    ]
    r = report(client, sid)
    assert r.status_code == 409 and r.json()["error"]["code"] == "interview_not_finished"


def test_report_ok_and_idempotent(client, groq, finished_session):
    groq.replies = [GOOD]
    r = report(client, finished_session)
    assert r.status_code == 200
    assert r.json() == {
        "score": 72,
        "verdict": "Pass",
        "strengths": ["a"],
        "improvements": ["b"],
        "revise_topics": ["c"],
    }
    assert report(client, finished_session).json()["score"] == 72
    assert groq.calls == 1  # second call served from the database


def test_verdict_is_derived_and_score_clamped(client, groq, finished_session):
    groq.replies = ['{"score": 250, "strengths": [], "improvements": [], "revise_topics": []}']
    r = report(client, finished_session).json()
    assert r["score"] == 100 and r["verdict"] == "Pass"


def test_fail_verdict(client, groq, finished_session):
    groq.replies = ['{"score": 59, "strengths": [], "improvements": [], "revise_topics": []}']
    assert report(client, finished_session).json()["verdict"] == "Fail"


def test_json_wrapped_in_code_fence(client, groq, finished_session):
    groq.replies = ["```json\n" + GOOD + "\n```"]
    assert report(client, finished_session).status_code == 200


def test_invalid_json_retries_once_then_succeeds(client, groq, finished_session):
    groq.replies = ["not json at all", GOOD]
    assert report(client, finished_session).status_code == 200
    assert groq.calls == 2


def test_invalid_json_twice_gives_502_and_can_retry(client, groq, finished_session):
    groq.replies = ["nope", '{"score": "high"}']
    r = report(client, finished_session)
    assert r.status_code == 502 and r.json()["error"]["code"] == "report_invalid"
    groq.replies = [GOOD]
    assert report(client, finished_session).status_code == 200


def test_model_busy(client, groq, finished_session):
    groq.replies = [model_busy()]
    r = report(client, finished_session)
    assert r.status_code == 503 and r.json()["error"]["code"] == "model_busy"


def test_model_unavailable_hides_details(client, groq, finished_session):
    groq.replies = [model_unavailable()]
    r = report(client, finished_session)
    assert r.status_code == 503 and r.json()["error"]["code"] == "model_unavailable"


def test_mcq_is_marked_without_the_model(client, groq):
    body = client.post("/api/v1/interviews", json={"topic": "Java", "difficulty": "Hard"}).json()
    sid = body["session_id"]
    data = json.load(open(DATA_FILE))["Java"]["Hard"]
    correct = {entry[0]: entry[1][0] for entry in data}
    for i, q in enumerate(body["questions"]):
        right = q["options"].index(correct[q["text"]])
        choice = right if i < 4 else (right + 1) % 4
        client.post(f"/api/v1/interviews/{sid}/answers", json={"choice": choice})
    r = report(client, sid).json()
    assert (r["score"], r["verdict"]) == (67, "Pass")
    assert len(r["strengths"]) == 4 and len(r["improvements"]) == 2
    assert groq.calls == 0
