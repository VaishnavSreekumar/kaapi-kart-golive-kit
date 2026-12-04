"""Unit tests for Phase 4 campaign message, email, and Task 2 client questions."""

from pathlib import Path
import re

import pandas as pd

from kaapi.campaign import (
    count_words,
    extract_email_body,
    render_winback_whatsapp,
)
from kaapi.clean import clean_customers


def test_winback_whatsapp_under_300_chars():
    msg = render_winback_whatsapp(first_name="Ananya", points=754, expiry_date="20 Dec 2026")
    assert len(msg) < 300
    assert "Reply STOP to opt out." in msg


def test_winback_markdown_contains_template():
    md = Path("content/task3b_winback.md").read_text(encoding="utf-8")
    assert "Reply STOP to opt out." in md
    assert "10% random hold-out" in md


def test_task4_email_under_230_words_and_no_code_formatting():
    raw_md = Path("content/task4_email.md").read_text(encoding="utf-8")
    assert "`" not in raw_md
    body = extract_email_body("content/task4_email.md")
    words = count_words(body)
    assert 80 < words < 230
    assert "6 PM" in body
    assert "4 PM" in body


def test_task2_questions_match_ask_client_issues(tmp_path: Path):
    results = clean_customers(output_dir=tmp_path)
    issues_df = results["issues_log"]
    ask_ids = set(issues_df[issues_df["owner"] == "Ask client"]["issue_id"])

    questions_md = Path("content/task2_questions.md").read_text(encoding="utf-8")
    referenced_ids = set(re.findall(r"\bI\d{2}\b", questions_md))
    assert referenced_ids == ask_ids
