import asyncio
import logging

import httpx

from app.core.config import Settings
from app.core.errors import AppError, model_busy, model_unavailable

log = logging.getLogger("app.groq")

_RETRYABLE = {408, 409, 425, 429, 500, 502, 503, 504, 529}
_BACKOFF = (1.0, 2.5)  # seconds before retry 1 and 2


class GroqClient:
    def __init__(self, settings: Settings):
        self._s = settings

    async def complete(self, system: str, user: str, temperature: float = 0.2) -> str:
        """Return the model's text. Raises AppError (503) when busy or unavailable."""
        if not self._s.groq_api_key:
            log.error("GROQ_API_KEY is not set")
            raise model_unavailable()

        payload = {
            "model": self._s.groq_model,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        headers = {"Authorization": f"Bearer {self._s.groq_api_key}"}
        url = f"{self._s.groq_base_url}/chat/completions"

        last: AppError = model_busy()
        async with httpx.AsyncClient(timeout=self._s.groq_timeout_seconds) as client:
            for attempt in range(len(_BACKOFF) + 1):
                try:
                    r = await client.post(url, json=payload, headers=headers)
                except (httpx.TimeoutException, httpx.TransportError) as e:
                    log.warning("Groq transport error: %s", type(e).__name__)
                    last = model_busy()
                else:
                    if r.status_code == 200:
                        try:
                            return r.json()["choices"][0]["message"]["content"] or ""
                        except (KeyError, IndexError, ValueError):
                            log.error("Unexpected Groq response shape")
                            last = model_busy()
                    elif r.status_code in (401, 403):
                        log.error("Groq rejected the API key (%s)", r.status_code)
                        raise model_unavailable()
                    elif r.status_code == 400 and "json_validate_failed" in r.text:
                        # The model's output wasn't valid JSON. The report service retries it.
                        return ""
                    elif r.status_code in _RETRYABLE:
                        log.warning("Groq returned %s", r.status_code)
                        last = model_busy()
                    else:
                        log.error("Groq returned %s: %s", r.status_code, r.text[:300])
                        raise model_unavailable()
                if attempt < len(_BACKOFF):
                    await asyncio.sleep(_BACKOFF[attempt])
        raise last
