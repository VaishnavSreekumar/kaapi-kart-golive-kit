"""Ground-truth unit tests for Phase 2 customer data cleaning."""

from pathlib import Path

import pandas as pd
import pytest

from kaapi.clean import (
    clean_customers,
    load_data_rules,
    normalise_city,
    normalise_mobile,
    parse_dob,
    validate_email,
)


@pytest.fixture(scope="module")
def pipeline_results(tmp_path_factory: pytest.TempPathFactory) -> tuple[dict[str, pd.DataFrame], Path]:
    out_dir = tmp_path_factory.mktemp("clean_out")
    return clean_customers(output_dir=out_dir), out_dir


@pytest.mark.parametrize(
    ("raw_mobile", "expected_mobile"),
    [
        ("+91 98450 11223", "9845011223"),
        ("09845011223", "9845011223"),
        ("919876543210", "9876543210"),
        ("98765", None),
    ],
)
def test_normalise_mobile(raw_mobile: str, expected_mobile: str | None):
    mobile, _reason = normalise_mobile(raw_mobile)
    assert mobile == expected_mobile


@pytest.mark.parametrize(
    ("raw_dob", "expected_dob", "expected_issue"),
    [
        ("31-02-1999", None, "invalid date"),
        ("05-11-2027", None, "future date"),
        ("14/03/1998", "1998-03-14", None),
        ("1995-07-22", "1995-07-22", None),
    ],
)
def test_parse_dob(raw_dob: str, expected_dob: str | None, expected_issue: str | None):
    dob, issue = parse_dob(raw_dob)
    assert dob == expected_dob
    assert issue == expected_issue


@pytest.mark.parametrize(
    ("raw_email", "expected_email"),
    [
        ("rahul.m@yahoo", None),
        ("ananya.rao@gmail.com", "ananya.rao@gmail.com"),
        ("", None),
    ],
)
def test_validate_email(raw_email: str, expected_email: str | None):
    assert validate_email(raw_email) == expected_email


@pytest.mark.parametrize(
    ("raw_city", "expected_city", "expected_flag"),
    [
        ("Bengaluru", "Bangalore", None),
        ("chennai", "Chennai", None),
        ("Hyderabad", "Hyderabad", "outside store footprint"),
    ],
)
def test_normalise_city(raw_city: str, expected_city: str, expected_flag: str | None):
    rules = load_data_rules("config/data_rules.yaml")
    assert normalise_city(raw_city, rules) == (expected_city, expected_flag)


def test_exclusions_c008_test_and_c004_invalid_mobile(pipeline_results):
    results, _ = pipeline_results
    excluded_df = results["excluded"]
    excluded_by_id = dict(zip(excluded_df["customer_id"], excluded_df["exclusion_reason"]))
    assert excluded_by_id["C008"] == "test record"
    assert excluded_by_id["C004"] == "Only 5 digits, not a valid mobile"


def test_c001_c003_merged_profile(pipeline_results):
    results, _ = pipeline_results
    clean_df = results["customers_clean"]
    ananya = clean_df[clean_df["mobile"] == "9876543210"].iloc[0]
    assert ananya["xeno_id"] == "KK-0001"
    assert ananya["sources"] == "Store – Indiranagar; Website"
    assert "Merged C001+C003" in ananya["flags"]


def test_c002_c007_shared_mobile_merge(pipeline_results):
    results, _ = pipeline_results
    clean_df = results["customers_clean"]
    shared = clean_df[clean_df["mobile"] == "9845011223"].iloc[0]
    assert shared["xeno_id"] == "KK-0002"
    assert "Shared mobile – confirm owner with client" in shared["flags"]
    assert shared["name"] == "To confirm: Rahul Menon / Arjun Nair"
    assert shared["email"] == "arjun.nair@gmail.com"
    assert shared["dob"] == "1995-07-22"


def test_kk0003_incomplete_profile_flag(pipeline_results):
    results, _ = pipeline_results
    clean_df = results["customers_clean"]
    karthik = clean_df[clean_df["xeno_id"] == "KK-0003"].iloc[0]
    assert "Incomplete profile (no email/DOB)" in karthik["flags"]
    meera = clean_df[clean_df["xeno_id"] == "KK-0004"].iloc[0]
    assert "Future DOB (2027) removed – ask client" in meera["flags"]
    sneha = clean_df[clean_df["xeno_id"] == "KK-0005"].iloc[0]
    assert "Outside store cities (website customer)" in sneha["flags"]


def test_final_unique_and_whatsapp_counts(pipeline_results):
    results, _ = pipeline_results
    clean_df = results["customers_clean"]
    assert len(clean_df) == 6
    assert (clean_df["whatsapp_optin"] == "Yes").sum() == 5


def test_count_waterfall(pipeline_results):
    results, _ = pipeline_results
    waterfall_df = results["count_waterfall"]
    assert waterfall_df["rows_remaining"].tolist() == [10, 9, 8, 7, 6]


def test_issues_log_owner_split_and_i09_rows(pipeline_results):
    results, _ = pipeline_results
    issues_df = results["issues_log"]
    ask_client_ids = set(issues_df[issues_df["owner"] == "Ask client"]["issue_id"])
    fix_myself_ids = set(issues_df[issues_df["owner"] == "Fix myself"]["issue_id"])
    assert ask_client_ids == {"I02", "I05", "I08", "I12"}
    assert len(fix_myself_ids) == 8

    i09 = issues_df[issues_df["issue_id"] == "I09"].iloc[0]
    assert i09["rows"] == "C002, C003, C009 (non DD-MM-YYYY); all DOBs normalised"


def test_customers_clean_csv_mobile_dtype_and_length(pipeline_results):
    _, out_dir = pipeline_results
    reloaded = pd.read_csv(
        out_dir / "customers_clean.csv",
        dtype=str,
        keep_default_na=False,
        encoding="utf-8",
    )
    assert reloaded["mobile"].dtype == object
    assert reloaded["mobile"].apply(lambda val: isinstance(val, str) and len(val) == 10).all()
