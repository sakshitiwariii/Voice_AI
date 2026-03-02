from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv
import os


class SummarizeRequest(BaseModel):
    text: str


class SummarizeResponse(BaseModel):
    summary: str


load_dotenv()  # load variables from .env at project root if present

app = FastAPI(title="Voice AI Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_client() -> OpenAI:
    # OPENAI_API_KEY should be set in the environment
    return OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


@app.post("/summarize", response_model=SummarizeResponse)
async def summarize(body: SummarizeRequest) -> SummarizeResponse:
    """
    Take the raw transcription text and return a concise, meaningful summary.
    Uses a small, inexpensive OpenAI model.
    """
    text = body.text.strip()
    if not text:
        return SummarizeResponse(summary="")

    client = get_client()

    completion = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {
                "role": "system",
                "content": (
                    "You summarize spoken conversations into short, clear notes. "
                    "Keep summaries concise but meaningful, 2–4 sentences max."
                ),
            },
            {
                "role": "user",
                "content": (
                    "Please summarize the following live speech transcript into a concise, "
                    "useful summary that captures the key points and decisions:\n\n"
                    f"{text}"
                ),
            },
        ],
        temperature=0.3,
        max_tokens=200,
    )

    summary_text = completion.choices[0].message.content.strip()
    return SummarizeResponse(summary=summary_text)


if __name__ == "__main__":
    import uvicorn

    host = os.getenv("BACKEND_HOST", "0.0.0.0")
    port = int(os.getenv("BACKEND_PORT", "8000"))

    uvicorn.run(app, host=host, port=port)

