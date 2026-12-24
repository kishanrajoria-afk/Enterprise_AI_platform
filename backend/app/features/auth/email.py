import smtplib
import ssl
from email.message import EmailMessage

from fastapi import HTTPException

from app.core.config import settings


def send_email_otp(recipient: str, code: str) -> None:
    if not settings.smtp_host or not settings.smtp_from_email:
        raise HTTPException(
            status_code=503,
            detail="Email MFA is not available because SMTP is not configured",
        )
    message = EmailMessage()
    message["Subject"] = "Your JKAIVerse verification code"
    message["From"] = settings.smtp_from_email
    message["To"] = recipient
    message.set_content(
        f"Your JKAIVerse verification code is {code}. "
        "It expires in 10 minutes and can only be used once."
    )
    if settings.environment.lower() == "production" and not settings.smtp_use_starttls:
        raise HTTPException(status_code=503, detail="Production email MFA requires SMTP STARTTLS")
    context = ssl.create_default_context()
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as client:
            if settings.smtp_use_starttls:
                client.starttls(context=context)
            if settings.smtp_username:
                client.login(settings.smtp_username, settings.smtp_password or "")
            client.send_message(message)
    except (smtplib.SMTPException, OSError) as exc:
        raise HTTPException(status_code=503, detail="Could not deliver the verification email") from exc
