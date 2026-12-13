import json

import httpx
import pytest

from app.core.config import Settings
from app.core.errors import AppError, model_busy
from app.main import app
from app.negotiation.repository import NegotiationRepository
from app.negotiation.routes import get_language_model, get_repository, get_transcriber
from app.negotiation.scenarios import pick_ceiling
from app.negotiation.schemas import StartRequest
from app.negotiation.transcription import GroqTranscriber, spoken_text

BASE = "/api/v1/negotiations"
SETUP = {"scenario": "new_job", "role": "Backend engineer", "currency": "USD per year",
         "current_salary": 100000, "target_salary": 130000, "difficulty": "Medium"}
OTHER = {"X-Client-Id": "22222222-2222-2222-2222-222222222222"}


class FakeTranscriber:
    async def transcribe(self, filename, audio):
        return "" if audio == b"silence" else "I was hoping for 130,000."


@pytest.fixture
def api(client, groq):
    repository = NegotiationRepository(":memory:")
    app.dependency_overrides[get_repository] = lambda: repository
    app.dependency_overrides[get_language_model] = lambda: groq
    app.dependency_overrides[get_transcriber] = lambda: FakeTranscriber()
    return client


def turn(offer, status="open", reply="Let me see."):
    return json.dumps({"reply": reply, "offer": offer, "status": status})


def review(**changes):
    body = {
        "categories": {"preparation": 60, "anchoring": 70, "justification": 50, "confidence": 80, "closing": 40},
        "summary": "Good start.", "strengths": ["Asked"], "improvements": ["Give evidence"],
        "moments": [
            {"you_said": "I want more money", "try_instead": "Name a figure.", "why": "Anchors."},
            {"you_said": "never said this", "try_instead": "x", "why": "y"},
        ],
        "next_time": ["Pause after your ask"],
    }
    body.update(changes)
    return json.dumps(body)


def start(api, **changes):
    r = api.post(BASE, json={**SETUP, **changes})
    assert r.status_code == 201, r.json()
    return r.json()


def say(api, n, text="I want more money."):
    return api.post(f"{BASE}/{n['id']}/messages", json={"text": text})


def ceiling_of(api, n):
    return app.dependency_overrides[get_repository]().get(api.headers["X-Client-Id"], n["id"]).ceiling


def test_start_hides_the_budget_and_makes_an_opening_offer(api, groq):
    n = start(api)
    ceiling = ceiling_of(api, n)
    assert "ceiling" not in n and 100000 < n["offer"] < ceiling <= 130000
    assert n["messages"][0]["speaker"] == "them" and "Backend engineer" in n["messages"][0]["text"]
    assert n["turns_left"] == 8 and groq.calls == 0
    raise_talk = start(api, scenario="raise")
    assert raise_talk["offer"] == 100000 and raise_talk["counterpart"] == "Your manager"


@pytest.mark.parametrize("difficulty,low,high", [("Easy", 130000, 133000), ("Hard", 115000, 122500)])
def test_budget_depends_on_difficulty(difficulty, low, high):
    for _ in range(50):
        assert low <= pick_ceiling(StartRequest(**{**SETUP, "difficulty": difficulty})) <= high


def test_target_must_exceed_current(api):
    r = api.post(BASE, json={**SETUP, "target_salary": 90000})
    assert r.status_code == 422 and "higher than your current" in r.json()["error"]["message"]


def test_conversation_then_feedback(api, groq):
    n = start(api)
    ceiling = ceiling_of(api, n)
    groq.replies = [turn(ceiling, "agreed")]
    after = say(api, n).json()
    assert after["status"] == "agreed" and after["offer"] == ceiling and after["turns_left"] == 0
    assert say(api, n).json()["error"]["code"] == "negotiation_finished"

    groq.replies = [review()]
    done = api.post(f"{BASE}/{n['id']}/feedback").json()["feedback"]
    assert done["score"] == 60 and done["captured_percent"] == 100
    assert [m["you_said"] for m in done["moments"]] == ["I want more money"]
    calls = groq.calls
    assert api.post(f"{BASE}/{n['id']}/feedback").json()["feedback"] == done and groq.calls == calls


def test_offer_over_budget_or_lowered_is_rejected(api, groq):
    n = start(api)
    groq.replies = [turn(999999), turn(n["offer"] - 5000)]
    r = say(api, n)
    assert r.status_code == 502 and r.json()["error"]["code"] == "negotiation_invalid"
    assert api.get(f"{BASE}/{n['id']}").json()["messages"] == n["messages"]  # nothing saved


def test_busy_model_keeps_the_conversation_unchanged(api, groq):
    n = start(api)
    groq.replies = [model_busy()]
    assert say(api, n).status_code == 503
    assert len(api.get(f"{BASE}/{n['id']}").json()["messages"]) == 1


def test_meeting_ends_after_the_last_turn(api, groq):
    n = start(api)
    groq.replies = [turn(n["offer"]) for _ in range(8)]
    for _ in range(8):
        last = say(api, n).json()
    assert last["status"] == "ended" and len(last["messages"]) == 17


def test_feedback_needs_a_reply_and_ownership_is_enforced(api):
    n = start(api)
    assert api.post(f"{BASE}/{n['id']}/feedback").json()["error"]["code"] == "nothing_to_review"
    assert api.get(f"{BASE}/{n['id']}", headers=OTHER).status_code == 404


def audio(api, data=b"abc", name="reply.webm"):
    return api.post(f"{BASE}/transcribe", files={"file": (name, data)})


def test_transcribe(api):
    assert audio(api).json() == {"text": "I was hoping for 130,000."}
    assert audio(api, name="x.exe").status_code == 415
    assert audio(api, data=b"x" * (5 * 1024 * 1024 + 1)).status_code == 413
    assert audio(api, data=b"silence").json()["error"]["code"] == "no_speech"


@pytest.mark.anyio
@pytest.mark.parametrize("status,code", [(200, None), (429, "model_busy"), (401, "model_unavailable"), (400, "no_speech")])
async def test_groq_transcriber(status, code):
    def handler(request):
        assert request.url.path.endswith("/audio/transcriptions")
        assert b"whisper-large-v3-turbo" in request.read()
        return httpx.Response(status, json={"text": " hello "})

    transcriber = GroqTranscriber(Settings(groq_api_key="k"), httpx.MockTransport(handler))
    if code is None:
        assert await transcriber.transcribe("reply.webm", b"abc") == "hello"
    else:
        with pytest.raises(AppError) as e:
            await transcriber.transcribe("reply.webm", b"abc")
        assert e.value.code == code


def test_text_invented_from_silence_is_dropped():
    heard = {"text": "Thank you. I want 130.", "segments": [
        {"text": " Thank you.", "no_speech_prob": 0.9},
        {"text": " I want 130.", "no_speech_prob": 0.02},
    ]}
    assert spoken_text(heard) == "I want 130."
    assert spoken_text({"text": " hello "}) == "hello"
