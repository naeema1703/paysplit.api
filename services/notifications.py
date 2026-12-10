import os
import smtplib
from email.message import EmailMessage

def send_event_email(to_email: str, subject: str, body: str) -> bool:
    host = os.getenv("SMTP_HOST", "")
    port = int(os.getenv("SMTP_PORT", "465"))
    user = os.getenv("SMTP_USER", "")
    password = os.getenv("SMTP_PASS", "")
    sender = os.getenv("SMTP_FROM", "noreply@talentnation.ai")

    if not host or not password:
        return False

    msg = EmailMessage()
    msg["Subject"] = f"[PaySplit] {subject}"
    msg["From"] = sender
    msg["To"] = to_email
    msg.set_content(body)

    try:
        with smtplib.SMTP_SSL(host, port, timeout=15) as server:
            server.login(user, password)
            server.send_message(msg)
        return True
    except Exception:
        return False
