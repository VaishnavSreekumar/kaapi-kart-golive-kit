# Kaapi Kart — Xeno Implementation Go-Live Kit

![CI](https://github.com/VaishnavSreekumar/kaapi-kart-golive-kit/actions/workflows/ci.yml/badge.svg)

Reproducible analytics, data-cleaning, loyalty-ledger, and PDF reporting kit for Kaapi Kart's 4-week Xeno implementation — [Final Submission PDF](output/Vaishnav_Sreekumar_VIT_Bhopal.pdf).

## Answers at a Glance

| Area | Verified Result |
| --- | --- |
| **Go-Live Plan (Task 1)** | 4-week rollout across 12 stores (8 Bangalore, 4 Chennai) + Shopify, 3 key risks |
| **Data Audit (Task 2)** | 12 issues logged (8 Fix myself, 4 Ask client); 10 raw → 6 usable unique customers (5 WhatsApp opted-in) |
| **Loyalty Ledger (Task 3a)** | Ananya Rao (`KK-0001`): **754 points · Gold** (A2 alternative reading = 755 points) |
| **Win-Back & Comms (Tasks 3b & 4)** | WhatsApp primary (198 chars) + 10% hold-out control; Suresh escalation reply (< 200 words) |

## Quickstart

```bash
pip install -r requirements.txt && pip install -e .
python -m playwright install chromium   # only needed for the PDF step
python -m kaapi all                     # or `make all` on Mac/Linux
```

## Task Mapping

| Task | Content / Config | Module | Tests |
| --- | --- | --- | --- |
| **Task 1: Go-Live Plan** | [task1_golive_plan.md](content/task1_golive_plan.md) | — | — |
| **Task 2: Data Audit & Dedupe** | [data_rules.yaml](config/data_rules.yaml), [task2_questions.md](content/task2_questions.md) | [clean.py](src/kaapi/clean.py) | [test_clean.py](tests/test_clean.py) |
| **Task 3a: Loyalty Ledger** | [loyalty_rules.yaml](config/loyalty_rules.yaml) | [loyalty.py](src/kaapi/loyalty.py) | [test_loyalty.py](tests/test_loyalty.py) |
| **Task 3b & 4: Win-Back & Email** | [task3b_winback.md](content/task3b_winback.md), [task4_email.md](content/task4_email.md) | [campaign.py](src/kaapi/campaign.py) | [test_campaign.py](tests/test_campaign.py) |
| **PDF Deliverable** | [report.yaml](config/report.yaml), [report.html.j2](templates/report.html.j2) | [report.py](src/kaapi/report.py) | — |

## Design Decisions

1. **Config over code:** Loyalty thresholds, multipliers, city aliases, and test markers live in `config/*.yaml`.
2. **Assumptions ledger:** Every ambiguity (`A1`–`A8`) is logged in [ASSUMPTIONS.md](ASSUMPTIONS.md) and referenced in code comments.
3. **Pure functions:** Small, testable Python functions over classes so every rule can be explained line by line.
4. **String-safe CSV I/O:** Every `read_csv` uses `dtype=str`, `keep_default_na=False`, and `encoding="utf-8"` to preserve leading zeros and en-dashes.
5. **Single source of truth:** All numbers in the PDF are computed dynamically from the generated CSVs and `pytest` collection.

## What I'd Do at Real Scale (40k Customers)

- Stream/chunk POS and Shopify exports in batches (or DuckDB/Polars) rather than loading everything in memory.
- Persist an audit table of merge decisions (`source_customer_id -> xeno_id`) so client-resolved shared mobiles can be unmerged cleanly.
- Move DLT/Meta template status checks and POS sync health alerts into automated daily pre-launch monitors.

## Repository Structure

```text
kaapi-kart-golive-kit/
├── ASSUMPTIONS.md
├── Makefile
├── pyproject.toml
├── requirements.txt
├── config/          # YAML business rules & report metadata
├── content/         # Markdown deliverables (Tasks 1, 2 questions, 3b, 4)
├── data/
│   ├── raw/         # Original sample customers & Ananya bills
│   └── clean/       # Generated clean profiles, issues log, excluded, waterfall
├── output/          # Ananya ledger CSV & final submission PDF
├── src/kaapi/       # clean, loyalty, campaign, report modules & CLI
├── templates/       # Jinja2 HTML/CSS template for Playwright PDF
└── tests/           # Ground-truth pytest suite (36 tests)
```
