# 🏗️ Blueprint: DPDP Consent Management Module (Tier 3)

## 1. Architecture Overview
- **Backend:** FastAPI (Python 3.12+) for high-performance, asynchronous regulatory processing.
- **Frontend:** Next.js 14+ with Tailwind CSS (Modular Dashboard).
- **Database:** PostgreSQL (with `pgcrypto` for encrypted PII fields).
- **Security:** AES-256 for data at rest; TLS 1.3 enforced.

## 2. GRC & Legal Requirements (DPDP Act 2023)
- **Consent Capture:** Verifiable record of "opt-in" with timestamp and purpose.
- **Data Minimization:** Only store PII required for compliance.
- **Right to be Forgotten:** Automated trigger for data erasure across primary DB and logs.
- **Audit Log:** Immutable, append-only table for every consent change.

## 3. Implementation Steps (with DOD)

### Step 1: Backend Infrastructure & Auth (SOC-2 Ready)
- **Task:** Set up FastAPI with RBAC (Role-Based Access Control) and PostgreSQL integration.
- **DOD:** Server starts; `/health` returns 200; JWT auth with MFA-ready structure implemented.

### Step 2: Consent Management API
- **Task:** Create endpoints for `POST /consent` (Capture), `GET /consent/{uid}` (Verify), and `DELETE /consent/{uid}` (Withdraw).
- **DOD:** Every consent change creates an immutable entry in the `consent_audit_logs` table.

### Step 3: PII Encryption Service
- **Task:** Implement a middleware/service to encrypt sensitive fields (Aadhaar, Email) before saving to DB.
- **DOD:** Database records show ciphertext for PII; keys managed via environment variables (Vault-ready).

### Step 4: Compliance Dashboard (MVP)
- **Task:** Build a Next.js view showing "Consent Health Score" and active/withdrawn consent counts.
- **DOD:** Dashboard reflects real-time DB stats; 100% accessible via WCAG 2.1 standards.

## 4. Verification Strategy
- **Unit Tests:** Pytest for encryption and consent logic.
- **Compliance Audit:** Auditor to verify 72-hour notification workflow logic.
- **Hardening:** Hardener to verify no PII is leaked in application logs.
