"""
memory.py - Session and Conversation Memory

SQLAlchemy-based storage for sessions and conversation history.
Uses SQLite for development. Handles session creation, message storage, and automatic expiry.

Future work:
- User authentication and multi-user support
- Cross-session memory for long-term learning tracking
- Analytics dashboard integration
"""

import uuid
import os
from datetime import datetime, timedelta
from typing import List, Optional, Dict
from pathlib import Path
import logging
from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, ForeignKey, Index, Text, text
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# SQLAlchemy Base
Base = declarative_base()


class Session(Base):
    """SQLAlchemy model for learning sessions"""
    __tablename__ = 'sessions'
    
    session_id = Column(String(36), primary_key=True)
    profile_id = Column(String(36), nullable=True, index=True)  # Links to anonymous profile
    student_name = Column(String(50), nullable=False)
    grade = Column(Integer, nullable=False)
    subject = Column(String(50), nullable=False)
    topic = Column(String(200), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_activity = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    message_count = Column(Integer, default=0)
    question_count = Column(Integer, default=0, nullable=False)
    learning_goal = Column(String(200), nullable=True)
    lesson_phase = Column(String(40), default="goal", nullable=False)
    mastery_score = Column(Integer, default=0, nullable=False)
    diagnostic_count = Column(Integer, default=0, nullable=False)
    last_concept = Column(String(200), nullable=True)
    
    # Create indexes
    __table_args__ = (
        Index('idx_sessions_active', 'is_active', 'last_activity'),
        Index('idx_sessions_profile', 'profile_id'),
    )


class Message(Base):
    """SQLAlchemy model for conversation messages"""
    __tablename__ = 'messages'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), ForeignKey('sessions.session_id'), nullable=False)
    role = Column(String(10), nullable=False)  # 'student' or 'tutor'
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    # Create indexes
    __table_args__ = (
        Index('idx_messages_session', 'session_id'),
    )


class SessionMemory:
    
    def __init__(self, db_url: str = None):
        if db_url is None:
            db_url = os.getenv('DATABASE_URL', 'sqlite:///./edumentor.db')
        
        # Ensure we're using a local path for SQLite
        if db_url.startswith('sqlite:///./'):
            db_path = db_url.replace('sqlite:///./', '')
            db_url = f'sqlite:///{Path(__file__).parent / db_path}'
        
        self.engine = create_engine(db_url, echo=False)
        self.SessionLocal = sessionmaker(bind=self.engine)
        self._init_database()
    
    def _init_database(self):
        Base.metadata.create_all(self.engine)
        self._migrate_existing_schema()
        logger.info("✓ Database initialized successfully")

    def _migrate_existing_schema(self):
        with self.engine.begin() as conn:
            table_info = conn.execute(text("PRAGMA table_info(sessions)")).fetchall()
            columns = {row[1] for row in table_info}

            if not columns:
                return

            if "profile_id" not in columns:
                conn.execute(text("ALTER TABLE sessions ADD COLUMN profile_id TEXT"))
                logger.info("✓ Added missing sessions.profile_id column")

            if "question_count" not in columns:
                conn.execute(
                    text("ALTER TABLE sessions ADD COLUMN question_count INTEGER DEFAULT 0 NOT NULL")
                )
                logger.info("✓ Added missing sessions.question_count column")

            if "learning_goal" not in columns:
                conn.execute(text("ALTER TABLE sessions ADD COLUMN learning_goal TEXT"))
                logger.info("✓ Added missing sessions.learning_goal column")

            if "lesson_phase" not in columns:
                conn.execute(
                    text("ALTER TABLE sessions ADD COLUMN lesson_phase TEXT DEFAULT 'goal' NOT NULL")
                )
                logger.info("✓ Added missing sessions.lesson_phase column")

            if "mastery_score" not in columns:
                conn.execute(
                    text("ALTER TABLE sessions ADD COLUMN mastery_score INTEGER DEFAULT 0 NOT NULL")
                )
                logger.info("✓ Added missing sessions.mastery_score column")

            if "diagnostic_count" not in columns:
                conn.execute(
                    text("ALTER TABLE sessions ADD COLUMN diagnostic_count INTEGER DEFAULT 0 NOT NULL")
                )
                logger.info("✓ Added missing sessions.diagnostic_count column")

            if "last_concept" not in columns:
                conn.execute(text("ALTER TABLE sessions ADD COLUMN last_concept TEXT"))
                logger.info("✓ Added missing sessions.last_concept column")

            conn.execute(text("CREATE INDEX IF NOT EXISTS idx_sessions_profile ON sessions(profile_id)"))
    
    def create_session(self, student_name: str, grade: int, subject: str, topic: str = None, profile_id: str = None) -> Dict:
        session_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        db = self.SessionLocal()
        try:
            initial_goal = topic if topic else subject
            initial_phase = "diagnostic" if topic else "goal"

            new_session = Session(
                session_id=session_id,
                profile_id=profile_id,
                student_name=student_name,
                grade=grade,
                subject=subject,
                topic=topic,
                created_at=now,
                last_activity=now,
                is_active=True,
                message_count=0,
                question_count=0,
                learning_goal=initial_goal,
                lesson_phase=initial_phase,
                mastery_score=0,
                diagnostic_count=0,
                last_concept=topic
            )
            db.add(new_session)
            db.commit()
            
            logger.info(f"✓ Created session {session_id[:8]}... for {student_name}, Grade {grade} {subject}")
            
            return {
                "session_id": session_id,
                "profile_id": profile_id,
                "student_name": student_name,
                "grade": grade,
                "subject": subject,
                "topic": topic,
                "created_at": now,
                "is_active": True,
                "message_count": 0,
                "question_count": 0,
                "learning_goal": initial_goal,
                "lesson_phase": initial_phase,
                "mastery_score": 0,
                "diagnostic_count": 0,
                "last_concept": topic
            }
        except Exception as e:
            db.rollback()
            logger.error(f"Error creating session: {e}")
            raise
        finally:
            db.close()
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        db = self.SessionLocal()
        try:
            session = db.query(Session).filter(
                Session.session_id == session_id,
                Session.is_active == True
            ).first()
            
            if session:
                return {
                    "session_id": session.session_id,
                    "profile_id": session.profile_id,
                    "student_name": session.student_name,
                    "grade": session.grade,
                    "subject": session.subject,
                    "topic": session.topic,
                    "created_at": session.created_at,
                    "last_activity": session.last_activity,
                    "is_active": session.is_active,
                    "message_count": session.message_count,
                    "question_count": session.question_count,
                    "learning_goal": session.learning_goal,
                    "lesson_phase": session.lesson_phase,
                    "mastery_score": session.mastery_score,
                    "diagnostic_count": session.diagnostic_count,
                    "last_concept": session.last_concept
                }
            return None
        finally:
            db.close()

    def get_question_count(self, session_id: str) -> int:
        db = self.SessionLocal()
        try:
            session = db.query(Session).filter(
                Session.session_id == session_id,
                Session.is_active == True
            ).first()
            if not session:
                return 0
            return int(session.question_count or 0)
        finally:
            db.close()

    def set_question_count(self, session_id: str, count: int) -> None:
        db = self.SessionLocal()
        try:
            normalized_count = max(0, int(count))
            db.query(Session).filter(
                Session.session_id == session_id
            ).update({Session.question_count: normalized_count})
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def get_lesson_state(self, session_id: str) -> Dict:
        db = self.SessionLocal()
        try:
            session = db.query(Session).filter(
                Session.session_id == session_id,
                Session.is_active == True
            ).first()
            if not session:
                return {
                    "learning_goal": None,
                    "lesson_phase": "goal",
                    "mastery_score": 0,
                    "diagnostic_count": 0,
                    "last_concept": None
                }
            return {
                "learning_goal": session.learning_goal,
                "lesson_phase": session.lesson_phase,
                "mastery_score": session.mastery_score,
                "diagnostic_count": session.diagnostic_count,
                "last_concept": session.last_concept
            }
        finally:
            db.close()

    def set_lesson_state(
        self,
        session_id: str,
        learning_goal: Optional[str] = None,
        lesson_phase: Optional[str] = None,
        mastery_score: Optional[int] = None,
        diagnostic_count: Optional[int] = None,
        last_concept: Optional[str] = None
    ) -> None:
        """Persist lesson state updates for a session."""
        updates = {}
        if learning_goal is not None:
            updates["learning_goal"] = learning_goal
        if lesson_phase is not None:
            updates["lesson_phase"] = lesson_phase
        if mastery_score is not None:
            updates["mastery_score"] = max(0, int(mastery_score))
        if diagnostic_count is not None:
            updates["diagnostic_count"] = max(0, int(diagnostic_count))
        if last_concept is not None:
            updates["last_concept"] = last_concept

        if not updates:
            return

        db = self.SessionLocal()
        try:
            db.query(Session).filter(
                Session.session_id == session_id
            ).update(updates)
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
    
    def save_message(self, session_id: str, role: str, content: str) -> bool:
        db = self.SessionLocal()
        try:
            # Create message
            new_message = Message(
                session_id=session_id,
                role=role,
                content=content,
                timestamp=datetime.utcnow()
            )
            db.add(new_message)
            
            session = db.query(Session).filter(Session.session_id == session_id).first()
            if session:
                session.last_activity = datetime.utcnow()
                session.message_count = (session.message_count or 0) + 1
            
            db.commit()
            logger.debug(f"Saved {role} message for session {session_id[:8]}...")
            return True
        except Exception as e:
            db.rollback()
            logger.error(f"Error saving message: {e}")
            return False
        finally:
            db.close()
    
    def get_history(self, session_id: str, limit: int = 20) -> List[Dict]:
        db = self.SessionLocal()
        try:
            messages = db.query(Message).filter(
                Message.session_id == session_id
            ).order_by(Message.timestamp.asc()).limit(limit).all()
            
            return [
                {
                    "role": msg.role,
                    "content": msg.content,
                    "timestamp": msg.timestamp
                }
                for msg in messages
            ]
        finally:
            db.close()
    
    def get_session_duration(self, session_id: str) -> float:
        db = self.SessionLocal()
        try:
            session = db.query(Session).filter(Session.session_id == session_id).first()
            if session:
                duration = (session.last_activity - session.created_at).total_seconds() / 60
                return round(duration, 2)
            return 0.0
        finally:
            db.close()
    
    def expire_old_sessions(self, hours: int = 24) -> int:
        db = self.SessionLocal()
        try:
            expiry_time = datetime.utcnow() - timedelta(hours=hours)
            
            result = db.query(Session).filter(
                Session.last_activity < expiry_time,
                Session.is_active == True
            ).update({Session.is_active: False})
            
            db.commit()
            
            if result > 0:
                logger.info(f"Expired {result} old sessions")
            return result
        except Exception as e:
            db.rollback()
            logger.error(f"Error expiring sessions: {e}")
            return 0
        finally:
            db.close()
    
    def delete_session(self, session_id: str) -> bool:
        db = self.SessionLocal()
        try:
            # Delete messages first (due to foreign key)
            db.query(Message).filter(Message.session_id == session_id).delete()
            # Delete session
            db.query(Session).filter(Session.session_id == session_id).delete()
            db.commit()
            
            logger.info(f"Deleted session {session_id[:8]}...")
            return True
        except Exception as e:
            db.rollback()
            logger.error(f"Error deleting session: {e}")
            return False
        finally:
            db.close()
    
    def get_full_history(self, session_id: str) -> List[Dict]:
        db = self.SessionLocal()
        try:
            messages = db.query(Message).filter(
                Message.session_id == session_id
            ).order_by(Message.timestamp.asc()).all()
            
            return [
                {
                    "role": msg.role,
                    "content": msg.content,
                    "timestamp": msg.timestamp
                }
                for msg in messages
            ]
        finally:
            db.close()
    
    def get_profile_sessions(self, profile_id: str, limit: int = 10) -> List[Dict]:
        db = self.SessionLocal()
        try:
            sessions = db.query(Session).filter(
                Session.profile_id == profile_id,
                Session.is_active == True
            ).order_by(Session.created_at.desc()).limit(limit).all()
            
            return [
                {
                    "session_id": s.session_id,
                    "subject": s.subject,
                    "topic": s.topic,
                    "grade": s.grade,
                    "created_at": s.created_at,
                    "message_count": s.message_count
                }
                for s in sessions
            ]
        finally:
            db.close()


# Singleton instance
_memory_instance = None


def get_singleton(db_url: str = None) -> SessionMemory:
    global _memory_instance
    if _memory_instance is None:
        _memory_instance = SessionMemory(db_url)
    return _memory_instance

def get_memory(db_url: str = None) -> SessionMemory:
    return get_singleton(db_url)
