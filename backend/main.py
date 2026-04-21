"""
main.py - FastAPI Backend Entry Point

REST API for EduMentor AI Tutor.
Provides endpoints for session management, chat, hints, summaries, and authentication.

Run with: python main.py
Or: uvicorn main:app --reload --host 0.0.0.0 --port 8000
"""

import os
import logging
from datetime import datetime
from typing import List

from fastapi import FastAPI, HTTPException, status, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from models import (
    SessionStartRequest,
    SessionStartResponse,
    ChatRequest,
    ChatResponse,
    ConversationHistory,
    Message,
    HintRequest,
    HintResponse,
    SessionSummaryResponse,
    HealthResponse,
    ErrorResponse,
    MagicLinkRequest,
    MagicLinkResponse,
    MagicLinkVerifyRequest,
    MagicLinkVerifyResponse,
    ProfileResponse
)
from memory import get_singleton as get_memory
from agent import get_agent, check_llm_available
from prompts import get_welcome_message, get_topic_suggestions
from profile_manager import get_profile_manager
from email_service import get_email_service

# Load environment variables
load_dotenv()

# Configure logging - clean output
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Silence noisy libraries
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("urllib3").setLevel(logging.WARNING)
logging.getLogger("google").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="EduMentor",
    description="AI Tutor for Grade 1-12 students across all subjects",
    version="2.0.0"
)

# Rate limiter
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Configure CORS
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize memory and profile manager (agent is initialized lazily on first use)
memory = get_memory()
profile_manager = get_profile_manager()
email_service = get_email_service()

logger.info("✓ EduMentor initialized")


# ============================================================================
# Exception Handlers
# ============================================================================

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler - returns friendly error messages."""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Something went wrong on our end",
            "detail": "Please try again in a moment",
            "timestamp": datetime.utcnow().isoformat()
        }
    )


# ============================================================================
# Health & Root Endpoints
# ============================================================================

@app.get("/", tags=["Health"])
async def root():
    """Root endpoint - API info."""
    return {
        "message": "EduMentor",
        "version": "2.0",
        "status": "running"
    }


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """
    Health check endpoint.
    
    Checks if the API and LLM providers are available.
    """
    llm_status = check_llm_available()
    llm_ok = any(llm_status.values()) if llm_status else False
    
    active_providers = ', '.join(k for k, v in llm_status.items() if v) if llm_ok else 'None'
    
    return HealthResponse(
        status="healthy" if llm_ok else "degraded",
        message=f"EduMentor is running (LLM: {active_providers})" if llm_ok else "EduMentor API is running (No LLM available)",
        timestamp=datetime.utcnow(),
        llm_available=llm_ok
    )


# ============================================================================
# Session Management Endpoints
# ============================================================================

@app.post("/session/start", response_model=SessionStartResponse, status_code=status.HTTP_201_CREATED, tags=["Session"])
async def start_session(request: SessionStartRequest):
    """
    Start a new learning session.
    
    Creates a new session with student information, generates a welcome message,
    and returns topic suggestions. Supports anonymous profiles via device fingerprinting.
    """
    try:
        logger.info(f"Starting session for {request.student_name}, Grade {request.grade} {request.subject.value}")
        
        if not 1 <= request.grade <= 12:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Grade must be between 1 and 12"
            )
        
        profile_id = None
        if request.device_fingerprint:
            profile = profile_manager.get_or_create_profile(request.device_fingerprint)
            profile_id = profile['profile_id']
            logger.info(f"  Using profile {profile_id[:8]}... (authenticated: {profile['is_authenticated']})")
        
        session = memory.create_session(
            student_name=request.student_name,
            grade=request.grade,
            subject=request.subject.value,
            topic=request.topic,
            profile_id=profile_id
        )
        
        session_id = session['session_id']
        
        welcome_msg = get_welcome_message(
            request.student_name,
            request.grade,
            request.subject.value,
            request.topic
        )
        
        suggested_topics = get_topic_suggestions(request.grade, request.subject.value)
        
        memory.save_message(session_id, "tutor", welcome_msg)
        
        logger.info(f"✓ Session created: {session_id[:8]}...")
        
        return SessionStartResponse(
            session_id=session_id,
            profile_id=profile_id or "anonymous",
            student_name=request.student_name,
            grade=request.grade,
            subject=request.subject.value,
            welcome_message=welcome_msg,
            created_at=session['created_at'],
            suggested_topics=suggested_topics
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating session: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create session: {str(e)}"
        )


@app.get("/session/{session_id}/history", response_model=ConversationHistory, tags=["Session"])
async def get_session_history(session_id: str):
    try:
        session = memory.get_session(session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session not found or expired"
            )
        
        messages = memory.get_history(session_id, limit=100)  # Get more for history view
        
        duration = memory.get_session_duration(session_id)
        
        message_objects = [
            Message(
                role=msg['role'],
                content=msg['content'],
                timestamp=msg['timestamp']
            )
            for msg in messages
        ]
        
        return ConversationHistory(
            session_id=session_id,
            student_name=session['student_name'],
            grade=session['grade'],
            subject=session['subject'],
            messages=message_objects,
            session_duration_minutes=duration
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve history"
        )


@app.get("/session/{session_id}/summary", response_model=SessionSummaryResponse, tags=["Session"])
async def get_session_summary(session_id: str):
    try:
        session = memory.get_session(session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session not found or expired"
            )
        
        agent = get_agent()
        summary = agent.get_session_summary(
            session_id,
            session['grade'],
            session['subject']
        )
        
        duration = memory.get_session_duration(session_id)
        message_count = session.get('message_count', 0)
        
        history = memory.get_history(session_id, limit=50)
        topics_covered = _extract_topics(history, session['subject'])
        
        return SessionSummaryResponse(
            session_id=session_id,
            student_name=session['student_name'],
            grade=session['grade'],
            subject=session['subject'],
            topics_covered=topics_covered,
            session_duration_minutes=duration,
            message_count=message_count,
            summary_message=summary
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating summary: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate summary"
        )


@app.delete("/session/{session_id}", tags=["Session"])
async def delete_session(session_id: str):
    try:
        session = memory.get_session(session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session not found"
            )
        
        memory.delete_session(session_id)
        
        return {"message": "Session deleted"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting session: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete session"
        )


@app.post("/chat", response_model=ChatResponse, tags=["Chat"])
@limiter.limit("60/minute")
async def chat(request: Request, chat_request: ChatRequest):
    try:
        logger.info(f"Chat request for session {chat_request.session_id[:8]}...")
        
        session = memory.get_session(chat_request.session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session not found or expired"
            )
        
        agent = get_agent()
        result = agent.process_message(
            session_id=chat_request.session_id,
            message=chat_request.message
        )
        
        logger.info(f"✓ Generated response for session {chat_request.session_id[:8]}...")
        
        return ChatResponse(
            response=result['response'],
            session_id=chat_request.session_id,
            timestamp=result['timestamp'],
            hint_available=result['hint_available']
        )
    
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error processing chat: {e}")
        
        return ChatResponse(
            response="I'm having a little trouble thinking right now. Can you ask me that again? 🤔",
            session_id=chat_request.session_id,
            timestamp=datetime.utcnow(),
            hint_available=True
        )


@app.post("/hint", response_model=HintResponse, tags=["Chat"])
@limiter.limit("60/minute")
async def get_hint(request: Request, hint_request: HintRequest):
    try:
        session = memory.get_session(hint_request.session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session not found or expired"
            )
        
        agent = get_agent()
        hint = agent.get_hint(
            hint_request.session_id,
            hint_request.context,
            session['grade'],
            session['subject']
        )
        
        return HintResponse(
            hint=hint,
            session_id=hint_request.session_id
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating hint: {e}")
        return HintResponse(
            hint="Try breaking the problem into smaller steps and think about what you already know! 💡",
            session_id=hint_request.session_id
        )


@app.post("/admin/expire-sessions", tags=["Admin"])
async def expire_old_sessions():
    try:
        expired_count = memory.expire_old_sessions(hours=24)
        return {
            "message": "Sessions expired",
            "expired_count": expired_count
        }
    except Exception as e:
        logger.error(f"Error expiring sessions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to expire sessions"
        )


def _extract_topics(history: List[dict], subject: str) -> List[str]:

    topics = set()
    
    topic_keywords = {
        "maths": ["fraction", "integer", "equation", "algebra", "geometry", 
                  "percentage", "ratio", "decimal", "number", "addition",
                  "subtraction", "multiplication", "division", "polynomial"],
        "science": ["cell", "plant", "animal", "force", "energy", "light",
                    "sound", "matter", "atom", "molecule", "ecosystem"],
        "physics": ["motion", "force", "energy", "light", "electricity",
                    "magnetism", "wave", "gravity", "momentum"],
        "chemistry": ["atom", "molecule", "reaction", "acid", "base",
                      "element", "compound", "bond", "periodic"],
        "biology": ["cell", "plant", "animal", "organ", "tissue",
                    "reproduction", "evolution", "ecosystem"]
    }
    
    keywords = topic_keywords.get(subject.lower(), [])
    
    for msg in history:
        content_lower = msg['content'].lower()
        for keyword in keywords:
            if keyword in content_lower:
                topics.add(keyword.title())
    
    return list(topics)[:5] if topics else ["General " + subject.title()]


@app.post("/auth/magic-link", response_model=MagicLinkResponse, tags=["Authentication"])
async def request_magic_link(request: MagicLinkRequest, req: Request):
    try:
        logger.info(f"Magic link requested for profile {request.profile_id[:8]}...")
        
        client_ip = req.client.host if req.client else None
        user_agent = req.headers.get("user-agent")
        
        # Generate magic link
        magic_data = profile_manager.request_magic_link(
            profile_id=request.profile_id,
            email=request.email,
            ip_address=client_ip,
            user_agent=user_agent
        )
        
        email_sent = email_service.send_magic_link(
            to_email=magic_data['email'],
            magic_token=magic_data['magic_token'],
            expires_hours=24
        )
        
        if not email_sent:
            logger.warning(f"Failed to send email to {request.email}")
        
        return MagicLinkResponse(
            message="Check your email for the login link",
            email=request.email,
            expires_in_hours=24
        )
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error requesting magic link: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send magic link"
        )


@app.post("/auth/verify", response_model=MagicLinkVerifyResponse, tags=["Authentication"])
async def verify_magic_link(request: MagicLinkVerifyRequest):
    try:
        profile = profile_manager.verify_magic_link(request.token)
        
        if not profile:
            return MagicLinkVerifyResponse(
                success=False,
                message="Invalid or expired link. Please request a new one."
            )
        
        logger.info(f"✓ Verified magic link for profile {profile['profile_id'][:8]}...")
        
        return MagicLinkVerifyResponse(
            success=True,
            profile_id=profile['profile_id'],
            message="Successfully authenticated!"
        )
    
    except Exception as e:
        logger.error(f"Error verifying magic link: {e}")
        return MagicLinkVerifyResponse(
            success=False,
            message="Failed to verify link. Please try again."
        )


@app.get("/profile/{profile_id}", response_model=ProfileResponse, tags=["Authentication"])
async def get_profile(profile_id: str):
    try:
        return ProfileResponse(
            profile_id=profile_id,
            is_authenticated=False,
            preferred_name=None,
            default_grade=None,
            learning_style=None,
            created_at=datetime.utcnow(),
            last_active=datetime.utcnow()
        )
    except Exception as e:
        logger.error(f"Error getting profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found"
        )


if __name__ == "__main__":
    import uvicorn
    
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", 8000))
    
    print("\n" + "="*60)
    print("EduMentor - Starting...")
    print("="*60)
    print(f"Host: {host}")
    print(f"Port: {port}")
    print(f"Docs: http://localhost:{port}/docs")
    print("="*60 + "\n")
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info"
    )
