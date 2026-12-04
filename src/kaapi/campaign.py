"""Campaign segmentation and messaging helpers (Phase 4)."""

from __future__ import annotations

from pathlib import Path
import re


WHATSAPP_WINBACK_TEMPLATE = (
    "Hi {first_name}, we miss you at Kaapi Kart! ☕ Your {points} points are waiting. "
    "Visit any store or kaapikart.in by {expiry_date} and get 50 bonus points on a bill "
    "above ₹300. See you soon! Reply STOP to opt out."
)


def render_winback_whatsapp(first_name: str, points: int, expiry_date: str) -> str:
    """Render the WhatsApp win-back message with customer-specific values."""
    return WHATSAPP_WINBACK_TEMPLATE.format(
        first_name=first_name,
        points=points,
        expiry_date=expiry_date,
    )


def extract_email_body(email_md_path: str | Path = "content/task4_email.md") -> str:
    """Read task4_email.md and return the body below the To/CC/Subject header."""
    text = Path(email_md_path).read_text(encoding="utf-8")
    lines = text.splitlines()
    # Skip header lines (To, CC, Subject) and leading blank lines
    body_lines: list[str] = []
    past_header = False
    for line in lines:
        if not past_header:
            if line.startswith("**To:**") or line.startswith("**CC:**") or line.startswith("**Subject:**"):
                continue
            if not line.strip():
                continue
            past_header = True
        body_lines.append(line)
    return "\n".join(body_lines).strip()


def count_words(text: str) -> int:
    """Count whitespace-separated words in text."""
    return len(re.findall(r"\S+", text))
