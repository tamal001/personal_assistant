# Gemini RAG Assistant (per-user) — FastAPI + PostgreSQL + pgvector

A text-only personal assistant service backed by **Gemini** for chat and embeddings, **FastAPI** for a REST API, **PostgreSQL/pgvector** for storage and retrieval. Retrieval is **per-user** across all of the user's conversations. **API key** auth is required.

## Features
- FastAPI REST endpoints: `/chat`, `/conversations/{id}`, `/search`, `/health`
- Per-user RAG using `pgvector` across all conversations owned by the authenticated user
- Gemini models: `gemini-1.5-pro` (chat) and `text-embedding-004` (768-dim embeddings)
- PostgreSQL via SQLAlchemy 2.0 (async) + `asyncpg`
- API-key auth via `X-API-Key` header (keys stored hashed with SHA-256)
- Simple packaging via `pyproject.toml` with an app entry point

## Prereqs
- Python 3.10+
- PostgreSQL running on `localhost:5432`
- `pgvector` extension available in the database

## Setup
```bash
python -m venv .venv && source .venv/bin/activate  # (Windows: .venv\Scripts\activate)
pip install -r requirements.txt

# Create DB & enable pgvector
createdb assistant
psql -d assistant -c "CREATE EXTENSION IF NOT EXISTS vector;"

# Configure env (optional; defaults are fine for localhost)
cp .env.example .env
export $(grep -v '^#' .env | xargs)  # Windows: set each var manually
```

## Create a user and API key
```bash
python -m scripts.create_user --name "Alice" --external-id alice123
# Copy and store the printed API key securely.
```

## Run
```bash
# Option 1: use the script entry point
python -m app

# Option 2: uvicorn directly
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Call the API
```bash
curl -s -X POST http://127.0.0.1:8000/chat \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key: <YOUR_API_KEY>' \
  -d '{"message": "Help me plan my day"}' | jq
```

- Retrieve a conversation:
```bash
curl -s http://127.0.0.1:8000/conversations/<CONVO_ID> \
  -H 'X-API-Key: <YOUR_API_KEY>' | jq
```

- Vector search your history:
```bash
curl -s -X POST http://127.0.0.1:8000/search \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key: <YOUR_API_KEY>' \
  -d '{"query": "meeting notes about budget", "top_k": 5}' | jq
```

## Notes
- This sample uses SHA-256 for API-key hashing to keep things simple. For production, consider using a stronger secret-management approach (e.g., rotate keys, store in a secrets manager, add rate limiting).
- The `/chat` endpoint performs per-user retrieval across all your messages for better personalization while preventing cross-user leakage.
- Replace model names if Google updates them.
- Add retries and logging for robustness in production.
