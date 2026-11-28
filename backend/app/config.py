from pathlib import Path
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    APP_NAME: str = "StudyMate AI"
    APP_VERSION: str = "1.0.0"
    # SQLite default; swap to postgresql+psycopg2://user:pass@host/db for PostgreSQL
    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'data' / 'studymate.db').as_posix()}"
    SECRET_KEY: str = "studymate-local-jwt-secret-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24

    # Local Ollama configuration (NO API KEYS)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    DEFAULT_CHAT_MODEL: str = "qwen2.5:3b"
    ALTERNATIVE_CHAT_MODEL: str = "llama3.1:8b"
    DEFAULT_EMBED_MODEL: str = "nomic-embed-text"

    UPLOAD_DIR: Path = BASE_DIR / "data" / "uploads"
    FAISS_DIR: Path = BASE_DIR / "data" / "faiss_index"

    class Config:
        env_file = ".env"


settings = Settings()
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
settings.FAISS_DIR.mkdir(parents=True, exist_ok=True)
