# 🏗️ Blueprint: Regulatory Intelligence Engine (Phase 2)

## 1. Architecture Overview
- **Crawler:** Mocked Python service to simulate monitoring of RBI, SEBI, and MeitY websites.
- **NLP Engine:** Integration with LLM (Claude/GPT) to summarize and classify circulars.
- **Alert System:** Notification logic for affected customers based on their active modules (KYC, Lending, DPDP).

## 2. GRC & Legal Requirements
- **Timeliness:** Summary must be delivered within 2–24 hours of official publication.
- **Accuracy:** LLM outputs must be verified against official PDF links.
- **Impact Analysis:** Every alert must answer: "What do I need to do by when?"

## 3. Implementation Steps (with DOD)

### Step 1: Intelligence Schema
- **Task:** Define `RegulatoryCircular` and `CircularAlert` models.
- **DOD:** System tracks circular source, date, and assigned importance level.

### Step 2: AI Summarization Service
- **Task:** Endpoint `POST /api/v1/intelligence/summarize` that takes raw text and returns a plain-English summary.
- **DOD:** Summary includes "Action Items" and "Deadlines".

### Step 3: Mock Crawler Integration
- **Task:** `POST /api/v1/intelligence/crawl` to simulate discovering a new RBI circular.
- **DOD:** System automatically generates alerts for relevant fintech customers.

## 4. Verification Strategy
- **Historical Analysis:** Test the engine against 3 real RBI circulars from 2024 to verify summary quality.
- **Impact Verification:** Ensure a "Digital Lending" circular only alerts customers with the Lending module active.
