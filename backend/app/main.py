from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.database import Base, engine
from app.routers import ai_router, analytics_router, auth_router

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.APP_NAME, version=settings.APP_VERSION)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(ai_router.router)
app.include_router(analytics_router.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME, "local_only": True, "api_keys_required": False}


frontend_dist = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")
else:
    @app.get("/", response_class=HTMLResponse)
    def root_status():
        return """
        <html><body style="background:#060813;color:#e2e8f0;font-family:sans-serif;padding:40px;">
        <h1 style="color:#a78bfa;">StudyMate AI Backend is Running</h1>
        <p>100% Local AI Platform &bull; Zero API Keys Required</p>
        <ul>
          <li><a href="/docs" style="color:#60a5fa;">Open Interactive API Docs (/docs)</a></li>
          <li><a href="/api/health" style="color:#60a5fa;">Health Check (/api/health)</a></li>
          <li><a href="/api/ai/status" style="color:#60a5fa;">Local Ollama Status (/api/ai/status)</a></li>
        </ul>
        <p style="color:#94a3b8;margin-top:20px;">To launch the React UI, install Node.js and run <code>npm install &amp;&amp; npm run dev</code> inside <code>studymate-ai/frontend</code>.</p>
        </body></html>
        """
