from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from pathlib import Path
from collections import Counter
import os
import re
import heapq
import requests


class SummarizeRequest(BaseModel):
    text: str


class SummarizeResponse(BaseModel):
    summary: str


ROOT_ENV = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(dotenv_path=ROOT_ENV, override=True)

OPENROUTER_API_KEY = (os.getenv("OPENROUTER_API_KEY") or "").strip()
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/auto")
USE_OPENROUTER = (
    os.getenv("USE_OPENROUTER", "true").lower() in ("1", "true", "yes")
    and bool(OPENROUTER_API_KEY)
)

app = FastAPI(title="Voice AI Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


_STOPWORDS = {
    "the",
    "a",
    "an",
    "and",
    "or",
    "but",
    "if",
    "in",
    "on",
    "for",
    "with",
    "to",
    "of",
    "at",
    "by",
    "is",
    "are",
    "was",
    "were",
    "it",
    "this",
    "that",
    "as",
    "be",
    "have",
    "has",
    "had",
    "i",
    "you",
    "he",
    "she",
    "they",
    "we",
    "them",
    "our",
    "your",
    "their",
}


def summarize_extractive(text: str, max_sentences: int = 4) -> str:
    cleaned = (text or "").strip()
    if not cleaned:
        return ""
    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    if len(sentences) <= max_sentences:
        return cleaned
    words = re.findall(r"\w+", cleaned.lower())
    freqs = Counter(w for w in words if w not in _STOPWORDS)
    scored = []
    for s in sentences:
        s_words = re.findall(r"\w+", s.lower())
        if not s_words:
            continue
        score = sum(freqs.get(w, 0) for w in s_words) / len(s_words)
        scored.append((score, s))
    if not scored:
        return cleaned
    top = heapq.nlargest(max_sentences, scored, key=lambda x: x[0])
    selected = {s for _, s in top}
    ordered = [s for s in sentences if s in selected]
    return " ".join(ordered)


def summarize_openrouter(text: str) -> str:
    cleaned = (text or "").strip()
    if not cleaned:
        return ""
    if not OPENROUTER_API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set on the server.")

    system_prompt = (
        "You summarize spoken conversations and meeting transcripts into short, "
        "clear notes. Focus on key points, decisions, and action items. "
        "Write 2–6 short sentences or bullet-style lines."
    )

    try:
        resp = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
                "HTTP-Referer": os.getenv("OPENROUTER_SITE_URL", "http://localhost:5173"),
                "X-Title": os.getenv("OPENROUTER_APP_NAME", "Voice Notes"),
            },
            json={
                "model": OPENROUTER_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": cleaned},
                ],
                "temperature": 0.2,
            },
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()
        choice = (data.get("choices") or [{}])[0]
        message = choice.get("message") or {}
        return (message.get("content") or "").strip()
    except Exception as e:
        raise RuntimeError(f"OpenRouter summarization failed: {e}") from e


@app.get("/health")
async def health():
    return {
        "ok": True,
        "summarizer": "openrouter" if USE_OPENROUTER else "extractive",
        "backend_port": os.getenv("BACKEND_PORT", "8000"),
    }


@app.post("/summarize", response_model=SummarizeResponse)
async def summarize(body: SummarizeRequest) -> SummarizeResponse:
    text = (body.text or "").strip()
    if not text:
        return SummarizeResponse(summary="")

    if USE_OPENROUTER:
        try:
            summary_text = summarize_openrouter(text)
        except RuntimeError as e:
            raise HTTPException(status_code=500, detail=str(e)) from e
    else:
        summary_text = summarize_extractive(text)

    return SummarizeResponse(summary=summary_text)


if __name__ == "__main__":
    import uvicorn

    host = os.getenv("BACKEND_HOST", "0.0.0.0")
    port = int(os.getenv("BACKEND_PORT", "8000"))

    uvicorn.run(app, host=host, port=port)

