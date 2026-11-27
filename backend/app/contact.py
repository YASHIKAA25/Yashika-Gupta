import asyncio
import smtplib
from email.message import EmailMessage


def configured(s) -> bool:
    return bool(s.web3forms_access_key.strip() or (s.smtp_host and s.smtp_user and s.smtp_pass))


def _send(s, d):
    m = EmailMessage()
    m["Subject"], m["From"], m["To"], m["Reply-To"] = f"[Portfolio] {d['subject']}", s.smtp_user, s.contact_to, d["email"]
    m.set_content(f"From: {d['name']} <{d['email']}>\n\n{d['message']}")
    with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=15) as c:
        c.starttls()
        c.login(s.smtp_user, s.smtp_pass)
        c.send_message(m)


async def send(s, d):
    await asyncio.to_thread(_send, s, d)
