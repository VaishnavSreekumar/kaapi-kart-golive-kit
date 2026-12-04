# Assumptions Register

| ID | Assumption | Why | Confirm with |
| --- | --- | --- | --- |
| A1 | Mobile is the unique customer key; Indian numbers normalised to 10 digits starting 6-9. | Store POS and Shopify web orders both capture mobile; normalising formats (+91, 91, 0, spaces) lets us deduplicate across channels. | Neha |
| A2 | Gold multiplier is applied to rounded-down base points (73 x 1.5 = 109.5 -> 109). Alternative reading gives 110 -> final 755. | Need an unambiguous rounding order for floor(floor(amount/10) * 1.5) vs floor((amount/10) * 1.5). | Neha |
| A3 | Website (Shopify) bills earn points and count toward Gold, because Xeno is one database across store and web. | Kaapi Kart bought a unified customer database across 12 stores and Shopify. | Neha |
| A4 | Birthday bonus is added on top of the bill's points and is not multiplied. | Prevents tier multipliers from inflating fixed flat-point promotional bonuses. | Neha |
| A5 | A return removes exactly the points that bill earned (including any multiplier); it does not remove Gold. | Standard loyalty return handling avoids unexpected tier churn on single returns. | Neha / Suresh |
| A6 | A return also reduces year-to-date spend (does not matter here: spend stays above Rs 5,000). | Keeps net calendar-year spend accurate while preserving earned Gold status per A5. | Neha |
| A7 | Customers with an invalid DOB get no birthday bonus until the DOB is corrected. | Invalid dates (e.g. 31-02-1999 or future dates) cannot trigger a valid birthday month. | Neha |
| A8 | Records with test markers (name 'Test', 9999999999, @kaapikart.in) are internal test data. | Internal QA/POS test records should be excluded from production customer counts and campaigns. | Suresh |
