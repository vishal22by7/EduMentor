import uuid
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict
import logging
from sqlalchemy import create_engine, Column, String, DateTime, Boolean, Integer, Text, Index
from sqlalchemy.orm import sessionmaker, declarative_base
from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

Base = declarative_base()


class Profile(Base):
    """
    User profile - supports both anonymous and authenticated users.
    Anonymous users: device_fingerprint only
    Authenticated users: device_fingerprint + email_hash + magic_token
    """
    __tablename__ = 'profiles'
    
    profile_id = Column(String(36), primary_key=True)
    device_fingerprint = Column(String(64), unique=True, nullable=False, index=True)
    
    # Optional authentication (only if user chooses to save progress)
    email_hash = Column(String(64), nullable=True, index=True)  # Hashed for privacy
    magic_token = Column(String(64), nullable=True, unique=True, index=True)
    token_expires_at = Column(DateTime, nullable=True)
    is_authenticated = Column(Boolean, default=False)
    
    # Learning profile metadata
    preferred_name = Column(String(50), nullable=True)  # "Sam", not stored if anonymous
    default_grade = Column(Integer, nullable=True)
    learning_style = Column(String(20), nullable=True)  # visual, practical, verbal
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    last_active = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_profiles_fingerprint', 'device_fingerprint'),
        Index('idx_profiles_email', 'email_hash'),
        Index('idx_profiles_token', 'magic_token'),
    )


class MagicLinkRequest(Base):
    """
    Tracks magic link requests for security and rate limiting.
    Prevents spam/abuse of email sending.
    """
    __tablename__ = 'magic_link_requests'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    email_hash = Column(String(64), nullable=False, index=True)
    requested_at = Column(DateTime, default=datetime.utcnow)
    ip_address = Column(String(45), nullable=True)  # IPv4/IPv6
    user_agent = Column(Text, nullable=True)
    
    __table_args__ = (
        Index('idx_magic_requests_email', 'email_hash', 'requested_at'),
    )


class ProfileManager:    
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
        logger.info("✓ Profile database initialized")
    
    def get_or_create_profile(self, device_fingerprint: str) -> Dict:
        db = self.SessionLocal()
        try:
            # Hash fingerprint for storage (extra privacy layer)
            fingerprint_hash = self._hash_string(device_fingerprint)
            
            profile = db.query(Profile).filter(
                Profile.device_fingerprint == fingerprint_hash
            ).first()
            
            if profile:
                profile.last_active = datetime.utcnow()
                db.commit()
                
                logger.info(f"✓ Retrieved profile {profile.profile_id[:8]}... (anonymous: {not profile.is_authenticated})")
            else:
                profile_id = str(uuid.uuid4())
                profile = Profile(
                    profile_id=profile_id,
                    device_fingerprint=fingerprint_hash,
                    is_authenticated=False,
                    created_at=datetime.utcnow(),
                    last_active=datetime.utcnow()
                )
                db.add(profile)
                db.commit()
                
                logger.info(f"✓ Created anonymous profile {profile_id[:8]}...")
            
            return self._profile_to_dict(profile)
        
        except Exception as e:
            db.rollback()
            logger.error(f"Error managing profile: {e}")
            raise
        finally:
            db.close()
    
    def request_magic_link(
        self, 
        profile_id: str, 
        email: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> Dict:
        db = self.SessionLocal()
        try:
            email_hash = self._hash_string(email.lower().strip())
            
            recent_cutoff = datetime.utcnow() - timedelta(minutes=5)
            recent_requests = db.query(MagicLinkRequest).filter(
                MagicLinkRequest.email_hash == email_hash,
                MagicLinkRequest.requested_at > recent_cutoff
            ).count()
            
            if recent_requests >= 3:
                raise ValueError("Too many magic link requests. Please wait 5 minutes.")
            
            # Get profile
            profile = db.query(Profile).filter(Profile.profile_id == profile_id).first()
            if not profile:
                raise ValueError("Profile not found")
            
            # Generate secure magic token
            magic_token = secrets.token_urlsafe(32)  # 256-bit security
            token_hash = self._hash_string(magic_token)
            expires_at = datetime.utcnow() + timedelta(hours=24)  # Token valid for 24 hours
            
            # Update profile
            profile.email_hash = email_hash
            profile.magic_token = token_hash
            profile.token_expires_at = expires_at
            
            # Log request
            request_log = MagicLinkRequest(
                email_hash=email_hash,
                requested_at=datetime.utcnow(),
                ip_address=ip_address,
                user_agent=user_agent
            )
            db.add(request_log)
            db.commit()
            
            logger.info(f"✓ Generated magic link for profile {profile_id[:8]}...")
            
            return {
                "magic_token": magic_token,  # Send this in email (unhashed)
                "email": email,  # Return for email sending
                "expires_at": expires_at,
                "profile_id": profile_id
            }
        
        except Exception as e:
            db.rollback()
            logger.error(f"Error generating magic link: {e}")
            raise
        finally:
            db.close()
    
    def verify_magic_link(self, magic_token: str) -> Optional[Dict]:
        db = self.SessionLocal()
        try:
            token_hash = self._hash_string(magic_token)
            
            # Find profile with this token
            profile = db.query(Profile).filter(
                Profile.magic_token == token_hash
            ).first()
            
            if not profile:
                logger.warning("Invalid magic token")
                return None
            
            # Check expiration
            if profile.token_expires_at < datetime.utcnow():
                logger.warning(f"Expired magic token for profile {profile.profile_id[:8]}...")
                return None
            
            # Mark as authenticated
            profile.is_authenticated = True
            profile.last_active = datetime.utcnow()
            # Token is single-use, but keep it valid for 1 hour for multi-device login
            profile.token_expires_at = datetime.utcnow() + timedelta(hours=1)
            db.commit()
            
            logger.info(f"✓ Authenticated profile {profile.profile_id[:8]}... via magic link")
            
            return self._profile_to_dict(profile)
        
        except Exception as e:
            db.rollback()
            logger.error(f"Error verifying magic link: {e}")
            return None
        finally:
            db.close()
    
    def get_profile_by_email(self, email: str) -> Optional[Dict]:
        db = self.SessionLocal()
        try:
            email_hash = self._hash_string(email.lower().strip())
            
            profile = db.query(Profile).filter(
                Profile.email_hash == email_hash,
                Profile.is_authenticated == True
            ).first()
            
            if profile:
                return self._profile_to_dict(profile)
            return None
        
        finally:
            db.close()
    
    def update_profile_metadata(
        self, 
        profile_id: str, 
        preferred_name: Optional[str] = None,
        default_grade: Optional[int] = None,
        learning_style: Optional[str] = None
    ) -> bool:
        db = self.SessionLocal()
        try:
            profile = db.query(Profile).filter(Profile.profile_id == profile_id).first()
            if not profile:
                return False
            
            if preferred_name is not None:
                profile.preferred_name = preferred_name
            if default_grade is not None:
                profile.default_grade = default_grade
            if learning_style is not None:
                profile.learning_style = learning_style
            
            db.commit()
            logger.info(f"✓ Updated metadata for profile {profile_id[:8]}...")
            return True
        
        except Exception as e:
            db.rollback()
            logger.error(f"Error updating profile: {e}")
            return False
        finally:
            db.close()
    
    def _hash_string(self, value: str) -> str:
        """Hash string using SHA-256 for privacy."""
        return hashlib.sha256(value.encode()).hexdigest()
    
    def _profile_to_dict(self, profile: Profile) -> Dict:
        """Convert Profile model to dictionary."""
        return {
            "profile_id": profile.profile_id,
            "device_fingerprint": profile.device_fingerprint,
            "is_authenticated": profile.is_authenticated,
            "preferred_name": profile.preferred_name,
            "default_grade": profile.default_grade,
            "learning_style": profile.learning_style,
            "created_at": profile.created_at,
            "last_active": profile.last_active
        }


# Singleton instance
_profile_manager = None


def get_profile_manager(db_url: str = None) -> ProfileManager:
    """Get or create ProfileManager singleton."""
    global _profile_manager
    if _profile_manager is None:
        _profile_manager = ProfileManager(db_url)
    return _profile_manager

