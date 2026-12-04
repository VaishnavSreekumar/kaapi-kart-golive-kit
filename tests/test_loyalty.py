"""Ground-truth unit tests for Phase 3 loyalty points and Gold tier ledger."""

from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from kaapi.loyalty import compute_ledger, load_loyalty_rules, run_loyalty


@pytest.fixture(scope="module")
def rules() -> dict:
    return load_loyalty_rules("config/loyalty_rules.yaml")


@pytest.fixture(scope="module")
def ananya_bills() -> pd.DataFrame:
    return pd.read_csv("data/raw/ananya_bills.csv", dtype=str, keep_default_na=False, encoding="utf-8")


@pytest.fixture(scope="module")
def ananya_ledger(ananya_bills: pd.DataFrame, rules: dict) -> pd.DataFrame:
    return compute_ledger(ananya_bills, rules, dob=date(1998, 3, 14))


def test_ananya_points_change_sequence(ananya_ledger: pd.DataFrame):
    assert ananya_ledger["points_change"].tolist() == [120, 245, 280, 144, 109, -144]


def test_ananya_running_balance_sequence(ananya_ledger: pd.DataFrame):
    assert ananya_ledger["running_balance"].tolist() == [120, 365, 645, 789, 898, 754]


def test_ananya_tier_progression_and_final_balance(ananya_ledger: pd.DataFrame):
    b3_row = ananya_ledger[ananya_ledger["bill_id"] == "B3"].iloc[0]
    b4_row = ananya_ledger[ananya_ledger["bill_id"] == "B4"].iloc[0]
    b6_row = ananya_ledger[ananya_ledger["bill_id"] == "B6"].iloc[0]
    final_row = ananya_ledger.iloc[-1]
    assert b3_row["tier_after"] == "Gold"
    assert b4_row["explanation"] == "Rs 960 -> 96 base x 1.5 (Gold) = 144"
    assert b6_row["amount"] == -960
    assert final_row["tier_after"] == "Gold"
    assert final_row["running_balance"] == 754


def test_birthday_bonus_only_once_in_march(ananya_ledger: pd.DataFrame):
    b3_row = ananya_ledger[ananya_ledger["bill_id"] == "B3"].iloc[0]
    b4_row = ananya_ledger[ananya_ledger["bill_id"] == "B4"].iloc[0]
    assert b3_row["birthday_bonus"] == 100
    assert b4_row["birthday_bonus"] == 0


@pytest.mark.parametrize(
    ("amount", "expected_base"),
    [
        ("735", 73),
        ("1200", 120),
        ("99", 9),
    ],
)
def test_base_points_floor(amount: str, expected_base: int, rules: dict):
    bills = pd.DataFrame(
        [{"bill_id": "T1", "date": "2026-01-10", "store": "Website", "amount": amount, "type": "purchase", "returns_bill": ""}]
    )
    ledger = compute_ledger(bills, rules, dob=date(1998, 3, 14))
    assert ledger.iloc[0]["base_points"] == expected_base


def test_bill_landing_exactly_on_5000_earns_normal_points(rules: dict):
    bills = pd.DataFrame(
        [
            {"bill_id": "T1", "date": "2026-01-10", "store": "Indiranagar", "amount": "5000", "type": "purchase", "returns_bill": ""},
            {"bill_id": "T2", "date": "2026-02-10", "store": "Indiranagar", "amount": "100", "type": "purchase", "returns_bill": ""},
        ]
    )
    ledger = compute_ledger(bills, rules, dob=date(1998, 6, 1))
    assert ledger.iloc[0]["multiplier_applied"] == False
    assert ledger.iloc[0]["points_change"] == 500
    assert ledger.iloc[0]["tier_after"] == "Gold"
    assert ledger.iloc[1]["multiplier_applied"] == True
    assert ledger.iloc[1]["points_change"] == 15


def test_multiplier_applies_to_amount_proves_a2(ananya_bills: pd.DataFrame, rules: dict):
    alt_rules = {**rules, "multiplier_applies_to": "amount"}
    ledger = compute_ledger(ananya_bills, alt_rules, dob=date(1998, 3, 14))
    b5_row = ledger[ledger["bill_id"] == "B5"].iloc[0]
    assert b5_row["points_change"] == 110
    assert ledger.iloc[-1]["running_balance"] == 755


def test_run_loyalty_writes_csv(tmp_path: Path):
    out_csv = tmp_path / "ananya_ledger.csv"
    df = run_loyalty(output_csv=out_csv)
    assert out_csv.exists()
    assert df.iloc[-1]["running_balance"] == 754
