import asyncio
import os
import sys
import tempfile
from pathlib import Path
import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
_, tmp_db = tempfile.mkstemp(suffix=".db")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(tmp_db).as_posix()}"

from app.database import Base, engine
from app.main import app

Base.metadata.create_all(bind=engine)


async def _run_all_checks():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Health check (no API keys)
        r = await client.get("/api/health")
        assert r.status_code == 200
        assert r.json()["local_only"] is True
        assert r.json()["api_keys_required"] is False

        # 2. Register student & verify JWT
        r1 = await client.post("/api/auth/register", json={
            "full_name": "Test Student",
            "email": "student1@example.com",
            "password": "password123",
            "role": "student",
        })
        assert r1.status_code == 201
        token = r1.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        me = await client.get("/api/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["role"] == "student"

        # 3. Admin route blocked for student
        adm_block = await client.get("/api/admin/users", headers=headers)
        assert adm_block.status_code == 403

        # 4. Update preferred model
        m_upd = await client.patch("/api/auth/model", json={"preferred_model": "llama3.1:8b"}, headers=headers)
        assert m_upd.status_code == 200
        assert m_upd.json()["preferred_model"] == "llama3.1:8b"

        # 5. Study session + Scikit-learn ML + Dashboard
        s_res = await client.post("/api/study-sessions", json={"subject": "Data Structures", "duration_minutes": 45, "activity_type": "review"}, headers=headers)
        assert s_res.status_code == 200

        ml_res = await client.get("/api/ml/analyze", headers=headers)
        assert ml_res.status_code == 200
        assert "mae" in ml_res.json()["metrics"]
        assert len(ml_res.json()["subjects"]) >= 1

        dash = await client.get("/api/dashboard", headers=headers)
        assert dash.status_code == 200
        assert dash.json()["stats"]["total_study_hours"] == 0.75

        # 6. Invalid file upload rejected cleanly
        bad_pdf = await client.post("/api/rag/upload", files={"file": ("notes.txt", b"hello", "text/plain")}, headers=headers)
        assert bad_pdf.status_code == 400

        # 7. Ollama status returns structured report (never fakes AI)
        ai_stat = await client.get("/api/ai/status")
        assert ai_stat.status_code == 200
        assert "service_running" in ai_stat.json()


def test_studymate_full_backend():
    asyncio.run(_run_all_checks())
