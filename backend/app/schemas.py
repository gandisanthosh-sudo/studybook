from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class UserRegister(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=160, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=6, max_length=128)
    role: str = "student"


class UserLogin(BaseModel):
    email: str = Field(min_length=5, max_length=160, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str


class UserOut(BaseModel):
    id: int
    full_name: str
    email: str
    role: str
    preferred_model: str
    created_at: datetime

    class Config:
        from_attributes = True


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ModelPreferenceUpdate(BaseModel):
    preferred_model: str


class ChatRequest(BaseModel):
    conversation_id: Optional[int] = None
    message: str = Field(min_length=1)
    model_name: Optional[str] = None
    title: Optional[str] = None


class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


class ConversationOut(BaseModel):
    id: int
    title: str
    model_name: str
    created_at: datetime

    class Config:
        from_attributes = True


class DocumentAskRequest(BaseModel):
    document_id: int
    question: str = Field(min_length=2)
    model_name: Optional[str] = None
    top_k: int = 4


class QuizGenerateRequest(BaseModel):
    topic: Optional[str] = None
    document_id: Optional[int] = None
    subject: str = "Computer Science"
    difficulty: str = "medium"  # easy | medium | hard
    num_questions: int = Field(default=5, ge=1, le=15)
    model_name: Optional[str] = None


class QuizSubmitRequest(BaseModel):
    answers: List[int]  # selected option index per question


class StudySessionCreate(BaseModel):
    subject: str = Field(min_length=1, max_length=100)
    duration_minutes: float = Field(gt=0, le=600)
    activity_type: str = "chat"
