from collections import defaultdict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.db_models import Conversation, Document, Quiz, QuizAttempt, Recommendation, StudySession, User
from app.schemas import StudySessionCreate
from app.services.auth_service import get_current_user, require_admin
from app.services.ml_service import train_and_evaluate_performance

router = APIRouter(prefix="/api", tags=["Analytics & ML"])


@router.post("/study-sessions")
def log_study_session(payload: StudySessionCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sess = StudySession(
        user_id=user.id,
        subject=payload.subject.strip(),
        duration_minutes=payload.duration_minutes,
        activity_type=payload.activity_type,
    )
    db.add(sess)
    db.commit()
    db.refresh(sess)
    return {"id": sess.id, "subject": sess.subject, "duration_minutes": sess.duration_minutes}


@router.get("/ml/analyze")
def analyze_ml(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return train_and_evaluate_performance(user.id, db)


@router.get("/dashboard")
def get_dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sessions = db.query(StudySession).filter(StudySession.user_id == user.id).order_by(StudySession.created_at.desc()).all()
    attempts = db.query(QuizAttempt).filter(QuizAttempt.user_id == user.id).order_by(QuizAttempt.created_at.desc()).all()
    quizzes = {q.id: q for q in db.query(Quiz).filter(Quiz.user_id == user.id).all()}
    docs_count = db.query(Document).filter(Document.user_id == user.id).count()
    chats_count = db.query(Conversation).filter(Conversation.user_id == user.id).count()

    total_hours = round(sum(s.duration_minutes for s in sessions) / 60.0, 2)
    avg_score = round(sum(a.score_pct for a in attempts) / len(attempts), 1) if attempts else 0.0

    # Weekly analytics grouped by day name
    day_hours = defaultdict(float)
    for s in sessions:
        day_label = s.created_at.strftime("%a") if s.created_at else "Today"
        day_hours[day_label] += round(s.duration_minutes / 60.0, 2)
    weekly = [{"day": d, "hours": round(day_hours[d], 2)} for d in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]]

    ml_summary = train_and_evaluate_performance(user.id, db)
    recs = db.query(Recommendation).filter(Recommendation.user_id == user.id).all()

    recent_activities = []
    for s in sessions[:6]:
        recent_activities.append({
            "type": s.activity_type,
            "subject": s.subject,
            "minutes": s.duration_minutes,
            "created_at": s.created_at,
        })

    return {
        "stats": {
            "total_study_hours": total_hours,
            "completed_quizzes": len(attempts),
            "average_score": avg_score,
            "documents_indexed": docs_count,
            "conversations": chats_count,
        },
        "weekly_analytics": weekly,
        "recent_activities": recent_activities,
        "weak_subjects": ml_summary["weak_subjects"],
        "ml_summary": ml_summary,
        "recommendations": [
            {"id": r.id, "subject": r.subject, "priority": r.priority, "title": r.title, "description": r.description, "action_type": r.action_type}
            for r in recs
        ],
        "quiz_history": [
            {"id": a.id, "quiz_title": quizzes[a.quiz_id].title if a.quiz_id in quizzes else "Quiz", "score_pct": a.score_pct, "created_at": a.created_at}
            for a in attempts[:8]
        ],
    }


@router.get("/admin/users")
def admin_list_users(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.query(User).all()
    return [{"id": u.id, "full_name": u.full_name, "email": u.email, "role": u.role, "preferred_model": u.preferred_model} for u in users]
