# 🛡️ GRC Audit: Digital Lending Engine (v1)

## 🚦 Verdict: YELLOW (Mitigation Required)

## ⚖️ Compliance Checklist
- **[RBI] KFS Generation:** [PASS] - JSON/PDF support for standard template.
- **[RBI] Cooling-off Enforcement:** [PASS] - Threshold logic defined.
- **[RBI] APR Calculation:** [PASS] - "All-in cost" requirement noted.
- **[RBI] Credit Limit Protection:** [PASS] - Consent-before-increase logic included.

## 🛡️ Risk & Mitigation
- **Risk: APR Miscalculation.** Small errors in APR formatting can lead to regulatory show-cause notices.
  - **Mitigation:** Implement a unit test suite with 50+ RBI-validated test cases (Principal, Interest, Processing Fee, GST).
- **Risk: Cooling-off Violation.** Manually closing a loan early without waiving the penalty.
  - **Mitigation:** The system should automatically calculate the "Penalty-Free Closure Date" and block the penalty flag in the accounting sub-system.
- **Risk: Recovery Agent Transparency.** Not disclosing the specific recovery agent on the KFS.
  - **Mitigation:** Mandatory field check in KFS generation — API returns 400 if `recovery_agent_id` is missing.

## 📋 Recommended Adjustments
1.  **Add a `DisbursementLog` table** to track exactly when money left the lender to the borrower (Start of cooling-off).
2.  **Ensure `KFS` PDF generation** is archived in encrypted S3 bucket (5-year retention).
3.  **Include a "Borrower Acknowledgement" timestamp** for every KFS before disbursement.
