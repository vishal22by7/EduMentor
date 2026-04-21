from pydantic import BaseModel, Field, field_validator
from typing import List, Optional, Literal
from datetime import datetime
from enum import Enum


class Subject(str, Enum):
    MATHS = "maths"
    SCIENCE = "science"
    ENGLISH = "english"
    HISTORY = "history"
    GEOGRAPHY = "geography"
    PHYSICS = "physics"
    CHEMISTRY = "chemistry"
    BIOLOGY = "biology"
    COMPUTER_SCIENCE = "computer_science"
    ECONOMICS = "economics"
    OTHER = "other"


class SessionStartRequest(BaseModel):
    student_name: str = Field(..., min_length=1, max_length=50, description="Student's name")
    grade: int = Field(..., ge=1, le=12, description="Grade level (1-12)")
    subject: Subject = Field(..., description="Subject to study")
    topic: Optional[str] = Field(None, max_length=200, description="Optional: specific topic to learn")
    device_fingerprint: Optional[str] = Field(None, description="Device fingerprint for anonymous profile tracking")
    
    @field_validator('student_name')
    @classmethod
    def validate_name(cls, v):
        if not v.strip():
            raise ValueError('Student name cannot be empty')
        return v.strip()
    
    @field_validator('topic')
    @classmethod
    def validate_topic(cls, v):
        if v is not None:
            v = v.strip()
            return v if v else None
        return v


class SessionStartResponse(BaseModel):
    session_id: str
    profile_id: str = Field(description="Anonymous profile ID")
    student_name: str
    grade: int
    subject: str
    welcome_message: str
    created_at: datetime
    suggested_topics: List[str] = Field(description="5 topic suggestions for the grade+subject")


class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=1, description="Session ID")
    message: str = Field(..., min_length=1, max_length=2000, description="Student's message")
    
    @field_validator('message')
    @classmethod
    def validate_message(cls, v):
        if not v.strip():
            raise ValueError('Message cannot be empty')
        return v.strip()


class ChatResponse(BaseModel):
    response: str
    session_id: str
    timestamp: datetime
    hint_available: bool = True


class Message(BaseModel):
    role: Literal["student", "tutor"]
    content: str
    timestamp: datetime


class ConversationHistory(BaseModel):
    session_id: str
    student_name: str
    grade: int
    subject: str
    messages: List[Message]
    session_duration_minutes: float


class HintRequest(BaseModel):
    session_id: str = Field(..., description="Session ID")
    context: str = Field(..., min_length=1, max_length=500, description="What the student is stuck on")


class HintResponse(BaseModel):
    hint: str
    session_id: str


class SessionSummaryResponse(BaseModel):
    session_id: str
    student_name: str
    grade: int
    subject: str
    topics_covered: List[str]
    session_duration_minutes: float
    message_count: int
    summary_message: str


class HealthResponse(BaseModel):
    status: str
    message: str
    timestamp: datetime
    llm_available: bool


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    timestamp: datetime


class MagicLinkRequest(BaseModel):
    profile_id: str = Field(..., description="Profile ID to authenticate")
    email: str = Field(..., description="Email address (parent's email for students)")
    
    @field_validator('email')
    @classmethod
    def validate_email(cls, v):
        v = v.lower().strip()
        if '@' not in v or '.' not in v:
            raise ValueError('Invalid email format')
        return v


class MagicLinkResponse(BaseModel):
    message: str
    email: str
    expires_in_hours: int = 24


class MagicLinkVerifyRequest(BaseModel):
    token: str = Field(..., min_length=32, description="Magic link token from email")


class MagicLinkVerifyResponse(BaseModel):
    success: bool
    profile_id: Optional[str] = None
    message: str


class ProfileResponse(BaseModel):
    profile_id: str
    is_authenticated: bool
    preferred_name: Optional[str] = None
    default_grade: Optional[int] = None
    learning_style: Optional[str] = None
    created_at: datetime
    last_active: datetime
