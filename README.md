# Daily Headlines

Pick your interests once, then get a short, ranked daily briefing where every story is a single line.

## How it works

1. **Collect.** Live RSS feeds per topic (`app/config.py`) are fetched in parallel.
2. **Group.** A sentence-transformer (`all-MiniLM-L6-v2`) embeds each article. Articles about the same story are clustered, so you see one headline, not five copies.
3. **Rank.** Stories score higher when more outlets cover them and when they are fresh.
4. **Shorten.** A seq2seq transformer (`distilbart-xsum-12-3`) rewrites long titles into one short line.
5. **Guard.** A generated headline is kept only if its numbers appear in the source, its words overlap the source, and its embedding is close to the source. Otherwise the original title is used, so the model cannot invent facts.

Interests are stored in the browser (`localStorage`). Results are cached on the server for 15 minutes.

## Run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --port 8000
```

Open http://localhost:8000. The first start downloads about 1.5 GB of models, then they are cached. CPU is enough.

## Configuration (environment variables)

| Variable | Default | Purpose |
|---|---|---|
| `EMBED_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Clustering and faithfulness model |
| `SUMMARIZER_MODEL` | `sshleifer/distilbart-xsum-12-3` | Headline writer |
| `CLUSTER_THRESHOLD` | `0.72` | Higher means stricter grouping |
| `FAITHFUL_FLOOR` | `0.5` | Higher means more fallbacks to original titles |
| `HEADLINES_NO_MODELS` | unset | Set to `1` to skip transformers (token-overlap fallback, original titles) |

## API

- `GET /api/topics`
- `POST /api/headlines` with `{"topics": ["ai", "india"], "per_topic": 5}`

## Add a topic

Add an entry to `TOPICS` in `app/config.py` with a label, emoji and RSS URLs. The UI picks it up automatically.
