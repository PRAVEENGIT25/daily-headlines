"""Transformer pipeline.

1. Sentence-embedding model (MiniLM) groups articles that cover the same story.
2. Stories are ranked by how many outlets cover them and how fresh they are.
3. A seq2seq summariser (DistilBART-XSum) rewrites long titles into short headlines.
4. A faithfulness guard (numbers, word overlap, embedding similarity) rejects any
   generated headline that drifts from the source, falling back to the original title.

If the models cannot be loaded (or HEADLINES_NO_MODELS=1) everything degrades gracefully:
token-overlap clustering and original titles.
"""
from __future__ import annotations

import hashlib
import logging
import math
import os
import re
from datetime import datetime, timezone
from functools import lru_cache

import numpy as np

log = logging.getLogger("headlines.nlp")

EMBED_MODEL = os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
SUM_MODEL = os.getenv("SUMMARIZER_MODEL", "sshleifer/distilbart-xsum-12-3")
USE_MODELS = os.getenv("HEADLINES_NO_MODELS") != "1"
CLUSTER_THRESHOLD = float(os.getenv("CLUSTER_THRESHOLD", "0.72"))
FAITHFUL_FLOOR = float(os.getenv("FAITHFUL_FLOOR", "0.5"))
MAX_WORDS = 14


@lru_cache(maxsize=1)
def _embedder():
    if not USE_MODELS:
        return None
    try:
        from sentence_transformers import SentenceTransformer

        return SentenceTransformer(EMBED_MODEL)
    except Exception as exc:  # pragma: no cover - environment dependent
        log.warning("Embedding model unavailable (%s); using token-overlap fallback", exc)
        return None


@lru_cache(maxsize=1)
def _seq2seq():
    if not USE_MODELS:
        return None
    try:
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        tok = AutoTokenizer.from_pretrained(SUM_MODEL)
        model = AutoModelForSeq2SeqLM.from_pretrained(SUM_MODEL).eval()
        return tok, model
    except Exception as exc:  # pragma: no cover - environment dependent
        log.warning("Summariser unavailable (%s); keeping original titles", exc)
        return None


def warmup() -> None:
    _embedder()
    _seq2seq()


def _embed(texts: list[str]):
    model = _embedder()
    if model is None:
        return None
    return np.asarray(model.encode(texts, normalize_embeddings=True, batch_size=32, show_progress_bar=False))


_WORD = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> set[str]:
    return {w for w in _WORD.findall(text.lower()) if len(w) > 2}


def _similarity(items: list[dict]):
    texts = [f"{i['title']}. {i['summary'][:200]}" for i in items]
    emb = _embed(texts)
    if emb is not None:
        return emb @ emb.T, CLUSTER_THRESHOLD
    toks = [_tokens(i["title"]) for i in items]
    n = len(items)
    sim = np.eye(n)
    for a in range(n):
        for b in range(a + 1, n):
            union = len(toks[a] | toks[b])
            sim[a, b] = sim[b, a] = len(toks[a] & toks[b]) / union if union else 0.0
    return sim, 0.4


def _cluster(sim, order: list[int], threshold: float) -> list[list[int]]:
    clusters: list[list[int]] = []
    for i in order:
        for c in clusters:
            if float(np.mean(sim[i, c])) >= threshold:
                c.append(i)
                break
        else:
            clusters.append([i])
    return clusters


def _first_sentence(text: str) -> str:
    text = re.split(r"(?<=[.!?])\s", text.strip())[0]
    return text.rstrip(". ").strip()


def _faithful(gen: str, item: dict) -> bool:
    source = f"{item['title']}. {item['summary']}"
    n_words = len(gen.split())
    if n_words < 3 or n_words > MAX_WORDS + 4:
        return False
    source_l = source.lower()
    for number in re.findall(r"\d[\d,.]*", gen):
        if number.rstrip(".,") not in source_l:
            return False
    gen_tokens = _tokens(gen)
    if gen_tokens and len(gen_tokens & _tokens(source)) / len(gen_tokens) < 0.5:
        return False
    emb = _embed([gen, source])
    if emb is not None and float(emb[0] @ emb[1]) < FAITHFUL_FLOOR:
        return False
    return True


def _shorten(items: list[dict]) -> list[str]:
    headlines = [i["title"] for i in items]
    pack = _seq2seq()
    if pack is None:
        return headlines
    todo = [k for k, i in enumerate(items) if len(i["title"].split()) > MAX_WORDS]
    if not todo:
        return headlines

    import torch

    tok, model = pack
    texts = [f"{items[k]['title']}. {items[k]['summary']}"[:1500] for k in todo]
    enc = tok(texts, return_tensors="pt", padding=True, truncation=True, max_length=512)
    with torch.no_grad():
        ids = model.generate(
            **enc, max_new_tokens=28, min_new_tokens=8, num_beams=4, no_repeat_ngram_size=3, early_stopping=True
        )
    for k, generated in zip(todo, tok.batch_decode(ids, skip_special_tokens=True)):
        candidate = _first_sentence(generated)
        if _faithful(candidate, items[k]):
            headlines[k] = candidate
    return headlines


def build_headlines(items: list[dict], limit: int = 5) -> list[dict]:
    if not items:
        return []

    seen: set[str] = set()
    unique = []
    for it in items:
        key = re.sub(r"\W+", " ", it["title"].lower()).strip()
        if key not in seen:
            seen.add(key)
            unique.append(it)
    items = unique

    sim, threshold = _similarity(items)
    order = sorted(range(len(items)), key=lambda i: items[i]["published"], reverse=True)
    clusters = _cluster(sim, order, threshold)

    now = datetime.now(timezone.utc)
    scored = []
    for c in clusters:
        sources = sorted({items[i]["source"] for i in c})
        newest = max(items[i]["published"] for i in c)
        age_h = max((now - newest).total_seconds() / 3600, 0.0)
        score = 0.6 * min(len(sources), 5) / 5 + 0.4 * math.exp(-age_h / 12)
        rep = max(c, key=lambda i: float(np.mean(sim[i, c])))  # medoid = most representative article
        scored.append((score, rep, sources))
    scored.sort(key=lambda s: s[0], reverse=True)

    top = scored[:limit]
    headlines = _shorten([items[rep] for _, rep, _ in top])

    out = []
    for (score, rep, sources), headline in zip(top, headlines):
        it = items[rep]
        out.append(
            {
                "id": hashlib.sha1(it["url"].encode()).hexdigest()[:10],
                "headline": headline,
                "original_title": it["title"],
                "source": it["source"],
                "url": it["url"],
                "published": it["published"].isoformat(),
                "coverage": len(sources),
                "sources": sources[:4],
            }
        )
    return out
