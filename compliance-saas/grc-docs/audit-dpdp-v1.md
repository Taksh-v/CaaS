# 🛡️ GRC Audit: DPDP Consent Management (v1)

## 🚦 Verdict: YELLOW (Mitigation Required)

## ⚖️ Compliance Checklist
- **[GDPR/DPDP] Data Localization:** [PASS] - AWS Mumbai (ap-south-1) requirement noted.
- **[GDPR/DPDP] Right to be Forgotten:** [PASS] - `DELETE /consent` logic includes erasure.
- **[SOC2] Audit Logs:** [PASS] - Immutable `consent_audit_logs` table.
- **[DPDP] Consent Withdrawal:** [PASS] - Explicit endpoint for withdrawal.

## 🛡️ Risk & Mitigation
- **Risk: Key Management for PII Encryption.** Storing AES keys in environment variables is insufficient for production.
  - **Mitigation:** Use a dedicated KMS (Key Management Service) or Vault. Plan should include `boto3` integration for AWS KMS.
- **Risk: PII in Logs.** Standard FastAPI logging might output sensitive request bodies.
  - **Mitigation:** Implement a custom logging filter to mask PII (email, Aadhaar) before it hits the disk.
- **Risk: Data Sovereignty.** Cross-border data transfer must be blocked by default.
  - **Mitigation:** Architect the DB connection to enforce region-locking at the VPC level (Infra task).

## 📋 Recommended Adjustments
1.  **Add AWS KMS integration** to the PII Encryption Service in Step 3.
2.  **Define a standard PII masking middleware** for all backend logs.
3.  **Ensure audit logs are "Append-Only"** at the DB level (trigger or permissions).
