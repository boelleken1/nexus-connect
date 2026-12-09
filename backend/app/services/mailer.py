import asyncio
import smtplib
import ssl
from email.message import EmailMessage


class MailError(Exception):
    pass


def _send(mail: dict, to: str, subject: str, body: str) -> None:
    message = EmailMessage()
    message["From"] = mail["sender"]
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    context = ssl.create_default_context()
    port = mail["port"]
    if port == 465:
        server = smtplib.SMTP_SSL(mail["host"], port, timeout=15, context=context)
    else:
        server = smtplib.SMTP(mail["host"], port, timeout=15)
    with server:
        if port != 465 and mail["tls"]:
            server.starttls(context=context)
        if mail.get("user") and mail.get("password"):
            server.login(mail["user"], mail["password"])
        server.send_message(message)


async def send_mail(mail: dict, to: str, subject: str, body: str) -> None:
    if not (mail.get("host") and mail.get("sender")):
        raise MailError("Email is not set up on this server")
    try:
        await asyncio.to_thread(_send, mail, to, subject, body)
    except (smtplib.SMTPException, OSError, ssl.SSLError) as exc:
        raise MailError("The mail server did not accept the message") from exc
