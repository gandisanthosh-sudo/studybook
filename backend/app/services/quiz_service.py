import json
import re
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.config import settings
from app.models.db_models import Document, Question, Quiz, QuizAttempt, StudySession
from app.services.ml_service import train_and_evaluate_performance
from app.services.ollama_service import ollama_chat


def _extract_json_array(raw: str) -> list[dict]:
    match = re.search(r"\[.*\]", raw, re.DOTALL)
    if not match:
        raise ValueError("LLM did not return a JSON array.")
    data = json.loads(match.group(0))
    if not isinstance(data, list) or not data:
        raise ValueError("Empty question list.")
    return data


async def generate_quiz(
    user_id: int,
    topic: str | None,
    document_id: int | None,
    subject: str,
    difficulty: str,
    num_questions: int,
    model_name: str,
    db: Session,
) -> Quiz:
    source_context = ""
    title_topic = topic or subject

    if document_id is not None:
        doc = db.query(Document).filter(Document.id == document_id, Document.user_id == user_id).first()
        if not doc:
            raise HTTPException(status_code=404, detail="Selected PDF document not found.")
        chunks_file = settings.FAISS_DIR / f"doc_{doc.id}" / "chunks.json"
        if not chunks_file.exists():
            raise HTTPException(status_code=404, detail="Document chunks not found.")
        chunks = json.loads(chunks_file.read_text(encoding="utf-8"))
        source_context = "\n\n".join(chunks[:6])
        title_topic = f"{doc.filename}"

    if not topic and not source_context:
        raise HTTPException(status_code=400, detail="Provide either a topic or a document_id.")

    prompt = (
        f"Generate exactly {num_questions} multiple-choice questions on '{title_topic}' "
        f"(Subject: {subject}, Difficulty: {difficulty}).\n"
    )
    if source_context:
        prompt += f"Base questions strictly on this material:\n{source_context[:3500]}\n\n"
    prompt += (
        "Return ONLY a valid JSON array with no markdown commentary. "
        "Do NOT put choices (A)/(B)/(C)/(D) inside the 'prompt' string; put the full text of each choice inside 'options'.\n"
        'Example item: {"prompt": "Which keyword defines a function in Python?", "options": ["def", "func", "lambda", "define"], "correct_index": 0, "explanation": "The def keyword defines a function in Python."}'
    )

    raw = await ollama_chat(
        [
            {"role": "system", "content": "You are an educational quiz generator that outputs strict JSON arrays only."},
            {"role": "user", "content": prompt},
        ],
        model_name=model_name,
        temperature=0.3,
    )

    try:
        items = _extract_json_array(raw)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to parse quiz JSON from local LLM: {exc}")

    quiz = Quiz(
        user_id=user_id,
        title=f"{title_topic} ({difficulty.title()})",
        subject=subject,
        difficulty=difficulty,
        document_id=document_id,
    )
    db.add(quiz)
    db.commit()
    db.refresh(quiz)

    for item in items[:num_questions]:
        q_prompt = str(item.get("prompt", "Question")).strip()
        opts = [str(o).strip() for o in item.get("options", [])]
        # Fallback: if LLM embedded (A) ... (B) ... inside prompt and left options as ['A','B','C','D']
        if len(opts) >= 2 and all(len(o) <= 3 for o in opts):
            parts = re.split(r"\\?\([A-Da-d]\)\s*", q_prompt)
            if len(parts) >= 5:
                q_prompt = parts[0].strip()
                opts = [p.strip() for p in parts[1:5]]
        if len(opts) < 2:
            continue
        c_idx = int(item.get("correct_index", 0))
        if not (0 <= c_idx < len(opts)):
            c_idx = 0
        db.add(Question(
            quiz_id=quiz.id,
            prompt=q_prompt,
            options=opts,
            correct_index=c_idx,
            explanation=str(item.get("explanation", "")),
        ))
    db.commit()
    db.refresh(quiz)
    return quiz


def submit_quiz(user_id: int, quiz_id: int, answers: list[int], db: Session) -> dict:
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.user_id == user_id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    questions = quiz.questions
    if len(answers) != len(questions):
        raise HTTPException(status_code=400, detail=f"Expected {len(questions)} answers, got {len(answers)}.")

    correct = 0
    breakdown = []
    for q, sel in zip(questions, answers):
        is_ok = (sel == q.correct_index)
        if is_ok:
            correct += 1
        breakdown.append({
            "question_id": q.id,
            "prompt": q.prompt,
            "selected_index": sel,
            "correct_index": q.correct_index,
            "is_correct": is_ok,
            "explanation": q.explanation,
        })

    score_pct = round((correct / max(1, len(questions))) * 100.0, 1)
    attempt = QuizAttempt(
        user_id=user_id,
        quiz_id=quiz.id,
        score_pct=score_pct,
        correct_count=correct,
        total_questions=len(questions),
        answers=answers,
    )
    db.add(attempt)
    db.add(StudySession(user_id=user_id, subject=quiz.subject, duration_minutes=max(5.0, len(questions) * 1.5), activity_type="quiz"))
    db.commit()

    ml_report = train_and_evaluate_performance(user_id, db)
    return {
        "attempt_id": attempt.id,
        "quiz_id": quiz.id,
        "score_pct": score_pct,
        "correct_count": correct,
        "total_questions": len(questions),
        "breakdown": breakdown,
        "ml_update": ml_report,
    }
