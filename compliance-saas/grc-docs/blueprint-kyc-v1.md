# 🏗️ Blueprint: KYC/AML Workflow Engine (Module 1)

## 1. Architecture Overview
- **Engine:** Rule-based Risk Categorization (Low, Medium, High).
- **Monitoring:** Periodic transaction analysis for suspicious patterns.
- **Reporting:** Automated STR (Suspicious Transaction Report) and CTR (Cash Transaction Report) generation in FIU-IND compatible formats.
- **Retention:** 5-year immutable record store for all KYC decisions.

## 2. GRC & Legal Requirements (RBI Master Directions 2016)
- **Customer Due Diligence (CDD):** Verification of Identity and Address.
- **Risk Categorization:** Based on parameters like location, nature of business, and social/financial status.
- **Transaction Monitoring:** Mandatory reporting of cash transactions > ₹10 Lakh and suspicious transactions.
- **Audit Trail:** Every risk score update must be logged with a reason and the officer's ID.

## 3. Implementation Steps (with DOD)

### Step 1: KYC Record & Risk Schema
- **Task:** Define SQLAlchemy models for `KYCProfile` and `RiskHistory`.
- **DOD:** Profiles support PII (Aadhaar/PAN) and dynamic risk scores.

### Step 2: Risk Scoring Engine
- **Task:** Implement logic to calculate risk based on RBI parameters.
- **DOD:** Endpoint `POST /api/v1/kyc/score` returns a verifiable risk category (Low/Medium/High).

### Step 3: Transaction Monitoring & Flagging
- **Task:** Create a background worker (or endpoint) to flag transactions > ₹10 Lakh for CTR reporting.
- **DOD:** CTR flags appear in the dashboard; STR triggers for suspicious patterns.

### Step 4: FIU-IND Report Generator
- **Task:** Implement STR/CTR report generation in JSON/XML (FIU-IND ready).
- **DOD:** One-click "Generate Report" returns a validated file for filing.

## 4. Verification Strategy
- **Scenario Testing:** Verify that a PEP (Politically Exposed Person) is automatically flagged as "High Risk".
- **Regulatory Audit:** Auditor to verify 5-year retention logic and data localization.
