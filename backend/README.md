# MediaRec Backend

FastAPI backend for the MediaRec multi-domain recommendation system.

## Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
```

## Run

```bash
uvicorn app.main:app --reload
```

API runs at **http://127.0.0.1:8000**. Docs: **http://127.0.0.1:8000/docs**.

## Endpoints (stub)

- `GET /health` — health check
- `GET /domains` — list domains (games, movies, tv)
- `GET /items/search?domain=...&q=...` — search items
- `POST /profile/like` — record a like (body: `item_id`, `domain`)
- `POST /recommend` — get recommendations (body: `domain`, `liked_item_ids`)
