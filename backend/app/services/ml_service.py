from datetime import datetime, timezone
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sqlalchemy.orm import Session
from app.models.db_models import Quiz, QuizAttempt, Recommendation, StudentPerformance, StudySession


def _synthetic_baseline() -> pd.DataFrame:
    """Baseline educational calibration samples combined with real user attempts."""
    rng = np.random.default_rng(42)
    n = 40
    study_hrs = rng.uniform(0.5, 10.0, n)
    prev_avg = rng.uniform(42.0, 92.0, n)
    diff_num = rng.integers(1, 4, n)  # 1=easy, 2=medium, 3=hard
    next_score = np.clip(0.68 * prev_avg + 2.4 * study_hrs - 4.5 * (diff_num - 2) + rng.normal(0, 4.0, n), 20, 100)
    return pd.DataFrame({
        "study_hours": study_hrs,
        "prev_avg": prev_avg,
        "difficulty": diff_num,
        "next_score": next_score,
    })


def train_and_evaluate_performance(user_id: int, db: Session) -> dict:
    attempts = db.query(QuizAttempt).filter(QuizAttempt.user_id == user_id).order_by(QuizAttempt.created_at.asc()).all()
    sessions = db.query(StudySession).filter(StudySession.user_id == user_id).all()
    quizzes = {q.id: q for q in db.query(Quiz).filter(Quiz.user_id == user_id).all()}

    # Aggregate real subject stats
    subject_scores: dict[str, list[float]] = {}
    for att in attempts:
        q = quizzes.get(att.quiz_id)
        subj = q.subject if q else "General"
        subject_scores.setdefault(subj, []).append(att.score_pct)

    subject_hours: dict[str, float] = {}
    for sess in sessions:
        subject_hours[sess.subject] = subject_hours.get(sess.subject, 0.0) + (sess.duration_minutes / 60.0)

    all_subjects = sorted(set(subject_scores.keys()) | set(subject_hours.keys()))

    # Build ML dataset: combine baseline + user's own attempt history
    df = _synthetic_baseline()
    if len(attempts) >= 2:
        user_rows = []
        running = []
        diff_map = {"easy": 1, "medium": 2, "hard": 3}
        for att in attempts:
            q = quizzes.get(att.quiz_id)
            subj = q.subject if q else "General"
            prev = float(np.mean(running)) if running else att.score_pct
            hrs = subject_hours.get(subj, 1.0)
            diff_val = diff_map.get(q.difficulty if q else "medium", 2)
            user_rows.append({"study_hours": hrs, "prev_avg": prev, "difficulty": diff_val, "next_score": att.score_pct})
            running.append(att.score_pct)
        df = pd.concat([df, pd.DataFrame(user_rows)], ignore_index=True)

    X = df[["study_hours", "prev_avg", "difficulty"]]
    y = df["next_score"]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)

    model = RandomForestRegressor(n_estimators=80, max_depth=6, random_state=42)
    model.fit(X_train, y_train)
    preds = model.predict(X_test)
    mae = float(mean_absolute_error(y_test, preds))
    r2 = float(r2_score(y_test, preds))

    # Update StudentPerformance & Recommendations in DB
    db.query(StudentPerformance).filter(StudentPerformance.user_id == user_id).delete()
    db.query(Recommendation).filter(Recommendation.user_id == user_id).delete()

    perf_records = []
    weak_subjects = []
    for subj in all_subjects:
        scores = subject_scores.get(subj, [])
        avg = float(np.mean(scores)) if scores else 0.0
        hrs = round(subject_hours.get(subj, 0.0), 2)
        pred_input = pd.DataFrame([{"study_hours": max(0.5, hrs), "prev_avg": avg if scores else 65.0, "difficulty": 2}])
        predicted = float(np.clip(model.predict(pred_input)[0], 0.0, 100.0))
        is_weak = (len(scores) > 0 and avg < 70.0) or (hrs < 0.5 and len(scores) == 0)

        sp = StudentPerformance(
            user_id=user_id,
            subject=subj,
            avg_score=round(avg, 1),
            attempts_count=len(scores),
            study_hours=hrs,
            predicted_next_score=round(predicted, 1),
            is_weak=is_weak,
            updated_at=datetime.now(timezone.utc),
        )
        db.add(sp)
        perf_records.append({
            "subject": subj,
            "avg_score": round(avg, 1),
            "attempts_count": len(scores),
            "study_hours": hrs,
            "predicted_next_score": round(predicted, 1),
            "is_weak": is_weak,
        })
        if is_weak:
            weak_subjects.append(subj)
            db.add(Recommendation(
                user_id=user_id,
                subject=subj,
                priority="high" if avg < 55 else "medium",
                title=f"Strengthen {subj} Foundations",
                description=f"Your average in {subj} is {avg:.1f}% ({hrs:.1f}h studied). Upload notes to PDF Assistant and take an Easy/Medium practice quiz.",
                action_type="practice_quiz",
            ))

    if not weak_subjects and all_subjects:
        top_subj = all_subjects[0]
        db.add(Recommendation(
            user_id=user_id,
            subject=top_subj,
            priority="low",
            title=f"Advance to Hard Quizzes in {top_subj}",
            description="Your scores are strong across tracked subjects. Challenge yourself with Hard-level quizzes.",
            action_type="challenge_quiz",
        ))

    db.commit()
    return {
        "model_name": "RandomForestRegressor (Scikit-learn)",
        "metrics": {"mae": round(mae, 2), "r2_score": round(r2, 3), "training_samples": len(df)},
        "subjects": perf_records,
        "weak_subjects": weak_subjects,
    }
