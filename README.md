# Secure Enterprise RAG Platform with LLM Guardrails

Enterprise document intelligence platform featuring multi-format ingestion, hybrid retrieval (BM25 + vector search), query rewriting, cross-encoder reranking, LLM guardrails (prompt injection detection, PII protection, input/output validation, hallucination checks), and RAGAS evaluation.

## Tech Stack
- **Frontend**: HTML5, CSS3, React (Vite)
- **Backend & AI**: Python, FastAPI, LangChain, LangGraph, Pydantic, Sentence Transformers
- **Retrieval & Storage**: ChromaDB, FAISS, BM25, PostgreSQL
- **Guardrails & Evaluation**: Guardrails AI, RAGAS
- **Infrastructure**: Docker, Docker Compose, Nginx

## Quick Start

### 1. Configure Environment
Copy `.env.example` to `.env` (already created for local dev) and set your `OPENAI_API_KEY` and database credentials.

### 2. Run with Docker Compose
```bash
docker compose up --build
```
- **Frontend**: `http://localhost:3000`
- **Backend API & Docs**: `http://localhost:8000/docs`

### 3. Run Locally (Development)
**Backend**:
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
set PYTHONPATH=.
uvicorn app.main:app --reload
```

**Frontend**:
```bash
cd frontend
npm install
npm run dev
```

### 4. Run Tests
```bash
cd backend
set PYTHONPATH=.
pytest
```
