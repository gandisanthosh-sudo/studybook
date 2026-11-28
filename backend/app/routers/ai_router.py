from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.db_models import Conversation, Document, Message, Quiz, QuizAttempt, StudySession, User
from app.schemas import ChatRequest, DocumentAskRequest, QuizGenerateRequest, QuizSubmitRequest
from app.services.auth_service import get_current_user
from app.services.ollama_service import get_ollama_status, ollama_chat
from app.services.quiz_service import generate_quiz, submit_quiz
from app.services.rag_service import ask_document, process_and_index_pdf

router = APIRouter(prefix="/api", tags=["Local AI"])


@router.get("/ai/status")
async def ai_status():
    return await get_ollama_status()


@router.get("/chat/conversations")
def list_conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    convs = db.query(Conversation).filter(Conversation.user_id == user.id).order_by(Conversation.created_at.desc()).all()
    return [{"id": c.id, "title": c.title, "model_name": c.model_name, "created_at": c.created_at} for c in convs]


@router.get("/chat/conversations/{conversation_id}/messages")
def get_messages(conversation_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = db.query(Conversation).filter(Conversation.id == conversation_id, Conversation.user_id == user.id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return [{"id": m.id, "role": m.role, "content": m.content, "created_at": m.created_at} for m in conv.messages]


@router.post("/chat/send")
async def send_chat(payload: ChatRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    model_name = payload.model_name or user.preferred_model
    if payload.conversation_id:
        conv = db.query(Conversation).filter(Conversation.id == payload.conversation_id, Conversation.user_id == user.id).first()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found.")
    else:
        conv = Conversation(
            user_id=user.id,
            title=payload.title or payload.message[:48],
            model_name=model_name,
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)

    history = [{"role": m.role, "content": m.content} for m in conv.messages[-10:]]
    messages = [
        {"role": "system", "content": "You are StudyMate AI, a helpful, accurate local tutor. Format explanations clearly in Markdown."},
        *history,
        {"role": "user", "content": payload.message},
    ]
    reply = await ollama_chat(messages, model_name=model_name)

    user_msg = Message(conversation_id=conv.id, role="user", content=payload.message)
    bot_msg = Message(conversation_id=conv.id, role="assistant", content=reply)
    db.add_all([user_msg, bot_msg, StudySession(user_id=user.id, subject="AI Tutor Chat", duration_minutes=4.0, activity_type="chat")])
    db.commit()
    return {"conversation_id": conv.id, "title": conv.title, "model_name": model_name, "reply": reply}


@router.post("/rag/upload")
async def upload_pdf(file: UploadFile = File(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = await process_and_index_pdf(user.id, file, db)
    db.add(StudySession(user_id=user.id, subject="PDF Study", duration_minutes=6.0, activity_type="pdf_rag"))
    db.commit()
    return {"id": doc.id, "filename": doc.filename, "chunk_count": doc.chunk_count, "char_count": doc.char_count}


@router.get("/rag/documents")
def list_documents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    docs = db.query(Document).filter(Document.user_id == user.id).order_by(Document.created_at.desc()).all()
    return [{"id": d.id, "filename": d.filename, "chunk_count": d.chunk_count, "char_count": d.char_count, "created_at": d.created_at} for d in docs]


@router.post("/rag/ask")
async def ask_pdf(payload: DocumentAskRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    model_name = payload.model_name or user.preferred_model
    res = await ask_document(user.id, payload.document_id, payload.question, model_name, payload.top_k, db)
    db.add(StudySession(user_id=user.id, subject="PDF Study", duration_minutes=5.0, activity_type="pdf_rag"))
    db.commit()
    return res


@router.post("/quiz/generate")
async def create_quiz(payload: QuizGenerateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    model_name = payload.model_name or user.preferred_model
    quiz = await generate_quiz(
        user_id=user.id,
        topic=payload.topic,
        document_id=payload.document_id,
        subject=payload.subject,
        difficulty=payload.difficulty,
        num_questions=payload.num_questions,
        model_name=model_name,
        db=db,
    )
    return {
        "id": quiz.id,
        "title": quiz.title,
        "subject": quiz.subject,
        "difficulty": quiz.difficulty,
        "questions": [{"id": q.id, "prompt": q.prompt, "options": q.options} for q in quiz.questions],
    }


@router.get("/quiz/list")
def list_quizzes(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    quizzes = db.query(Quiz).filter(Quiz.user_id == user.id).order_by(Quiz.created_at.desc()).all()
    attempts = db.query(QuizAttempt).filter(QuizAttempt.user_id == user.id).all()
    att_map = {a.quiz_id: a.score_pct for a in attempts}
    return [
        {
            "id": q.id,
            "title": q.title,
            "subject": q.subject,
            "difficulty": q.difficulty,
            "question_count": len(q.questions),
            "last_score": att_map.get(q.id),
            "created_at": q.created_at,
        }
        for q in quizzes
    ]


@router.post("/quiz/{quiz_id}/submit")
def submit_quiz_answers(quiz_id: int, payload: QuizSubmitRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return submit_quiz(user.id, quiz_id, payload.answers, db)
