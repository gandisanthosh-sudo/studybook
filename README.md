# StudyMate AI — 100% Local AI Educational Platform (No API Keys)

StudyMate AI is a full-stack local-first AI learning platform built with **React + Vite + Tailwind CSS + Framer Motion + Recharts** and **FastAPI + SQLAlchemy + Ollama + FAISS + Scikit-learn**.

- **Zero API keys** — no OpenAI, Gemini, or Claude keys required.
- **100% local inference** via Ollama (`qwen2.5:3b` or `llama3.1:8b`) and local embeddings (`nomic-embed-text`).
- **Local SQLite database** (`backend/data/studymate.db`) with PostgreSQL compatibility via `DATABASE_URL`.

## 1. Prerequisites & Local Model Setup

1. **Install Ollama:** Download from `https://ollama.com/download` (Windows/macOS/Linux).
2. **Pull Recommended Local Models:**
   ```bash
   ollama pull qwen2.5:3b        # Lightweight (recommended for <=8GB RAM)
   ollama pull llama3.1:8b       # Higher accuracy (recommended for 16GB+ RAM)
   ollama pull nomic-embed-text  # Required for PDF RAG local embeddings
   ```
3. **Install Node.js (v18+):** Download from `https://nodejs.org/` to run/build the React frontend.

## 2. Run the Backend (FastAPI)

```bash
cd studymate-ai/backend
.venv\Scripts\activate
uvicorn app.main:app --reload --port 8000
```

## 3. Run the Frontend (React + Vite)

```bash
cd studymate-ai/frontend
npm install
npm run dev
```

Open `http://localhost:5173`.
