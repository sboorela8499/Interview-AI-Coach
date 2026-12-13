import asyncio

import httpx
import pytest

from app.core.config import Settings
from app.core.errors import AppError
from app.services import groq_client


def run(monkeypatch, status, body):
    """Call the client against a canned HTTP response; return (result, requests seen)."""
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(status, json=body)

    real = httpx.AsyncClient
    monkeypatch.setattr(
        groq_client.httpx,
        "AsyncClient",
        lambda **kw: real(transport=httpx.MockTransport(handler), **kw),
    )
    monkeypatch.setattr(groq_client, "_BACKOFF", (0, 0))
    client = groq_client.GroqClient(Settings(groq_api_key="test"))
    return asyncio.run(client.complete("system", "user")), seen


def test_success_calls_groq(monkeypatch):
    text, seen = run(monkeypatch, 200, {"choices": [{"message": {"content": "{}"}}]})
    assert text == "{}"
    assert str(seen[0].url) == "https://api.groq.com/openai/v1/chat/completions"


def test_invalid_json_from_model_is_left_to_the_report_service(monkeypatch):
    text, _ = run(monkeypatch, 400, {"error": {"code": "json_validate_failed"}})
    assert text == ""


@pytest.mark.parametrize("status,code", [(429, "model_busy"), (401, "model_unavailable"),
                                         (404, "model_unavailable")])
def test_errors(monkeypatch, status, code):
    with pytest.raises(AppError) as e:
        run(monkeypatch, status, {"error": {}})
    assert e.value.code == code
