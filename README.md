# CareerPilot AI

An agentic AI-powered job discovery and personalised
recommendation platform.

## Technology Stack

- Python and FastAPI
- PostgreSQL and pgvector
- SQLAlchemy and Alembic
- LangGraph and Gemini
- Sentence Transformers
- Celery and Redis
- React and Tailwind CSS
- Docker
- Pytest and RAGAS

## Local Development

1. Create a virtual environment.
2. Install backend/requirements.txt.
3. Copy .env.example to .env and configure credentials.
4. Start infrastructure using Docker Compose.
5. Apply database migrations.
6. Start FastAPI.

```bash
docker compose up -d
cd backend
alembic upgrade head
python -m uvicorn app.main:app --reload
```

API documentation:
http://localhost:8000/docs

## Implemented Features

- [x] FastAPI backend with PostgreSQL and Redis
- [x] Automated job ingestion with Celery
- [x] Content-hash-based deduplication
- [x] Incremental embedding generation
- [x] Semantic search using pgvector
- [x] PostgreSQL full-text search
- [x] Hybrid retrieval using Reciprocal Rank Fusion
- [x] Gemini-based resume parsing
- [x] Personalized recommendation engine
- [x] Structured job requirement extraction
- [x] Required and optional skill classification
- [x] Alternative skill requirement matching
- [x] Incremental job requirement enrichment
- [x] LangGraph agent with six tools
- [x] Temporary conversational memory
- [x] Tool execution tracing
- [x] Interactive career assistant CLI
- [ ] Persistent agent memory
- [ ] JWT authentication
- [ ] Retrieval and LLM evaluation
- [ ] React frontend
- [ ] Cloud deployment