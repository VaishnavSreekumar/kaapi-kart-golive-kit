"""Customer data cleaning and deduplication pipeline (Phase 2).

Reads raw customer records, normalises fields according to config/data_rules.yaml,
logs data quality issues, deduplicates by normalised mobile number, and writes
clean outputs to data/clean/.
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
import re
from typing import Any

import pandas as pd
import yaml


DEFAULT_TODAY = date(2026, 12, 4)
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def load_data_rules(config_path: str | Path = "config/data_rules.yaml") -> dict[str, Any]:
    """Load data cleaning rules from YAML configuration."""
    with open(config_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def normalise_mobile(
    raw: str, rules: dict[str, Any] | None = None
) -> tuple[str | None, str | None]:
    """Normalise an Indian mobile number to 10 digits starting with 6-9 (A1).

    Strips non-digits, removes leading '91' (when 12 digits) or '0' (when 11 digits),
    and validates length and leading digit.
    """
    mobile_cfg = (rules or {}).get("mobile", {})
    country_code = str(mobile_cfg.get("country_code", "91"))
    expected_len = int(mobile_cfg.get("length", 10))
    valid_starts = tuple(str(d) for d in mobile_cfg.get("valid_start_digits", ["6", "7", "8", "9"]))

    digits = re.sub(r"\D", "", str(raw or ""))
    if not digits:
        return None, "missing mobile"

    if len(digits) == expected_len + len(country_code) and digits.startswith(country_code):
        digits = digits[len(country_code):]
    elif len(digits) == expected_len + 1 and digits.startswith("0"):
        digits = digits[1:]

    if len(digits) != expected_len:
        return None, f"Only {len(digits)} digits, not a valid mobile"
    if not digits.startswith(valid_starts):
        return None, "invalid prefix"
    return digits, None


def parse_dob(
    raw: str, today: date = DEFAULT_TODAY
) -> tuple[str | None, str | None]:
    """Parse DOB from DD-MM-YYYY, DD/MM/YYYY, or YYYY-MM-DD to ISO YYYY-MM-DD (A7).

    Returns (None, issue) for missing, impossible, or future dates.
    """
    text = str(raw or "").strip()
    if not text:
        return None, "missing dob"

    for fmt in ("%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d"):
        try:
            parsed = datetime.strptime(text, fmt).date()
            if parsed > today:
                return None, "future date"
            return parsed.isoformat(), None
        except ValueError:
            continue

    return None, "invalid date"


def validate_email(raw: str) -> str | None:
    """Return stripped email if it matches something@domain.tld, else None."""
    text = str(raw or "").strip()
    if not text:
        return None
    if EMAIL_PATTERN.match(text):
        return text
    return None


def normalise_city(
    raw: str, rules: dict[str, Any]
) -> tuple[str, str | None]:
    """Normalise city aliases and flag cities outside the store footprint."""
    text = str(raw or "").strip()
    aliases = {k.lower(): v for k, v in rules.get("city_aliases", {}).items()}
    valid_cities = set(rules.get("valid_cities", ["Bangalore", "Chennai"]))

    normalised = aliases.get(text.lower(), text.title() if text else "")
    if normalised not in valid_cities:
        return normalised, "outside store footprint"
    return normalised, None


def is_test_record(row: pd.Series | dict[str, Any], rules: dict[str, Any]) -> bool:
    """Return True if the record matches any internal test-record marker (A8)."""
    markers = rules.get("test_record_markers", {})
    name_markers = [m.lower() for m in markers.get("names", [])]
    mobile_markers = set(str(m) for m in markers.get("mobiles", []))
    domain_markers = {d.lower() for d in markers.get("email_domains", [])}

    name = str(row.get("name", "")).strip().lower()
    if any(marker in name for marker in name_markers):
        return True

    digits = re.sub(r"\D", "", str(row.get("mobile", "")))
    if digits in mobile_markers or str(row.get("mobile", "")).strip() in mobile_markers:
        return True

    email = str(row.get("email", "")).strip().lower()
    if "@" in email:
        domain = email.split("@", 1)[1]
        if domain in domain_markers:
            return True

    return False


def _unique_join(values: list[str], sep: str = "; ") -> str:
    """Join non-empty strings while preserving order and removing duplicates."""
    seen: list[str] = []
    for val in values:
        cleaned = str(val or "").strip()
        if cleaned and cleaned not in seen:
            seen.append(cleaned)
    return sep.join(seen)


def _merge_group(group_rows: list[dict[str, Any]], xeno_id: str) -> tuple[dict[str, Any], bool]:
    """Merge rows sharing a normalised mobile into one customer profile (A1).

    Returns (merged_profile, is_shared_mobile_conflict).
    """
    names = _unique_join([r["name"] for r in group_rows], sep=" / ")
    distinct_names = [n.strip() for n in names.split(" / ") if n.strip()]
    shared_conflict = len(distinct_names) > 1

    if shared_conflict:
        display_name = f"To confirm: {' / '.join(distinct_names)}"
    else:
        display_name = distinct_names[0] if distinct_names else ""

    valid_emails = [r["email_clean"] for r in group_rows if r["email_clean"]]
    valid_dobs = [r["dob_clean"] for r in group_rows if r["dob_clean"]]
    cities = _unique_join([r["city_clean"] for r in group_rows])
    sources = _unique_join([r["source"] for r in group_rows])
    source_ids = _unique_join([r["customer_id"] for r in group_rows], sep=", ")
    optins = [r["whatsapp_optin"].strip() for r in group_rows if r["whatsapp_optin"].strip()]
    whatsapp_optin = "Yes" if any(v.lower() == "yes" for v in optins) else (optins[0] if optins else "No")

    flags: list[str] = []
    if shared_conflict:
        flags.append("Shared mobile – confirm owner with client")
    elif len(group_rows) > 1:
        merged_ids = "+".join(r["customer_id"] for r in group_rows)
        flags.append(f"Merged {merged_ids}")

    final_email = valid_emails[0] if valid_emails else ""
    final_dob = valid_dobs[0] if valid_dobs else ""
    if not final_email and not final_dob:
        flags.append("Incomplete profile (no email/DOB)")

    for r in group_rows:
        if r["city_flag"]:
            city_label = (
                "Outside store cities (website customer)"
                if r["city_flag"] == "outside store footprint"
                else r["city_flag"]
            )
            if city_label not in flags:
                flags.append(city_label)
        if r["dob_issue"] == "future date":
            year_match = re.search(r"(\d{4})", str(r.get("dob", "")))
            year_str = f" ({year_match.group(1)})" if year_match else ""
            dob_label = f"Future DOB{year_str} removed – ask client"
            if dob_label not in flags:
                flags.append(dob_label)
        elif r["dob_issue"] == "invalid date":
            if "Invalid DOB removed – ask client" not in flags:
                flags.append("Invalid DOB removed – ask client")

    profile = {
        "xeno_id": xeno_id,
        "source_customer_ids": source_ids,
        "name": display_name,
        "mobile": group_rows[0]["mobile_clean"],
        "email": final_email,
        "dob": final_dob,
        "city": cities,
        "sources": sources,
        "whatsapp_optin": whatsapp_optin,
        "flags": "; ".join(flags),
    }
    return profile, shared_conflict


def build_issues_log(
    raw_df: pd.DataFrame,
    processed_rows: list[dict[str, Any]],
    excluded_rows: list[dict[str, Any]],
    shared_groups: list[list[dict[str, Any]]],
    exact_merge_groups: list[list[dict[str, Any]]],
) -> pd.DataFrame:
    """Build the structured issues log with ownership ('Fix myself' vs 'Ask client')."""
    issues: list[dict[str, str]] = []

    def add_issue(
        issue: str, rows: str, fix_applied: str, owner: str, reason_for_owner: str
    ) -> None:
        issues.append(
            {
                "issue_id": f"I{len(issues) + 1:02d}",
                "issue": issue,
                "rows": rows,
                "fix_applied": fix_applied,
                "owner": owner,
                "reason_for_owner": reason_for_owner,
            }
        )

    test_ids = [r["customer_id"] for r in excluded_rows if r["exclusion_reason"] == "test record"]
    if test_ids:
        add_issue(
            "Internal test record in customer export",
            ", ".join(test_ids),
            "Excluded from clean dataset (A8)",
            "Fix myself",
            "Obvious QA/test markers (Test User, 9999999999, @kaapikart.in).",
        )

    bad_mobile_ids = [
        r["customer_id"] for r in excluded_rows if r["exclusion_reason"] != "test record"
    ]
    if bad_mobile_ids:
        add_issue(
            "Truncated / invalid mobile number",
            ", ".join(bad_mobile_ids),
            "Excluded from clean dataset (A1)",
            "Ask client",
            "Missing digits cannot be inferred from the data itself.",
        )

    reformatted_mobile_ids = [
        r["customer_id"]
        for r in processed_rows
        if r["mobile_clean"] and r["mobile"].strip() != r["mobile_clean"]
    ]
    if reformatted_mobile_ids:
        add_issue(
            "Non-standard mobile formatting (+91, spaces, leading 0/91)",
            ", ".join(reformatted_mobile_ids),
            "Normalised to 10-digit Indian mobile (A1)",
            "Fix myself",
            "Deterministic formatting cleanup.",
        )

    for grp in exact_merge_groups:
        ids = ", ".join(r["customer_id"] for r in grp)
        add_issue(
            "Duplicate customer across store and web",
            ids,
            "Merged into one profile; union of sources kept (A1, A3)",
            "Fix myself",
            "Same mobile, name, and email across channels.",
        )

    for grp in shared_groups:
        ids = ", ".join(r["customer_id"] for r in grp)
        add_issue(
            "Shared mobile across different customer names",
            ids,
            "Merged on mobile key; flagged 'Shared mobile – confirm owner with client'",
            "Ask client",
            "Identity conflict cannot be resolved from the data itself.",
        )

    bad_email_ids = [
        r["customer_id"] for r in processed_rows if r["email"].strip() and not r["email_clean"]
    ]
    if bad_email_ids:
        add_issue(
            "Malformed email address (missing TLD)",
            ", ".join(bad_email_ids),
            "Cleared invalid email; valid email kept on merge if present",
            "Fix myself",
            "Invalid email cleared; can't guess domain; valid email retained from merged record; capture correct email at next interaction.",
        )

    missing_contact_ids = [
        r["customer_id"]
        for r in processed_rows
        if not r["email"].strip() or not r["dob"].strip()
    ]
    if missing_contact_ids:
        add_issue(
            "Missing email and/or DOB",
            ", ".join(missing_contact_ids),
            "Kept record with blank email/DOB; no birthday bonus until DOB added (A7)",
            "Fix myself",
            "Client has no extra data either; keep customer (mobile valid) and capture email/DOB via store or WhatsApp later.",
        )

    bad_dob_ids = [
        f"{r['customer_id']} ({r['dob_issue']})"
        for r in processed_rows
        if r["dob_issue"] in ("invalid date", "future date")
    ]
    if bad_dob_ids:
        add_issue(
            "Invalid or future date of birth",
            ", ".join(bad_dob_ids),
            "Set DOB to blank; excluded from birthday bonus until corrected (A7)",
            "Ask client",
            "True birth date cannot be determined from an impossible/future date.",
        )

    non_ddmmyyyy_dob_ids = [
        r["customer_id"]
        for r in processed_rows
        if r["dob_clean"] and not re.fullmatch(r"\d{2}-\d{2}-\d{4}", r["dob"].strip())
    ]
    if non_ddmmyyyy_dob_ids:
        add_issue(
            "Mixed DOB date formats (DD-MM-YYYY, DD/MM/YYYY, YYYY-MM-DD)",
            f"{', '.join(non_ddmmyyyy_dob_ids)} (non DD-MM-YYYY); all DOBs normalised",
            "Normalised to ISO YYYY-MM-DD",
            "Fix myself",
            "Unambiguous date format standardisation.",
        )

    city_alias_ids = [
        r["customer_id"]
        for r in processed_rows
        if r["city"].strip() and r["city"].strip() != r["city_clean"]
    ]
    if city_alias_ids:
        add_issue(
            "Inconsistent city naming / casing",
            ", ".join(city_alias_ids),
            "Normalised via config/data_rules.yaml aliases",
            "Fix myself",
            "Deterministic spelling/casing standardisation.",
        )

    outside_city_ids = [
        f"{r['customer_id']} ({r['city_clean']})"
        for r in processed_rows
        if r["city_flag"] == "outside store footprint"
    ]
    if outside_city_ids:
        add_issue(
            "Customer city outside store footprint (Bangalore/Chennai)",
            ", ".join(outside_city_ids),
            "Kept record and flagged 'outside store footprint'",
            "Fix myself",
            "Valid website customer; kept and flagged so store-specific offers exclude them.",
        )

    # Dataset-level issue: no SMS opt-in / DND column
    if "sms_optin" not in raw_df.columns and "dnd" not in raw_df.columns:
        add_issue(
            "Missing SMS opt-in / DND consent column",
            "ALL",
            "Flagged at dataset level before SMS campaign launch",
            "Ask client",
            "Marketing consent / DND status cannot be inferred from POS/web data.",
        )

    return pd.DataFrame(issues)


def clean_customers(
    raw_csv: str | Path = "data/raw/customers.csv",
    rules_path: str | Path = "config/data_rules.yaml",
    output_dir: str | Path = "data/clean",
    today: date = DEFAULT_TODAY,
) -> dict[str, pd.DataFrame]:
    """Run the full Phase 2 cleaning pipeline and write clean CSV outputs."""
    rules = load_data_rules(rules_path)
    raw_df = pd.read_csv(raw_csv, dtype=str, keep_default_na=False, encoding="utf-8")

    excluded_rows: list[dict[str, Any]] = []
    processed_rows: list[dict[str, Any]] = []

    after_test_count = 0
    valid_mobile_count = 0

    for _, series in raw_df.iterrows():
        row = series.to_dict()
        if is_test_record(row, rules):
            row["exclusion_reason"] = "test record"
            excluded_rows.append(row)
            continue

        after_test_count += 1
        mobile_clean, mobile_reason = normalise_mobile(row.get("mobile", ""), rules)
        dob_clean, dob_issue = parse_dob(row.get("dob", ""), today=today)
        email_clean = validate_email(row.get("email", ""))
        city_clean, city_flag = normalise_city(row.get("city", ""), rules)

        enriched = {
            **row,
            "mobile_clean": mobile_clean,
            "mobile_reason": mobile_reason,
            "dob_clean": dob_clean,
            "dob_issue": dob_issue,
            "email_clean": email_clean,
            "city_clean": city_clean,
            "city_flag": city_flag,
        }
        processed_rows.append(enriched)

        if mobile_clean is None:
            row["exclusion_reason"] = mobile_reason or "invalid mobile"
            excluded_rows.append(row)
            continue

        valid_mobile_count += 1

    # Group valid-mobile rows by normalised mobile in order of first appearance (A1)
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in processed_rows:
        mobile = row["mobile_clean"]
        if mobile is None:
            continue
        grouped.setdefault(mobile, []).append(row)

    clean_profiles: list[dict[str, Any]] = []
    exact_merge_groups: list[list[dict[str, Any]]] = []
    shared_groups: list[list[dict[str, Any]]] = []

    for idx, (_mobile, grp) in enumerate(grouped.items(), start=1):
        xeno_id = f"KK-{idx:04d}"
        profile, is_shared = _merge_group(grp, xeno_id)
        clean_profiles.append(profile)
        if len(grp) > 1:
            if is_shared:
                shared_groups.append(grp)
            else:
                exact_merge_groups.append(grp)

    exact_merged_removed = sum(len(g) - 1 for g in exact_merge_groups)
    after_exact_merge_count = valid_mobile_count - exact_merged_removed

    clean_df = pd.DataFrame(clean_profiles)
    excluded_df = pd.DataFrame(excluded_rows)
    issues_df = build_issues_log(
        raw_df=raw_df,
        processed_rows=processed_rows,
        excluded_rows=excluded_rows,
        shared_groups=shared_groups,
        exact_merge_groups=exact_merge_groups,
    )
    waterfall_df = pd.DataFrame(
        [
            {"step": "Raw input", "rows_remaining": len(raw_df)},
            {"step": "Test record removed", "rows_remaining": after_test_count},
            {"step": "Invalid mobile removed", "rows_remaining": valid_mobile_count},
            {"step": "Exact duplicate mobile merged", "rows_remaining": after_exact_merge_count},
            {"step": "Shared mobile merged", "rows_remaining": len(clean_df)},
        ]
    )

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(out_path / "customers_clean.csv", index=False, encoding="utf-8")
    issues_df.to_csv(out_path / "issues_log.csv", index=False, encoding="utf-8")
    excluded_df.to_csv(out_path / "excluded.csv", index=False, encoding="utf-8")
    waterfall_df.to_csv(out_path / "count_waterfall.csv", index=False, encoding="utf-8")

    return {
        "customers_clean": clean_df,
        "issues_log": issues_df,
        "excluded": excluded_df,
        "count_waterfall": waterfall_df,
    }


if __name__ == "__main__":
    results = clean_customers()
    print("=== customers_clean.csv ===")
    print(results["customers_clean"].to_markdown(index=False, disable_numparse=True))
    print("\n=== issues_log.csv ===")
    print(results["issues_log"].to_markdown(index=False, disable_numparse=True))
    print("\n=== count_waterfall.csv ===")
    print(results["count_waterfall"].to_markdown(index=False, disable_numparse=True))
