"""Kisan Saathi – FastAPI server: serves the voice UI and the /api endpoints."""

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import advisor, demo

app = FastAPI(title="Kisan Saathi")


class Turn(BaseModel):
    role: Literal["farmer", "saathi"]
    text: str = Field(max_length=2000)
    intent: str | None = None
    asking_follow_up: bool | None = None


class AskRequest(BaseModel):
    history: list[Turn] = Field(min_length=1)
    language: str = "hi-IN"
    home_mandi: str = "lasalgaon"


@app.get("/api/status")
def status():
    ai = advisor.key_is_set()
    return {
        "mode": "ai" if ai else "demo",
        "message": None if ai else "ANTHROPIC_API_KEY not set – running in demo mode (scripted answers).",
        "languages": list(advisor.LANGUAGES),
        "mandis": {k: v for k, v in advisor.MANDI["mandis"].items()},
    }


@app.post("/api/ask")
async def ask(req: AskRequest):
    if req.history[-1].role != "farmer" or not req.history[-1].text.strip():
        raise HTTPException(400, "Last turn must be the farmer's question.")
    history = [t.model_dump() for t in req.history[-12:]]

    if not advisor.key_is_set():
        result = demo.answer(history, req.language, req.home_mandi)
        return {**result, "mode": "demo"}

    try:
        result = await run_in_threadpool(advisor.ask, history, req.language, req.home_mandi)
    except advisor.AdvisorError as e:
        # AI unavailable (outage, rate limit, bad key): keep the farmer served with offline answers.
        result = demo.answer(history, req.language, req.home_mandi)
        return {**result, "mode": "offline", "notice": f"AI unavailable ({e}) – showing offline answer."}
    return {**result, "mode": "ai"}


app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="static")
