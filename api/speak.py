"""AI voice for Sahayak. Uses GEMINI_API_KEY."""
import base64
import io
import os
import re
import time
import wave

import httpx
from fastapi import HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

HITS, CACHE = [], {}
VOICES = ("Kore", "Aoede", "Charon", "Puck")


class Speech(BaseModel):
    text: str = Field(min_length=2, max_length=1800)
    voice: str = "Kore"


def setup(app):
    @app.post("/v1/speak")
    def speak(s: Speech):
        key = os.getenv("GEMINI_API_KEY", "").strip()
        if not key or s.voice not in VOICES:
            raise HTTPException(503, "Voice is unavailable.")
        saved = (s.voice, s.text)
        if saved in CACHE:
            return Response(CACHE[saved], media_type="audio/wav")
        now = time.monotonic()
        HITS[:] = [t for t in HITS if now - t < 60]
        if len(HITS) >= 5:
            raise HTTPException(429, "Busy. Try again in a minute.")
        HITS.append(now)
        for model in ("gemini-3.8-flash-lite-tts", "gemini-3.8-flash-tts"):
            try:
                r = httpx.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    headers={"x-goog-api-key": key}, timeout=60,
                    json={"contents": [{"role": "user", "parts": [{"text": s.text}]}],
                          "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {
                              "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": s.voice}}}}})
                r.raise_for_status()
                part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
                audio = base64.b64decode(part["data"])
                if not audio.startswith(b"RIFF"):  # raw sound: add a WAV header
                    rate = re.search(r"rate=(\d+)", part.get("mimeType", ""))
                    out = io.BytesIO()
                    with wave.open(out, "wb") as w:
                        w.setnchannels(1)
                        w.setsampwidth(2)
                        w.setframerate(int(rate.group(1)) if rate else 24000)
                        w.writeframes(audio)
                    audio = out.getvalue()
                if len(CACHE) >= 20:
                    CACHE.pop(next(iter(CACHE)))
                CACHE[saved] = audio
                return Response(audio, media_type="audio/wav")
            except Exception as error:
                print("Voice problem:", model, type(error).__name__,
                      getattr(getattr(error, "response", None), "status_code", ""))
        raise HTTPException(502, "Voice is unavailable.")
