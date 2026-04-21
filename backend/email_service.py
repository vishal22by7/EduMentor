import os
import logging
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class EmailService:
    """
    Email service for sending magic links.
    
    Supports:
    - SMTP (Gmail, Outlook, custom)
    - SendGrid (future)
    - AWS SES (future)
    """
    
    def __init__(self):
        """Initialize email service with configured provider."""
        self.provider = os.getenv("EMAIL_PROVIDER", "smtp")
        self.from_email = os.getenv("FROM_EMAIL", "noreply@edumentor.com")
        self.from_name = os.getenv("FROM_NAME", "EduMentor")
        
        if self.provider == "smtp":
            self._init_smtp()
        
        logger.info(f"✓ Email service initialized ({self.provider})")
    
    def _init_smtp(self):
        """Initialize SMTP configuration."""
        self.smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_user = os.getenv("SMTP_USER")
        self.smtp_password = os.getenv("SMTP_PASSWORD")
        
        if not self.smtp_user or not self.smtp_password:
            logger.warning("SMTP credentials not configured - emails will not be sent")
    
    def send_magic_link(self, to_email: str, magic_token: str, expires_hours: int = 24) -> bool:
        
        base_url = os.getenv("FRONTEND_URL", "http://localhost:5173")
        magic_link = f"{base_url}/auth/verify?token={magic_token}"
        
        subject = "Your EduMentor Login Link"
        html_body = self._build_magic_link_html(magic_link, expires_hours)
        text_body = f"""
                    Hi!

                    Click this link to access your EduMentor account:

                    {magic_link}

                    This link will expire in {expires_hours} hours.

                    If you didn't request this, you can safely ignore this email.

                    Best regards,
                    The EduMentor Team
                    """
        
        if self.provider == "smtp":
            return self._send_smtp(to_email, subject, html_body, text_body)
        else:
            logger.error(f"Unsupported email provider: {self.provider}")
            return False
    
    def _send_smtp(self, to_email: str, subject: str, html_body: str, text_body: str) -> bool:
        try:
            import smtplib
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart
            
            if not self.smtp_user or not self.smtp_password:
                logger.warning(f"SMTP not configured - would send email to {to_email}")
                logger.info(f"Magic link (dev mode): {text_body}")
                return True  # Return True in dev mode
            
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = f"{self.from_name} <{self.from_email}>"
            msg['To'] = to_email
            
            # Attach both text and HTML versions
            part1 = MIMEText(text_body, 'plain')
            part2 = MIMEText(html_body, 'html')
            msg.attach(part1)
            msg.attach(part2)
            
            # Send via SMTP
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
            
            logger.info(f"✓ Sent magic link email to {to_email}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False
    
    def _build_magic_link_html(self, magic_link: str, expires_hours: int) -> str:
        return f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ text-align: center; padding: 20px 0; }}
        .logo {{ font-size: 24px; font-weight: bold; color: #4F46E5; }}
        .content {{ background: #f9fafb; padding: 30px; border-radius: 8px; margin: 20px 0; }}
        .button {{ display: inline-block; padding: 12px 24px; background: #4F46E5; color: white; text-decoration: none; border-radius: 6px; font-weight: 500; }}
        .footer {{ text-align: center; color: #6b7280; font-size: 14px; padding: 20px 0; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div class="logo">🎓 EduMentor</div>
        </div>
        
        <div class="content">
            <h2>Your Login Link is Ready!</h2>
            <p>Click the button below to access your EduMentor account:</p>
            
            <p style="text-align: center; margin: 30px 0;">
                <a href="{magic_link}" class="button">Access EduMentor</a>
            </p>
            
            <p style="color: #6b7280; font-size: 14px;">
                This link will expire in {expires_hours} hours.<br>
                If you didn't request this, you can safely ignore this email.
            </p>
        </div>
        
        <div class="footer">
            <p>Made by EduMentor</p>
            <p>Helping students learn, one concept at a time.</p>
        </div>
    </div>
</body>
</html>
"""


_email_service = None


def get_email_service() -> EmailService:
    """Get or create EmailService singleton."""
    global _email_service
    if _email_service is None:
        _email_service = EmailService()
    return _email_service


# Test function
if __name__ == "__main__":
    print("\n" + "="*60)
    print("Testing Email Service")
    print("="*60 + "\n")
    
    service = EmailService()
    
    # Test sending magic link (dev mode - no actual email)
    success = service.send_magic_link(
        "test@example.com",
        "test_magic_token_12345",
        24
    )
    
    print(f"✓ Magic link email {'sent' if success else 'failed'}")
    print("\n" + "="*60)
