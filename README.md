# Compliance as a Service (CaaS) 🇮🇳

**Compliance-as-a-Service for fintech and tech firms in India.**  
This repository contains a FastAPI-based backend, a frontend app, and governance docs powering a multi-module compliance platform covering DPDP, KYC/AML, RBI digital lending, cybersecurity, SEBI broker compliance, and regulatory intelligence.

---

## ✨ What this platform does

**Core compliance modules included (MVP-ready):**
- **DPDP Act 2023**: consent management, data inventory, breach workflow, cross-border transfer approvals, rights requests
- **KYC/AML**: risk scoring, CTR/STR reports, FIU-IND submissions
- **RBI Digital Lending**: KFS generation, cooling-off enforcement, disclosures
- **Cybersecurity**: RBI incident workflows, vendor risk register, policy templates
- **SEBI Broker Compliance**: algo registration, accessibility audits, remediation tracking
- **Regulatory Intelligence**: circular summarization + auto impact alerts

---

## 🧱 Repo structure

```
CaaS/
├─ compliance-saas/
│  ├─ backend/                 # FastAPI backend
│  ├─ frontend/                # UI (if enabled)
│  ├─ grc-docs/                # Governance artifacts
│  └─ .env.example
├─ compliance-saas-india-roadmap.md
├─ HIVE.md
├─ PROGRESS.md
└─ test_compliance.db
```

---

## 🚀 Quickstart (Backend)

### 1) Local setup
```bash
cd compliance-saas/backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Backend runs at: **http://localhost:8000**

### 2) Docker (recommended)
```bash
cd compliance-saas/backend
docker compose up --build
```

---

## 🔌 Environment variables

Backend reads these variables (see `docker-compose.yml`):

- `DATABASE_URL` — PostgreSQL connection string  
- `AWS_REGION` — default is `ap-south-1`  
- `LOG_LEVEL` — `INFO` recommended  

---

## 📚 API Highlights

Some example endpoints (MVP-ready):

- **DPDP**
  - `POST /api/v1/consent`
  - `POST /api/v1/dpdp/rights/request`
  - `POST /api/v1/dpdp/breach/report`
  - `GET /api/v1/dpdp/readiness/score`

- **KYC/AML**
  - `POST /api/v1/kyc/score`
  - `POST /api/v1/kyc/transactions`
  - `GET /api/v1/kyc/reports/ctr`
  - `POST /api/v1/fiu/submit/ctr`

- **Digital Lending**
  - `POST /api/v1/lending/kfs`
  - `POST /api/v1/lending/credit-limit/attempt`

- **Cybersecurity**
  - `POST /api/v1/cyber/report`
  - `POST /api/v1/cyber/policies/generate`

- **SEBI**
  - `POST /api/v1/broker/algo/register`
  - `POST /api/v1/sebi/accessibility/audit/run`

---

## 🛡️ Security Notes

- PII masking is enforced in logs  
- Consent and KYC data is encrypted at rest  
- Immutable audit logs are generated per workflow  

---

## 🧭 Roadmap & Strategy

See:
- `compliance-saas-india-roadmap.md` → founder roadmap & GTM
- `HIVE.md` → internal status of modules & readiness  
- `PROGRESS.md` → engineering swarm status

---

## ✅ Tech stack

**Backend:** FastAPI + SQLAlchemy + Postgres  
**Infra:** Docker + AWS (Mumbai region)  
**Security:** Encryption, audit trails, PII masking  

---

## 🤝 Contributing

PRs welcome. Please open an issue first for major changes.

---

## 📄 License

Add your license here (MIT/Apache/Proprietary).

---

## 📬 Contact

If you’re building fintech or regulated software in India, this platform can save you months of compliance engineering.
