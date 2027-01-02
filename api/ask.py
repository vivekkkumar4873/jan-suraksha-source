"""Live AI answers for Sahayak. Needs GEMINI_API_KEY in Render."""
import os
import time

import httpx
from fastapi import HTTPException
from pydantic import BaseModel, Field

RULES = """You are Sahayak, a disaster safety helper in an app for people in India.
Answer only about natural disasters, accidents, preparedness and basic first aid. Politely refuse other topics.
Use very simple words. At most 220 words, no tables, no markdown.
For a safety question, use exactly these four markers, each on its own line and never translated:
[NOW]
3 or 4 first steps in order, one per line
[DO]
3 to 5 points, one per line
[DONT]
3 or 4 points, one per line
[HELP]
1 or 2 lines on when to get help
Do not number lines or add bullets. If you refuse, reply in one plain sentence without markers.
If life may be in danger, start by saying: call 112.
You cannot see live events. Never invent alerts, predictions or phone numbers other than 112, 101 and 108.
For current warnings, point to the My Alerts page or sachet.ndma.gov.in. Never say help has been sent.
If unsure, say so."""

HITS = []


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=300)
    language: str = "en"


def setup(app):
    @app.post("/v1/ask")
    def ask(q: Question):
        key = os.getenv("GEMINI_API_KEY", "").strip()
        if not key:
            raise HTTPException(503, "AI is not set up.")
        now = time.monotonic()
        HITS[:] = [t for t in HITS if now - t < 60]
        if len(HITS) >= 10:
            raise HTTPException(429, "Busy. Try again in a minute.")
        HITS.append(now)
        language = "Hindi" if q.language == "hi" else "English"
        # If one model is busy, try the next one.
        models = [os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
                  "gemini-3.1-flash-lite", "gemini-3.8-flash", "gemini-3.5-flash-lite"]
        for number, model in enumerate(models):
            try:
                r = httpx.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    headers={"x-goog-api-key": key}, timeout=20,
                    json={"systemInstruction": {"parts": [{"text": f"{RULES}\nReply in {language}."}]},
                          "contents": [{"role": "user", "parts": [{"text": q.question}]}]})
                r.raise_for_status()
                parts = r.json()["candidates"][0]["content"]["parts"]
                text = "".join(p.get("text", "") for p in parts).strip()
                if text:
                    return {"answer": text.replace("**", "")}
            except Exception as error:
                print("AI problem:", model, type(error).__name__,
                      getattr(getattr(error, "response", None), "status_code", ""))
            if number < len(models) - 1:
                time.sleep(1)
        raise HTTPException(502, "AI answer is unavailable.")
