"""Speech to text."""

import logging
from typing import Protocol

import httpx

from app.core.config import Settings
from app.core.errors import AppError, model_busy, model_unavailable

log = logging.getLogger("app.transcription")

MODEL = "whisper-large-v3-turbo"
MAX_AUDIO_BYTES = 5 * 1024 * 1024
AUDIO_TYPES = {"webm", "mp4", "m4a", "ogg", "wav", "mp3"}
_NO_SPEECH = 0.6  # above this, "words" are usually invented from silence or noise


class Transcriber(Protocol):
    async def transcribe(self, filename: str, audio: bytes) -> str: ...


def check_audio(filename: str, audio: bytes) -> str:
    """Return a safe file name, or raise."""
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if extension not in AUDIO_TYPES:
        raise AppError(415, "unsupported_audio", "That audio format isn't supported.")
    if len(audio) > MAX_AUDIO_BYTES:
        raise AppError(413, "audio_too_large", "That recording is too long.")
    if not audio:
        raise AppError(422, "no_speech", "The recording was empty. Try again.")
    return f"reply.{extension}"


def spoken_text(result: dict) -> str:
    segments = result.get("segments")
    if not segments:
        return str(result.get("text", "")).strip()
    return "".join(
        str(s.get("text", "")) for s in segments if s.get("no_speech_prob", 0) <= _NO_SPEECH
    ).strip()


class GroqTranscriber:
    def __init__(self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None):
        self._s = settings
        self._transport = transport

    async def transcribe(self, filename: str, audio: bytes) -> str:
        if not self._s.groq_api_key:
            log.error("GROQ_API_KEY is not set")
            raise model_unavailable()
        try:
            async with httpx.AsyncClient(timeout=self._s.groq_timeout_seconds, transport=self._transport) as client:
                r = await client.post(
                    f"{self._s.groq_base_url}/audio/transcriptions",
                    headers={"Authorization": f"Bearer {self._s.groq_api_key}"},
                    data={"model": MODEL, "language": "en", "response_format": "verbose_json", "temperature": "0"},
                    files={"file": (filename, audio)},
                )
        except (httpx.TimeoutException, httpx.TransportError):
            raise model_busy()
        if r.status_code == 200:
            return spoken_text(r.json())
        if r.status_code == 429 or r.status_code >= 500:
            raise model_busy()
        log.error("Groq transcription returned %s: %s", r.status_code, r.text[:300])
        if r.status_code == 400:
            raise AppError(422, "no_speech", "We couldn't understand that recording. Try again.")
        raise model_unavailable()
