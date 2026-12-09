"""Fetch and normalise RSS/Atom entries for a topic."""
from __future__ import annotations

import asyncio
import calendar
import re
from datetime import datetime, timezone
from urllib.parse import urlparse

import feedparser
import httpx
from bs4 import BeautifulSoup

UA = "Mozilla/5.0 (compatible; DailyHeadlines/1.0)"


def _clean(html: str) -> str:
    text = BeautifulSoup(html or "", "html.parser").get_text(" ")
    return re.sub(r"\s+", " ", text).strip()


def _source_name(feed_title: str | None, url: str) -> str:
    if feed_title:
        short = re.split(r"\s[-|–—:]\s|:", feed_title)[0].strip()
        if short:
            return short
    return urlparse(url).netloc.removeprefix("www.")


async def _get(client: httpx.AsyncClient, url: str) -> tuple[str, str | None]:
    try:
        resp = await client.get(url, timeout=10, follow_redirects=True)
        resp.raise_for_status()
        return url, resp.text
    except Exception:
        return url, None


async def fetch_topic(urls: list[str], max_age_hours: float = 36, per_feed: int = 30) -> list[dict]:
    async with httpx.AsyncClient(headers={"User-Agent": UA}) as client:
        results = await asyncio.gather(*(_get(client, u) for u in urls))

    now = datetime.now(timezone.utc)
    items: list[dict] = []
    for url, body in results:
        if not body:
            continue
        feed = feedparser.parse(body)
        source = _source_name(feed.feed.get("title"), url)
        for entry in feed.entries[:per_feed]:
            title = _clean(entry.get("title", ""))
            link = entry.get("link")
            if not title or not link:
                continue
            ts = entry.get("published_parsed") or entry.get("updated_parsed")
            published = datetime.fromtimestamp(calendar.timegm(ts), timezone.utc) if ts else now
            if (now - published).total_seconds() / 3600 > max_age_hours:
                continue
            items.append(
                {
                    "title": title,
                    "summary": _clean(entry.get("summary", ""))[:600],
                    "url": link,
                    "source": source,
                    "published": published,
                }
            )
    return items
