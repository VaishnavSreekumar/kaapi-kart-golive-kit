"""Loyalty points and Gold tier calculation (Phase 3).

Computes a chronological points ledger from bill records and YAML loyalty rules,
supporting base points, Gold tier threshold & multiplier, birthday bonus, and returns.
"""

from __future__ import annotations

from datetime import date, datetime
import math
from pathlib import Path
from typing import Any

import pandas as pd
import yaml


def load_loyalty_rules(config_path: str | Path = "config/loyalty_rules.yaml") -> dict[str, Any]:
    """Load loyalty program rules from YAML configuration."""
    with open(config_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def _apply_gold_multiplier(amount: float, base_points: int, rules: dict[str, Any]) -> int:
    """Apply Gold multiplier according to multiplier_applies_to setting (A2)."""
    multiplier = float(rules["gold_multiplier"])
    mode = rules.get("multiplier_applies_to", "base_points")
    if mode == "amount":
        raw_points = (amount / float(rules["points_per_rupees"])) * multiplier
    else:
        raw_points = base_points * multiplier
    return math.floor(raw_points)


def compute_ledger(
    bills_df: pd.DataFrame, rules: dict[str, Any], dob: date | None
) -> pd.DataFrame:
    """Compute the chronological loyalty points ledger for one customer.

    Args:
        bills_df: Raw bills DataFrame with bill_id, date, store, amount, type, returns_bill.
        rules: Dictionary loaded from config/loyalty_rules.yaml.
        dob: Customer date of birth (or None if invalid/missing per A7).

    Returns:
        DataFrame with bill_id, date, amount, type, base_points, multiplier_applied,
        birthday_bonus, points_change, running_balance, ytd_spend, tier_after, explanation.
    """
    points_per_rupees = float(rules["points_per_rupees"])
    gold_threshold = float(rules["gold_threshold_spend"])
    gold_multiplier = float(rules["gold_multiplier"])
    birthday_bonus_amt = int(rules["birthday_bonus"])
    returns_reduce_spend = bool(rules.get("returns_reduce_spend", True))

    sorted_bills = bills_df.copy()
    sorted_bills["_parsed_date"] = pd.to_datetime(sorted_bills["date"])
    sorted_bills = sorted_bills.sort_values(["_parsed_date", "bill_id"]).reset_index(drop=True)

    running_balance = 0
    ytd_spend = 0.0
    is_gold = False
    birthday_bonus_years: set[int] = set()
    purchase_points_by_bill: dict[str, int] = {}
    ledger_rows: list[dict[str, Any]] = []

    for _, row in sorted_bills.iterrows():
        bill_id = str(row["bill_id"]).strip()
        bill_date_str = str(row["date"]).strip()
        bill_date = datetime.strptime(bill_date_str, "%Y-%m-%d").date()
        amount = float(row["amount"])
        bill_type = str(row["type"]).strip().lower()
        returns_bill = str(row.get("returns_bill", "")).strip()

        if bill_type == "purchase":
            # A3: both store and website purchases earn points and count toward Gold
            base_points = math.floor(amount / points_per_rupees)
            multiplier_applied = is_gold

            if is_gold:
                earned_points = _apply_gold_multiplier(amount, base_points, rules)
            else:
                earned_points = base_points

            purchase_points_by_bill[bill_id] = earned_points

            # A4 & A7: birthday bonus on first bill in birthday month, once per year, not multiplied
            bday_bonus = 0
            if dob is not None and bill_date.month == dob.month and bill_date.year not in birthday_bonus_years:
                bday_bonus = birthday_bonus_amt
                birthday_bonus_years.add(bill_date.year)

            ytd_spend += amount
            crossed_to_gold = False
            if ytd_spend >= gold_threshold and not is_gold:
                is_gold = True
                crossed_to_gold = True

            points_change = earned_points + bday_bonus
            running_balance += points_change
            tier_after = "Gold" if is_gold else "Standard"

            if multiplier_applied:
                raw_mult = (
                    (amount / points_per_rupees) * gold_multiplier
                    if rules.get("multiplier_applies_to", "base_points") == "amount"
                    else base_points * gold_multiplier
                )
                if raw_mult == earned_points:
                    explanation = f"Rs {int(amount)} -> {base_points} base x {gold_multiplier} (Gold) = {earned_points}"
                else:
                    explanation = (
                        f"Rs {int(amount)} -> {base_points} base x {gold_multiplier} (Gold) "
                        f"= {raw_mult:g} -> {earned_points}"
                    )
            else:
                explanation = f"Rs {int(amount)} -> {base_points} base"
            if bday_bonus:
                explanation += f" + {bday_bonus} birthday bonus"
            if crossed_to_gold:
                explanation += f" (YTD Rs {int(ytd_spend)} >= {int(gold_threshold)} -> Gold from next bill)"

        elif bill_type == "return":
            # A5: return removes exact points earned by referenced bill (excluding birthday bonus); Gold kept
            if returns_bill not in purchase_points_by_bill:
                raise ValueError(f"Return bill {bill_id} references unknown bill {returns_bill!r}")
            reversed_points = purchase_points_by_bill[returns_bill]
            base_points = 0
            multiplier_applied = False
            bday_bonus = 0
            points_change = -reversed_points
            running_balance += points_change

            # A6: return reduces YTD spend; Gold is never removed before 31 Dec
            if returns_reduce_spend:
                ytd_spend -= amount
            tier_after = "Gold" if is_gold else "Standard"
            explanation = f"Return of {returns_bill} (Rs {int(amount)}) -> -{reversed_points} pts (Gold retained)"
            display_amount = -amount
        else:
            raise ValueError(f"Unsupported bill type: {bill_type!r}")

        if bill_type == "purchase":
            display_amount = amount

        ledger_rows.append(
            {
                "bill_id": bill_id,
                "date": bill_date_str,
                "amount": int(display_amount) if display_amount.is_integer() else display_amount,
                "type": bill_type,
                "base_points": base_points,
                "multiplier_applied": multiplier_applied,
                "birthday_bonus": bday_bonus,
                "points_change": points_change,
                "running_balance": running_balance,
                "ytd_spend": int(ytd_spend) if ytd_spend.is_integer() else ytd_spend,
                "tier_after": tier_after,
                "explanation": explanation,
            }
        )

    return pd.DataFrame(ledger_rows)


def run_loyalty(
    bills_csv: str | Path = "data/raw/ananya_bills.csv",
    customers_clean_csv: str | Path = "data/clean/customers_clean.csv",
    rules_path: str | Path = "config/loyalty_rules.yaml",
    output_csv: str | Path = "output/ananya_ledger.csv",
    xeno_id: str = "KK-0001",
) -> pd.DataFrame:
    """Load Ananya's bills, rules, and DOB, compute ledger, and write output CSV."""
    rules = load_loyalty_rules(rules_path)
    bills_df = pd.read_csv(bills_csv, dtype=str, keep_default_na=False, encoding="utf-8")

    customers_df = pd.read_csv(
        customers_clean_csv, dtype=str, keep_default_na=False, encoding="utf-8"
    )
    match = customers_df[customers_df["xeno_id"] == xeno_id]
    dob_str = match.iloc[0]["dob"].strip() if not match.empty else ""
    dob = date.fromisoformat(dob_str) if dob_str else None

    ledger_df = compute_ledger(bills_df, rules, dob=dob)
    out_path = Path(output_csv)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_df.to_csv(out_path, index=False, encoding="utf-8")
    return ledger_df


if __name__ == "__main__":
    df = run_loyalty()
    print("=== output/ananya_ledger.csv ===")
    print(df.to_markdown(index=False, disable_numparse=True))
