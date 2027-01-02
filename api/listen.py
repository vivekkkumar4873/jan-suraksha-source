"""Voice questions for Sahayak. Needs ask.py and GEMINI_API_KEY."""
import os
import time

import httpx
from fastapi import HTTPException
from pydantic import BaseModel, Field

from ask import HITS, RULES


class Audio(BaseModel):
    audio: str = Field(min_length=100, max_length=1_500_000)  # base64 WAV
    language: str = "hi"


def setup(app):
    @app.post("/v1/voice-ask")
    def voice_ask(a: Audio):
        key = os.getenv("GEMINI_API_KEY", "").strip()
        if not key:
            raise HTTPException(503, "AI is not set up.")
        now = time.monotonic()
        HITS[:] = [t for t in HITS if now - t < 60]
        if len(HITS) >= 10:
            raise HTTPException(429, "Busy. Try again in a minute.")
        HITS.append(now)
        language = "Hindi" if a.language == "hi" else "English"
        task = (f"The audio is a spoken question in any language. First line: HEARD: then the question "
                f"written in {language}. Then answer it in {language}, following your rules. "
                f"If you cannot understand the audio, write only HEARD: followed by nothing.")
        for model in ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.8-flash"):
            try:
                r = httpx.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    headers={"x-goog-api-key": key}, timeout=30,
                    json={"systemInstruction": {"parts": [{"text": RULES}]},
                          "contents": [{"role": "user", "parts": [
                              {"text": task},
                              {"inlineData": {"mimeType": "audio/wav", "data": a.audio}}]}]})
                r.raise_for_status()
                parts = r.json()["candidates"][0]["content"]["parts"]
                text = "".join(p.get("text", "") for p in parts).replace("**", "").strip()
                first, _, answer = text.partition("\n")
                return {"heard": first.replace("HEARD:", "").strip(), "answer": answer.strip()}
            except Exception as error:
                print("Voice question problem:", model, type(error).__name__,
                      getattr(getattr(error, "response", None), "status_code", ""))
        raise HTTPException(502, "Could not understand right now.")
