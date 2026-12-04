"""HTML and PDF report generation via Jinja2 and Playwright Chromium (Phase 5)."""

from __future__ import annotations

from datetime import date
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape
import markdown
import pandas as pd
from playwright.sync_api import sync_playwright
import yaml

from kaapi.campaign import extract_email_body
from kaapi.clean import clean_customers
from kaapi.loyalty import compute_ledger, load_loyalty_rules, run_loyalty


def load_report_config(config_path: str | Path = "config/report.yaml") -> dict[str, Any]:
    """Load report metadata and layout configuration from YAML."""
    with open(config_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def _strip_leading_h1(md_text: str) -> str:
    """Remove a leading '# Title' line so section headers are not duplicated."""
    lines = md_text.splitlines()
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
    return "\n".join(lines).lstrip()


def _md_to_html(md_path: str | Path, strip_h1: bool = True) -> str:
    """Read a markdown file and render it to HTML with tables support."""
    text = Path(md_path).read_text(encoding="utf-8")
    if strip_h1:
        text = _strip_leading_h1(text)
    return markdown.markdown(text, extensions=["tables"])


def _parse_email_meta(email_md_path: str | Path = "content/task4_email.md") -> dict[str, str]:
    """Extract To, CC, Subject, and HTML body from task4_email.md."""
    text = Path(email_md_path).read_text(encoding="utf-8")
    to_val = ""
    cc_val = ""
    subject_val = ""
    for line in text.splitlines():
        if line.startswith("**To:**"):
            to_val = line.replace("**To:**", "").strip()
        elif line.startswith("**CC:**"):
            cc_val = line.replace("**CC:**", "").strip()
        elif line.startswith("**Subject:**"):
            subject_val = line.replace("**Subject:**", "").strip()

    body_md = extract_email_body(email_md_path)
    body_html = markdown.markdown(body_md, extensions=["tables", "nl2br"])
    return {
        "to": to_val,
        "cc": cc_val,
        "subject": subject_val,
        "body_html": body_html,
    }


def _count_collected_tests() -> int:
    """Count pytest test cases dynamically so the appendix never hard-codes counts."""
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q"],
        capture_output=True,
        text=True,
        check=False,
    )
    node_lines = [line for line in proc.stdout.splitlines() if "::" in line]
    return len(node_lines)


def _count_risks(task1_md_path: str | Path = "content/task1_golive_plan.md") -> int:
    """Count numbered risks in Task 1 markdown."""
    text = Path(task1_md_path).read_text(encoding="utf-8")
    return len(re.findall(r"\*\*\d+\.\s", text))


def generate_report(
    report_config_path: str | Path = "config/report.yaml",
    template_dir: str | Path = "templates",
    template_name: str = "report.html.j2",
) -> tuple[Path, Path]:
    """Regenerate clean data & loyalty ledger, then render HTML and A4 PDF."""
    meta = load_report_config(report_config_path)

    # Regenerate upstream CSV outputs end-to-end
    clean_customers()
    run_loyalty()

    # Load generated CSVs as strings where appropriate so formatting is preserved
    clean_df = pd.read_csv(
        "data/clean/customers_clean.csv", dtype=str, keep_default_na=False, encoding="utf-8"
    )
    issues_df = pd.read_csv(
        "data/clean/issues_log.csv", dtype=str, keep_default_na=False, encoding="utf-8"
    )
    excluded_df = pd.read_csv(
        "data/clean/excluded.csv", dtype=str, keep_default_na=False, encoding="utf-8"
    )
    waterfall_df = pd.read_csv(
        "data/clean/count_waterfall.csv", dtype=str, keep_default_na=False, encoding="utf-8"
    )
    ledger_df = pd.read_csv(
        "output/ananya_ledger.csv", dtype=str, keep_default_na=False, encoding="utf-8"
    )

    loyalty_rules = load_loyalty_rules("config/loyalty_rules.yaml")
    bills_df = pd.read_csv(
        "data/raw/ananya_bills.csv", dtype=str, keep_default_na=False, encoding="utf-8"
    )
    ananya_dob_str = clean_df[clean_df["xeno_id"] == "KK-0001"].iloc[0]["dob"]
    ananya_dob = date.fromisoformat(ananya_dob_str)

    # Compute alternative A2 scenario dynamically
    alt_rules = {**loyalty_rules, "multiplier_applies_to": "amount"}
    alt_ledger = compute_ledger(bills_df, alt_rules, dob=ananya_dob)
    alt_b5_points = int(alt_ledger[alt_ledger["bill_id"] == "B5"].iloc[0]["points_change"])
    alt_final_points = int(alt_ledger.iloc[-1]["running_balance"])

    ask_client_df = issues_df[issues_df["owner"] == "Ask client"]
    fix_myself_df = issues_df[issues_df["owner"] == "Fix myself"]

    final_ledger_row = ledger_df.iloc[-1]
    waterfall_summary = " → ".join(waterfall_df["rows_remaining"].tolist())

    glance = {
        "risk_count": _count_risks(),
        "issue_count": len(issues_df),
        "ask_client_count": len(ask_client_df),
        "fix_myself_count": len(fix_myself_df),
        "usable_customers": len(clean_df),
        "whatsapp_optin_count": int((clean_df["whatsapp_optin"] == "Yes").sum()),
        "final_points": final_ledger_row["running_balance"],
        "final_tier": final_ledger_row["tier_after"],
        "holdout_pct": 10,
    }

    env = Environment(
        loader=FileSystemLoader(str(template_dir)),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template(template_name)

    html_content = template.render(
        meta=meta,
        glance=glance,
        task1_html=_md_to_html("content/task1_golive_plan.md"),
        task2_questions_html=_md_to_html("content/task2_questions.md", strip_h1=False),
        task3b_html=_md_to_html("content/task3b_winback.md"),
        assumptions_html=_md_to_html("ASSUMPTIONS.md"),
        email=_parse_email_meta("content/task4_email.md"),
        issues_rows=issues_df.to_dict(orient="records"),
        ask_client_reasons=ask_client_df.to_dict(orient="records"),
        clean_rows=clean_df.to_dict(orient="records"),
        excluded_rows=excluded_df.to_dict(orient="records"),
        waterfall_rows=waterfall_df.to_dict(orient="records"),
        waterfall_summary=waterfall_summary,
        ledger_rows=ledger_df.to_dict(orient="records"),
        loyalty_rules=loyalty_rules,
        alt_b5_points=alt_b5_points,
        alt_final_points=alt_final_points,
        test_count=_count_collected_tests(),
    )

    html_path = Path(meta["output_html"])
    pdf_path = Path(meta["output_pdf"])
    html_path.parent.mkdir(parents=True, exist_ok=True)
    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    html_path.write_text(html_content, encoding="utf-8")

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(html_path.resolve().as_uri(), wait_until="networkidle")
        page.pdf(
            path=str(pdf_path),
            format="A4",
            margin={"top": "14mm", "right": "14mm", "bottom": "14mm", "left": "14mm"},
            print_background=True,
        )
        browser.close()

    return html_path, pdf_path


if __name__ == "__main__":
    html_out, pdf_out = generate_report()
    print(f"Generated {html_out} and {pdf_out}")
