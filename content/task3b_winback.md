# Task 3b: Win-Back Campaign Plan

## Audience & Exclusions
- **Target Audience:** Customers whose last purchase (store or Shopify web) was **> 60 days ago** AND who bought **at least once in the last 12 months**.
- **Value Sub-Segments:** Split into **Gold / Repeat** vs **One-Time** buyers so offer generosity can be tailored.
- **Exclusions:**
  - No valid 10-digit mobile or internal test records.
  - No WhatsApp opt-in (route to SMS *only* if SMS consent exists and number is not on DND).
  - Unsubscribed / opted-out customers.
  - Purchased in the last 60 days, or contacted by another campaign in the last 7 days.
  - Open support complaint, or last transaction was a full return.

## Channel, Timing & Cadence
- **Primary Channel:** WhatsApp (rich formatting, higher read rates, opted-in base).
- **Fallback Channel:** SMS using a DLT-approved template (only for non-DND, SMS-consented customers).
- **Send Window:** **Thursday or Friday, 4:00–5:00 PM** (ahead of the evening coffee/snack rush), store-city aware (Bangalore / Chennai). SMS promotional sends strictly **9:00 AM–9:00 PM**.
- **Follow-Up:** One reminder after **7 days** to non-converters only.

## WhatsApp Message Template
> Hi {first_name}, we miss you at Kaapi Kart! ☕ Your {points} points are waiting. Visit any store or kaapikart.in by {expiry_date} and get 50 bonus points on a bill above ₹300. See you soon! Reply STOP to opt out.

*(Note: The bonus offer amount and expiry date are placeholders; confirm final values with Neha before launch.)*

## Measurement & Hold-Out Design
- **Control Group:** **10% random hold-out** (no message sent).
- **Primary Metric:** Reactivation rate within **14 / 30 days** (treated vs control).
- **Incremental Revenue:** (Treated rate − Control rate) × Audience size × Average bill value.
- **Secondary Metrics:** Delivery & read rates, opt-out rate, cost per reactivated customer, and bonus redemption count.

## 2 Questions for Neha Before Loyalty Setup
1. On the **Gold 1.5x multiplier**, should we apply it to rounded-down base points (109 points on ₹735) or to the bill amount (110 points)—and do returns reduce year-to-date spend toward Gold?
2. Do **Shopify orders** earn points and count toward Gold, and what **opening points balance** should existing customers start with at go-live?
