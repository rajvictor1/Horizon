"""Email only the headlines and links from the newest Horizon summary.

Reads GMAIL_ADDRESS and GMAIL_APP_PASSWORD from the environment.
"""
import os
import re
import smtplib
import sys
from email.message import EmailMessage
from pathlib import Path

SUMMARIES = Path("data/summaries")
# Overview lines look like: "3. [Title](https://...) ..."
OVERVIEW_ITEM = re.compile(r"^\s*\d+\.\s+\[(.+?)\]\((https?://[^)\s]+)\)")
# Fallback: any markdown link to a web page.
MAX_HEADLINES = 5
ANY_LINK = re.compile(r"\[(.+?)\]\((https?://[^)\s]+)\)")


def newest_summary() -> Path:
    files = [p for p in SUMMARIES.rglob("*.md") if p.is_file()]
    if not files:
        sys.exit("No summary markdown found in data/summaries")
    return max(files, key=lambda p: p.stat().st_mtime)


def headlines(text: str) -> list[str]:
    lines, seen = [], set()
    profile, shown = None, None
    for raw in text.splitlines():
        if raw.startswith("## "):
            profile = raw[3:].strip()
            continue
        if raw.startswith("**") and raw.endswith("**"):
            profile = raw.strip("*").strip()
            continue
        m = OVERVIEW_ITEM.match(raw)
        if not m:
            continue
        title, url = m.group(1).strip(), m.group(2)
        if url in seen:
            continue
        seen.add(url)
        if profile and profile != shown:
            lines.append(f"\n{profile}")
            shown = profile
        lines.append(f"- {title}\n  {url}")
        if sum(1 for x in lines if x.startswith("- ")) >= MAX_HEADLINES:
            break
    if not lines:  # overview missing: fall back to every link in the file
        for m in ANY_LINK.finditer(text):
            title, url = m.group(1).strip(), m.group(2)
            if url not in seen:
                seen.add(url)
                lines.append(f"- {title}\n  {url}")
    return lines


def main() -> None:
    address = os.environ["GMAIL_ADDRESS"]
    password = os.environ["GMAIL_APP_PASSWORD"]
    path = newest_summary()
    items = headlines(path.read_text(encoding="utf-8"))
    if not items:
        sys.exit(f"No headlines found in {path}")

    body = f"Horizon AI headlines ({path.stem})\n" + "\n".join(items).lstrip("\n") + "\n"
    msg = EmailMessage()
    msg["Subject"] = f"Horizon AI headlines: {path.stem}"
    msg["From"] = address
    msg["To"] = address
    msg.set_content(body)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(address, password)
        smtp.send_message(msg)
    print(f"Sent {len(items)} headline entries from {path} to {address}")


if __name__ == "__main__":
    main()
