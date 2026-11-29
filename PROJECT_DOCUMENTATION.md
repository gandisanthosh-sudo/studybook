# StudyMate AI — Internship Project Documentation

**Title:** StudyMate AI: 100% Local-First Gen-AI, RAG & Machine Learning Educational Platform  
**Intern Name:** Gandi Santhosh Kumar  
**Intern ID:** BOV26O-0885  
**Institution:** NRI Institute of Technology  
**Organization:** BrainOvision Solutions India Pvt. Ltd. (AICTE & Ministry of Education)  
**Domain:** Python – Data Science, ML, DL & Gen-AI  
**Internship Duration:** 01-June-2026 to 16-July-2026 (45 Days)  
**GitHub Repository:** https://github.com/gandisanthosh-sudo/studybook  

---

## 1. Abstract

**StudyMate AI** is a full-stack, privacy-preserving educational platform built without any external paid AI APIs or API keys. Combining **Generative AI (Ollama — `qwen2.5:3b`)**, **Retrieval-Augmented Generation (LangChain + FAISS + `nomic-embed-text`)**, **Machine Learning (Scikit-learn `RandomForestRegressor`)**, **FastAPI**, **SQLAlchemy (SQLite / PostgreSQL-ready)**, and **React + Tailwind CSS**, the system provides students with a local AI tutor, PDF question-answering assistant, automated quiz generator, and data-driven performance predictor.

---

## 2. Objectives

1. **Zero-API-Key Local Gen-AI:** Execute all LLM chat, quiz generation, and vector embeddings locally via Ollama without sending student documents or prompts to external cloud APIs.
2. **PDF Learning Assistant (RAG):** Extract text from uploaded PDFs, split into semantic chunks, generate local embeddings, and retrieve relevant context via FAISS.
3. **Automated Assessment (AI Quiz Lab):** Generate topic-based and PDF-based multiple-choice quizzes across Easy, Medium, and Hard difficulty levels with automated grading and explanations.
4. **Predictive Analytics (Machine Learning):** Analyze study hours and quiz history using Scikit-learn to predict upcoming scores, identify weak subjects, and generate personalized learning paths.
5. **Secure Full-Stack Architecture:** Implement JWT authentication, bcrypt password hashing, role-based access (`student` / `admin`), and an interactive dark-themed analytics dashboard.

---

## 3. System Architecture

```mermaid
flowchart LR
    UI["React + Vite + Tailwind CSS\n(Recharts, Framer Motion)"] -->|REST + JWT| API["FastAPI Backend\n(Python 3.14, Uvicorn)"]
    API --> DB["SQLAlchemy ORM\n(SQLite / PostgreSQL)"]
    API --> OLLAMA["Local Ollama Runtime\n(qwen2.5:3b, nomic-embed-text)"]
    API --> RAG["PDF RAG Engine\n(PyPDF, LangChain, FAISS)"]
    API --> ML["ML Engine\n(Scikit-learn RandomForest,\nPandas, NumPy)"]
```

---

## 4. Technology Stack (Aligned with Internship Domain)

| Layer | Technologies Used |
| :--- | :--- |
| **Python & Backend** | Python 3.14, FastAPI, Uvicorn, Pydantic, SQLAlchemy |
| **Generative AI (Gen-AI)** | Ollama (`qwen2.5:3b`, `llama3.1:8b`), Local Embeddings (`nomic-embed-text`) |
| **RAG & Vector Search** | PyPDF, LangChain Text Splitters, FAISS (`faiss-cpu` + NumPy cosine fallback) |
| **Data Science & ML** | NumPy, Pandas, Scikit-learn (`RandomForestRegressor`, MAE, R² Score) |
| **Database & Auth** | SQLite (`studymate.db`, PostgreSQL-compatible), Passlib (`bcrypt`), JWT (`python-jose`) |
| **Frontend** | React 18, Vite, Tailwind CSS, Framer Motion, Recharts, Lucide React |

---

## 5. Database Design

Ten relational tables are modeled in `backend/app/models/db_models.py`:
- `users` — User profile, bcrypt password hash, role (`student`/`admin`), preferred local model
- `conversations` & `messages` — Multi-session AI tutor chat history
- `documents` — Uploaded PDF metadata, chunk counts, and embedding model
- `quizzes`, `questions`, & `quiz_attempts` — Generated MCQs, options, explanations, and student scores
- `study_sessions` — Logged study minutes per subject and activity type
- `student_performance` & `recommendations` — ML-computed averages, predicted scores, weak-subject flags, and study recommendations

---

## 6. Key Modules Implemented

1. **Authentication & Role Protection (`auth_service.py`, `auth_router.py`):** Registration, login, JWT verification, and admin-only route protection.
2. **Local Ollama Manager (`ollama_service.py`):** Checks whether Ollama is installed/running, lists downloaded models, blocks embedding-only models from chat, and surfaces actionable `ollama pull` commands when models are missing.
3. **AI Tutor Chat (`ai_router.py`, `ChatPage.jsx`):** Multi-conversation context-aware chat with Markdown answers and copy support.
4. **PDF RAG Assistant (`rag_service.py`, `PdfPage.jsx`):** Local PDF upload, empty/corrupt PDF validation, chunking, FAISS indexing, and source-cited Q&A.
5. **AI Quiz Lab (`quiz_service.py`, `QuizPage.jsx`):** Quick topic presets, PDF-based or topic-based MCQ generation, automatic grading, and explanations.
6. **ML Performance Engine & Dashboard (`ml_service.py`, `analytics_router.py`, `DashboardPage.jsx`, `MlPage.jsx`):** Trains a Scikit-learn `RandomForestRegressor`, reports MAE & R² metrics, flags weak subjects (`< 70%`), and visualizes weekly study hours.

---

## 7. Verification & Testing

- **Automated Backend Suite (`pytest tests/test_studymate.py`):** Verified health check (`local_only: true`, `api_keys_required: false`), JWT registration/auth, admin role guard (`403`), model switching, study session logging, Scikit-learn ML evaluation, dashboard DB aggregation, invalid PDF rejection (`400`), and live Ollama status.
- **Live End-to-End Browser Verification:** Tested Registration, AI Tutor Chat (`qwen2.5:3b`), PDF RAG (`nomic-embed-text` + FAISS), AI Quiz Lab, ML Predictor, and Dashboard live over HTTPS.

---

## 8. Conclusion

StudyMate AI demonstrates how **Python, Data Science, Machine Learning, and Local Generative AI** can be integrated into a secure, production-structured educational platform that protects student privacy and eliminates recurring API costs.
