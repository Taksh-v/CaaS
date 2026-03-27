# 🛡️ GRC Audit: KYC/AML Engine (v1)

## 🚦 Verdict: YELLOW (Mitigation Required)

## ⚖️ Compliance Checklist
- **[RBI] 5-Year Data Retention:** [PASS] - Blueprint mandates immutable storage.
- **[RBI] Risk Categorization (L/M/H):** [PASS] - Logic aligns with Master Directions.
- **[FIU-IND] CTR/STR Generation:** [PASS] - Support for official reporting formats.
- **[RBI] Immutable Audit Trail:** [PASS] - Record logging for risk decisions.

## 🛡️ Risk & Mitigation
- **Risk: Aadhaar/PAN Data Security.** Handling raw KYC documents is extremely high risk.
  - **Mitigation:** Only store masked or tokenized identifiers. Use `EncryptionService` (Step 3 legacy) for all stored IDs.
- **Risk: "Low Risk" Misclassification.** Automated scoring may misclassify high-risk individuals if parameters (like PEP status) are missing.
  - **Mitigation:** Implement a "Manual Override" flag for all risk scores, requiring a CCO (Chief Compliance Officer) sign-off for downgrades.
- **Risk: CTR Reporting Thresholds.** Transaction values might fluctuate.
  - **Mitigation:** Use a fixed trigger at ₹1,000,000 (10 Lakh) per RBI guidelines, but include a "cumulative monthly" check for structuring detection.

## 📋 Recommended Adjustments
1.  **Add a `ManualOverrideLog` table** to track why a score was changed by an officer.
2.  **Ensure `KYCProfile` stores PII in encrypted format** via the `EncryptionService`.
3.  **Implement a "Periodic Review" scheduler** to re-verify "High Risk" customers every 2 years.
