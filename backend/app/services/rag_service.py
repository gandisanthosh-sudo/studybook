import json
from pathlib import Path
import numpy as np
from fastapi import HTTPException, UploadFile
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from sqlalchemy.orm import Session
from app.config import settings
from app.models.db_models import Document
from app.services.ollama_service import ollama_chat, ollama_embed

SPLITTER = RecursiveCharacterTextSplitter(chunk_size=750, chunk_overlap=120)


def _get_faiss():
    try:
        import faiss
        return faiss
    except Exception:
        return None


def extract_pdf_text(file_path: Path) -> str:
    try:
        reader = PdfReader(str(file_path))
        pages = [page.extract_text() or "" for page in reader.pages]
        text = "\n".join(pages).strip()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid or corrupted PDF file: {exc}")
    if not text:
        raise HTTPException(status_code=400, detail="The uploaded PDF contains no extractable text (empty or scanned image-only PDF).")
    return text


async def process_and_index_pdf(user_id: int, file: UploadFile, db: Session) -> Document:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Invalid document format. Only .pdf files are supported.")

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded PDF file is empty.")

    user_dir = settings.UPLOAD_DIR / f"user_{user_id}"
    user_dir.mkdir(parents=True, exist_ok=True)
    dest_path = user_dir / Path(file.filename).name
    dest_path.write_bytes(raw_bytes)

    text = extract_pdf_text(dest_path)
    chunks = SPLITTER.split_text(text)
    if not chunks:
        raise HTTPException(status_code=400, detail="Could not split PDF into text chunks.")

    vectors = await ollama_embed(chunks, settings.DEFAULT_EMBED_MODEL)
    mat = np.array(vectors, dtype=np.float32)
    norms = np.linalg.norm(mat, axis=1, keepdims=True) + 1e-12
    mat = mat / norms

    doc = Document(
        user_id=user_id,
        filename=Path(file.filename).name,
        file_path=str(dest_path),
        chunk_count=len(chunks),
        char_count=len(text),
        embedding_model=settings.DEFAULT_EMBED_MODEL,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    idx_dir = settings.FAISS_DIR / f"doc_{doc.id}"
    idx_dir.mkdir(parents=True, exist_ok=True)
    np.save(str(idx_dir / "vectors.npy"), mat)
    (idx_dir / "chunks.json").write_text(json.dumps(chunks, ensure_ascii=False), encoding="utf-8")

    faiss = _get_faiss()
    if faiss is not None:
        index = faiss.IndexFlatIP(mat.shape[1])
        index.add(mat)
        faiss.write_index(index, str(idx_dir / "index.faiss"))
    return doc


def retrieve_chunks(doc_id: int, query_vec: list[float], top_k: int = 4) -> list[str]:
    idx_dir = settings.FAISS_DIR / f"doc_{doc_id}"
    chunks_file = idx_dir / "chunks.json"
    idx_file = idx_dir / "index.faiss"
    vec_file = idx_dir / "vectors.npy"
    if not chunks_file.exists():
        raise HTTPException(status_code=404, detail="Vector index not found for this document.")

    chunks = json.loads(chunks_file.read_text(encoding="utf-8"))
    q = np.array(query_vec, dtype=np.float32)
    q = q / (np.linalg.norm(q) + 1e-12)

    faiss = _get_faiss()
    if faiss is not None and idx_file.exists():
        index = faiss.read_index(str(idx_file))
        _, ids = index.search(q.reshape(1, -1), min(top_k, len(chunks)))
        return [chunks[i] for i in ids[0] if 0 <= i < len(chunks)]

    if not vec_file.exists():
        raise HTTPException(status_code=404, detail="Vectors file not found for this document.")
    mat = np.load(str(vec_file))
    scores = mat @ q
    top_ids = np.argsort(-scores)[:min(top_k, len(chunks))]
    return [chunks[int(i)] for i in top_ids]


async def ask_document(user_id: int, doc_id: int, question: str, model_name: str, top_k: int, db: Session) -> dict:
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == user_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    q_vec = (await ollama_embed([question], doc.embedding_model))[0]
    retrieved = retrieve_chunks(doc.id, q_vec, top_k=top_k)
    context = "\n\n---\n\n".join(retrieved)

    messages = [
        {
            "role": "system",
            "content": (
                "You are StudyMate AI, a strict local academic assistant. "
                "Answer the student's question using ONLY the provided PDF excerpts. "
                "If the answer is not in the excerpts, say so clearly."
            ),
        },
        {
            "role": "user",
            "content": f"PDF Excerpts ({doc.filename}):\n{context}\n\nQuestion: {question}",
        },
    ]
    answer = await ollama_chat(messages, model_name=model_name, temperature=0.2)
    return {"document": doc.filename, "answer": answer, "sources": retrieved}
