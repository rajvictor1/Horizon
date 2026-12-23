"""Email the newest Horizon summary to the configured Gmail address.

Reads GMAIL_ADDRESS and GMAIL_APP_PASSWORD from the environment.
"""
import os
import smtplib
import sys
from email.message import EmailMessage
from pathlib import Path

SUMMARIES = Path("data/summaries")


def newest_summary() -> Path:
    files = [p for p in SUMMARIES.rglob("*.md") if p.is_file()]
    if not files:
        sys.exit("No summary markdown found in data/summaries")
    return max(files, key=lambda p: p.stat().st_mtime)


def main() -> None:
    address = os.environ["GMAIL_ADDRESS"]
    password = os.environ["GMAIL_APP_PASSWORD"]
    path = newest_summary()
    body = path.read_text(encoding="utf-8")

    msg = EmailMessage()
    msg["Subject"] = f"Horizon AI news digest: {path.stem}"
    msg["From"] = address
    msg["To"] = address
    msg.set_content(body)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(address, password)
        smtp.send_message(msg)
    print(f"Sent {path} to {address}")


if __name__ == "__main__":
    main()
