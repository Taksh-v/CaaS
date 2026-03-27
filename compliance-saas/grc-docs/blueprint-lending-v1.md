# 🏗️ Blueprint: RBI Digital Lending Module (Module 3)

## 1. Architecture Overview
- **KFS Engine:** Auto-generator for Key Fact Statements (PDF/JSON) per RBI May 2025 templates.
- **Cooling-off Logic:** State machine to enforce mandatory cooling-off periods (no penalty if loan closed within 3 days).
- **Communication Audit:** Logging of all borrower disclosures (SMS, Email, In-app).
- **Credit Limit Monitor:** Logic to block automated credit limit increases without explicit consent.

## 2. GRC & Legal Requirements (RBI Digital Lending Directions 2025)
- **KFS (Key Fact Statement):** Must include APR (Annual Percentage Rate), all-in cost, and recovery agent details.
- **Cooling-off Period:** Minimum 3 days for loans >= 7 days; 1 day for loans < 7 days.
- **Disclosure:** Public disclosure of product terms and interest rate ranges.
- **Data Privacy:** Lending data must follow DPDP Act 2023 (Module 2 integration).

## 3. Implementation Steps (with DOD)

### Step 1: Lending Schema
- **Task:** Define `LendingProduct`, `LoanApplication`, and `KFSLog` models.
- **DOD:** Schema supports APR calculation and cooling-off timestamps.

### Step 2: KFS Generator API
- **Task:** Endpoint `POST /api/v1/lending/kfs` to calculate APR and generate a standard KFS.
- **DOD:** Output matches RBI standard format (JSON/PDF).

### Step 3: Cooling-off Enforcement
- **Task:** Logic in `DELETE /api/v1/lending/loan/{id}` to verify if within cooling-off period.
- **DOD:** API returns "Cooling-off Waiver applied" if within threshold.

### Step 4: Product Disclosure Dashboard
- **Task:** Public-facing API for product terms disclosure.
- **DOD:** Real-time disclosure page auto-updates based on product changes.

## 4. Verification Strategy
- **APR Validation:** Cross-check APR calculations with RBI sample datasets.
- **Timeline Verification:** Test cooling-off logic across weekend/holiday boundaries.
