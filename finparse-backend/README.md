# FinParse Backend

SMS-based money management REST API built with FastAPI.

## Tech Stack

- **FastAPI** — async REST API framework
- **PostgreSQL 16** — primary database (async via SQLAlchemy 2.0 + asyncpg)
- **Redis 7** — caching and rate limiting
- **Alembic** — database migrations
- **JWT RS256** — asymmetric key authentication
- **spaCy + GPT-4o-mini** — layered SMS parsing engine

## Quick Start

### 1. Prerequisites

- Docker & Docker Compose
- Python 3.11+ (for local development)

### 2. Environment Setup

```bash
cp .env.example .env
```

### 3. Generate JWT Keys

```bash
mkdir -p keys
openssl genrsa -out keys/private.pem 2048
openssl rsa -in keys/private.pem -pubout -out keys/public.pem
```

### 4. Run with Docker Compose

```bash
docker-compose up --build
```

This starts:
- **API** at http://localhost:8000
- **PostgreSQL** at localhost:5432
- **Redis** at localhost:6379
- **Adminer** (DB UI) at http://localhost:8080

### 5. Verify

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "success": true,
  "data": {
    "status": "healthy",
    "environment": "development",
    "checks": {
      "database": "connected",
      "redis": "connected"
    }
  }
}
```

### 6. Local Development (without Docker)

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -e ".[dev]"
python -m spacy download en_core_web_sm
uvicorn app.main:app --reload
```

### 7. Run Tests

```bash
pytest -v
```

## Project Structure

```
app/
├── main.py              # FastAPI app, CORS, lifespan
├── config.py            # pydantic-settings config
├── dependencies.py      # DI: get_db, get_redis
├── routers/             # API route handlers
├── services/            # Business logic
├── parser/              # Standalone SMS parsing engine
├── repositories/        # Data access layer
├── models/              # SQLAlchemy ORM models
├── schemas/             # Pydantic request/response schemas
├── middleware/           # Rate limiting, etc.
└── utils/               # Security helpers, JWT
```

## API Documentation

When running in development mode, interactive docs are available at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
