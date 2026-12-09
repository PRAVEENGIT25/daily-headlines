"""FastAPI server: /api/topics, /api/headlines, and the static front end."""
from __future__ import annotations

import asyncio
import time
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import feeds, nlp
from .config import TOPICS

CACHE_TTL = 15 * 60
STATIC = Path(__file__).resolve().parent.parent / "static"

_cache: dict[tuple[str, int], tuple[float, list[dict]]] = {}
_topic_locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
_model_lock = asyncio.Lock()  # serialise transformer inference


@asynccontextmanager
async def lifespan(_: FastAPI):
    asyncio.create_task(run_in_threadpool(nlp.warmup))  # load models without blocking startup
    yield


app = FastAPI(title="Daily Headlines", lifespan=lifespan)


class HeadlineRequest(BaseModel):
    topics: list[str] = Field(min_length=1, max_length=len(TOPICS))
    per_topic: int = Field(default=5, ge=1, le=10)


async def _topic_headlines(topic: str, per_topic: int) -> list[dict]:
    key = (topic, per_topic)
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < CACHE_TTL:
        return hit[1]
    async with _topic_locks[topic]:
        hit = _cache.get(key)
        if hit and time.time() - hit[0] < CACHE_TTL:
            return hit[1]
        items = await feeds.fetch_topic(TOPICS[topic]["feeds"])
        async with _model_lock:
            result = await run_in_threadpool(nlp.build_headlines, items, per_topic)
        _cache[key] = (time.time(), result)
        return result


@app.get("/api/topics")
async def list_topics():
    return [{"id": k, "label": v["label"], "emoji": v["emoji"]} for k, v in TOPICS.items()]


@app.post("/api/headlines")
async def headlines(req: HeadlineRequest):
    unknown = [t for t in req.topics if t not in TOPICS]
    if unknown:
        raise HTTPException(422, f"Unknown topics: {', '.join(unknown)}")
    topics = list(dict.fromkeys(req.topics))
    results = await asyncio.gather(*(_topic_headlines(t, req.per_topic) for t in topics))
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "sections": [
            {"topic": t, "label": TOPICS[t]["label"], "emoji": TOPICS[t]["emoji"], "headlines": r}
            for t, r in zip(topics, results)
        ],
    }


@app.get("/api/health")
async def health():
    return {"ok": True}


@app.get("/")
async def index():
    return FileResponse(STATIC / "index.html")


app.mount("/", StaticFiles(directory=STATIC), name="static")
