#!/usr/bin/env python3
"""Simple IMAP auto-responder example for booking agencies.

This script is intentionally minimal and uses rule-based intent detection.
It is meant as a safe starting point that can later be upgraded with LLMs.
"""

from __future__ import annotations

import argparse
import email
import imaplib
import os
import smtplib
from dataclasses import dataclass
from email.header import decode_header, make_header
from email.message import EmailMessage
from email.utils import parseaddr
from typing import Iterable


@dataclass
class Config:
    imap_host: str
    imap_user: str
    imap_password: str
    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_password: str
    smtp_security: str
    sender_name: str
    signature: str


@dataclass
class ParsedMail:
    uid: bytes
    from_email: str
    subject: str
    body: str


def get_env(name: str, default: str | None = None) -> str:
    value = os.getenv(name, default)
    if value is None or value == "":
        raise ValueError(f"Missing required environment variable: {name}")
    return value


def load_config() -> Config:
    smtp_security = get_env("SMTP_SECURITY", "starttls").lower()
    if smtp_security not in {"ssl", "starttls", "none"}:
        raise ValueError("SMTP_SECURITY must be one of: ssl, starttls, none")

    return Config(
        imap_host=get_env("IMAP_HOST"),
        imap_user=get_env("IMAP_USER"),
        imap_password=get_env("IMAP_PASSWORD"),
        smtp_host=get_env("SMTP_HOST"),
        smtp_port=int(get_env("SMTP_PORT", "587")),
        smtp_user=get_env("SMTP_USER"),
        smtp_password=get_env("SMTP_PASSWORD"),
        smtp_security=smtp_security,
        sender_name=get_env("AGENT_FROM_NAME", "Stockholm Boat Tours"),
        signature=get_env("AGENT_SIGNATURE", "Vänliga hälsningar,\nBooking Team"),
    )


def decode_mime_header(value: str | None) -> str:
    if not value:
        return "(no subject)"
    return str(make_header(decode_header(value)))


def extract_plain_text(msg: email.message.Message) -> str:
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            content_disposition = (part.get("Content-Disposition") or "").lower()
            if content_type == "text/plain" and "attachment" not in content_disposition:
                payload = part.get_payload(decode=True)
                if payload is None:
                    continue
                charset = part.get_content_charset() or "utf-8"
                return payload.decode(charset, errors="replace").strip()
    else:
        payload = msg.get_payload(decode=True)
        if payload is not None:
            charset = msg.get_content_charset() or "utf-8"
            return payload.decode(charset, errors="replace").strip()
    return ""


def fetch_unseen_emails(config: Config, limit: int) -> Iterable[ParsedMail]:
    with imaplib.IMAP4_SSL(config.imap_host) as imap:
        imap.login(config.imap_user, config.imap_password)
        imap.select("INBOX")

        status, data = imap.search(None, "UNSEEN")
        if status != "OK" or not data or not data[0]:
            return []

        uids = data[0].split()[-limit:]
        results: list[ParsedMail] = []

        for uid in uids:
            status, msg_data = imap.fetch(uid, "(RFC822)")
            if status != "OK" or not msg_data:
                continue

            raw = msg_data[0][1]
            msg = email.message_from_bytes(raw)
            from_email = parseaddr(msg.get("From", ""))[1]
            subject = decode_mime_header(msg.get("Subject"))
            body = extract_plain_text(msg)

            if not from_email:
                continue

            results.append(
                ParsedMail(uid=uid, from_email=from_email, subject=subject, body=body)
            )

        return results


def classify_email(subject: str, body: str) -> str:
    text = f"{subject}\n{body}".lower()

    if any(k in text for k in ["pris", "price", "kostar", "offer"]):
        return "price_inquiry"
    if any(k in text for k in ["ledig", "availability", "tillgänglig", "datum"]):
        return "availability"
    if any(k in text for k in ["avboka", "cancel", "omboka", "reschedule"]):
        return "change_or_cancel"
    return "general"


def build_reply(intent: str, original_body: str, signature: str) -> str:
    if intent == "price_inquiry":
        return (
            "Hej! Tack för ditt mejl.\n\n"
            "Vi hjälper dig gärna med prisförslag. Svara gärna med:\n"
            "- önskat datum och tid\n"
            "- antal personer\n"
            "- turens längd\n\n"
            "Så återkommer vi med exakt offert.\n\n"
            f"{signature}"
        )

    if intent == "availability":
        return (
            "Hej! Tack för förfrågan.\n\n"
            "Vi kontrollerar tillgänglighet med våra kaptener just nu.\n"
            "Svara gärna med önskad starttid och antal personer om det saknas,\n"
            "så kan vi bekräfta snabbare.\n\n"
            f"{signature}"
        )

    if intent == "change_or_cancel":
        return (
            "Hej! Vi hjälper dig gärna med ombokning/avbokning.\n\n"
            "Skicka gärna ditt bokningsnummer och önskat nytt datum/tid,\n"
            "så återkommer vi med alternativ.\n\n"
            f"{signature}"
        )

    return (
        "Hej! Tack för ditt mejl.\n\n"
        "Vi har tagit emot din förfrågan och återkommer så snart som möjligt.\n\n"
        f"{signature}"
    )


def send_reply(config: Config, to_email: str, subject: str, body: str) -> None:
    msg = EmailMessage()
    msg["From"] = f"{config.sender_name} <{config.smtp_user}>"
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    if config.smtp_security == "ssl":
        with smtplib.SMTP_SSL(config.smtp_host, config.smtp_port) as smtp:
            smtp.login(config.smtp_user, config.smtp_password)
            smtp.send_message(msg)
        return

    with smtplib.SMTP(config.smtp_host, config.smtp_port) as smtp:
        if config.smtp_security == "starttls":
            smtp.starttls()
        smtp.login(config.smtp_user, config.smtp_password)
        smtp.send_message(msg)


def mark_as_seen(config: Config, uid: bytes) -> None:
    with imaplib.IMAP4_SSL(config.imap_host) as imap:
        imap.login(config.imap_user, config.imap_password)
        imap.select("INBOX")
        imap.store(uid, "+FLAGS", "\\Seen")


def process_inbox(config: Config, limit: int, dry_run: bool, mark_seen_in_dry_run: bool) -> int:
    processed = 0
    emails = list(fetch_unseen_emails(config, limit=limit))

    for item in emails:
        intent = classify_email(item.subject, item.body)
        reply = build_reply(intent=intent, original_body=item.body, signature=config.signature)
        reply_subject = f"Re: {item.subject}"

        print("-" * 60)
        print(f"To: {item.from_email}")
        print(f"Intent: {intent}")
        print(f"Subject: {reply_subject}")
        print("Preview:")
        print(reply)

        if dry_run:
            print("[DRY-RUN] No email was sent.")
        else:
            send_reply(config, item.from_email, reply_subject, reply)
            print("[SENT]")

        should_mark_seen = (not dry_run) or mark_seen_in_dry_run
        if should_mark_seen:
            mark_as_seen(config, item.uid)
        processed += 1

    return processed


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="IMAP auto-responder example")
    parser.add_argument("--limit", type=int, default=10, help="Max unread emails to process")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Generate replies without sending emails",
    )
    parser.add_argument(
        "--mark-seen-in-dry-run",
        action="store_true",
        help="Mark emails as seen even in dry-run mode",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_config()
    processed = process_inbox(
        config,
        limit=args.limit,
        dry_run=args.dry_run,
        mark_seen_in_dry_run=args.mark_seen_in_dry_run,
    )
    print(f"Done. Processed {processed} email(s).")


if __name__ == "__main__":
    main()
