# Task 1: 4-Week Go-Live Plan

## (a) Week-by-Week Execution Plan

| Week | Goals | Xeno Does | Kaapi Kart Does | Exit Check |
| --- | --- | --- | --- | --- |
| **W1: Kickoff & Access** | Align scope, metrics, & start long-lead approvals | Run kickoff with Neha & Suresh; audit full 40k customer export (same checks as Task 2); initiate Meta WhatsApp & DLT setup | Share 40k export, POS vendor contact, Shopify admin/API access; sign off loyalty rules; start Meta & DLT verification immediately | Data audit report shared; Meta/DLT applications submitted |
| **W2: Build** | Unify data, integrate channels, & configure rules | Clean, dedupe, and load customers; integrate 12-store POS & Shopify; configure loyalty rules & opening balances; submit templates | Answer Task 2 data questions; confirm opening points policy; provide brand assets & approved offer details; Neha approves WhatsApp/SMS template copy before submission | Clean DB loaded; POS + Shopify test sync live; Neha approves copy & templates submitted |
| **W3: Test (UAT)** | Validate end-to-end flows & train store teams | Execute UAT bills (normal, Gold crossover, birthday, return, web); verify bill -> points -> SMS in 1 pilot store/city; deliver staff FAQ ("why zero points?") | Suresh & store managers complete training; Neha signs off UAT results and the launch campaign | Pilot stores pass E2E test; Neha signs off UAT & launch campaign; staff trained |
| **W4: Go-Live** | Launch across 12 stores + web with hypercare | Run final delta load; enable loyalty across 12 stores + Shopify; launch welcome/points campaign; run 2-week daily hypercare & shared tracker | Give Day 24 go/no-go sign-off; monitor store staff adoption & escalate edge cases on shared tracker | All 12 stores + web live; first campaign sent; hypercare active |

## (b) Inputs Needed from Kaapi Kart

| Item | Owner | Needed By |
| --- | --- | --- |
| Meta Business Manager access & WhatsApp number | Neha | Day 2 |
| DLT registration, PE-ID, & SMS headers | Neha | Day 2 |
| Full customer + 12-month transaction export (~40k) | Neha / IT | Day 3 |
| POS vendor contact + API / integration access (12 stores) | Suresh | Day 3 |
| Shopify admin / API access | Neha / Tech | Day 3 |
| Answers to Task 2 data questions (shared mobiles, etc.) | Neha | Day 5 |
| Signed-off loyalty rules + opening balance policy | Neha | Day 5 |
| SMS opt-in & DND consent data | Neha | Day 5 |
| Brand assets + launch offer details | Neha | Day 7 |
| Store staff list for training (12 stores) | Suresh | Day 12 |
| Go / No-Go sign-off | Neha & Suresh | Day 24 |

## (c) Top 3 Go-Live Risks & Mitigations

| Risk | Early Signal | Mitigation | Owner |
| --- | --- | --- | --- |
| **1. POS integration slips** (12 stores, 3rd-party vendor) | Vendor unresponsive or API credentials delayed past Day 5 | Loop in vendor in W1; prepare fallback daily SFTP/CSV bill upload so go-live is not blocked | Xeno + Suresh |
| **2. WhatsApp / DLT template approval delays** | Meta verification or DLT header pending past W2 | Submit in W1–W2; keep pre-approved generic backup templates; launch loyalty first if campaigns lag | Neha + Xeno |
| **3. Data quality / wrong points at launch** (duplicates, missing numbers, opening balances) | High duplicate/invalid rate in W1 audit or late rule sign-off | Audit full 40k file in W1; lock client answers by Day 5; run UAT on real bills; equip staff with FAQ script | Xeno + Neha |
