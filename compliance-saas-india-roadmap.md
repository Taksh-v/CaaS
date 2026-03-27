# Compliance-as-a-Service — India
## Full Founder Roadmap: From Zero to ₹1Cr ARR

> **The one-line pitch:** Every fintech in India is a mandatory buyer of compliance infrastructure. Regulation is structural, not cyclical. We are building the compliance OS layer for India's 9,000+ fintech firms.

---

## Table of Contents
1. [The Opportunity](#the-opportunity)
2. [What to Build — Regulations to Automate](#what-to-build)
3. [Phase 0 — Validate Before You Build](#phase-0)
4. [Phase 1 — Build the MVP](#phase-1)
5. [Phase 2 — Expand the Platform](#phase-2)
6. [Phase 3 — Scale and Defend](#phase-3)
7. [Tech Stack](#tech-stack)
8. [Team Building](#team-building)
9. [Pricing Model](#pricing-model)
10. [GTM Strategy](#gtm-strategy)
11. [Success Metrics](#success-metrics)
12. [Fundraising Targets](#fundraising-targets)

---

## 1. The Opportunity <a name="the-opportunity"></a>

| Signal | Data |
|---|---|
| Fintech firms in India | 9,000+ |
| Regulators to comply with | RBI, SEBI, IRDAI, PFRDA, MeitY, FIU-IND, NPCI |
| In-house compliance team cost | ₹2–5 Crore/year |
| MSME credit gap | $12B+ |
| Hard deadlines hitting in 2026 | Multiple simultaneous |
| India-built compliance SaaS platforms | Near zero |

**Why right now:**
- DPDP Act 2023 rules are now active — every fintech needs a consent management system immediately
- RBI Digital Lending Directions (May 2025) created urgent compliance obligations for all NBFCs
- RBI Cybersecurity Framework (July 2024) mandates incident reporting within 2–6 hours
- SEBI Algo Trading + Digital Accessibility deadlines hit April 2026
- No single platform automates all of these together

---

## 2. What to Build — Regulations to Automate <a name="what-to-build"></a>

### 🔴 Phase 1 — Automate These First (Highest Urgency)

#### Module 1: KYC / AML — RBI Master Directions 2016
**Affects:** All 9,000+ fintech firms. Non-compliance = license loss.

What to automate:
- Customer due diligence and risk categorization (low / medium / high)
- Ongoing transaction monitoring and suspicious pattern flagging
- STR (Suspicious Transaction Report) and CTR (Cash Transaction Report) auto-generation in FIU-IND format
- 5-year record retention and audit trail for every KYC decision
- One-click filing to FIU-IND

---

#### Module 2: DPDP Act 2023 — Data Privacy Compliance
**Affects:** Every fintech handling personal data. Penalty up to ₹250 crore.

What to automate:
- Consent management platform (capture, store, and withdraw consent)
- Data inventory and mapping (what data, where it lives, retention period)
- Rights request workflow — erasure, access, correction within statutory timeline
- Data breach detection + 72-hour notification workflow to MeitY/RBI
- DPDP readiness score dashboard
- Cross-border data transfer controls

---

#### Module 3: RBI Digital Lending Directions (May 2025)
**Affects:** All NBFCs and digital lending fintechs. Issued May 2025 — urgent.

What to automate:
- Key Fact Statement (KFS) auto-generation (pulls loan terms, formats per RBI template)
- Cooling-off period enforcement workflow
- Prohibition enforcement on auto credit limit increases
- Borrower communication audit trail
- Public product disclosure page auto-updater

---

### 🟡 Phase 2 — Automate Next

#### Module 4: RBI Cybersecurity & IT Framework
**Affects:** All NBFCs, payment aggregators, PPI issuers.

What to automate:
- IT governance policy document generator (pre-filled RBI-compliant templates)
- Cyber incident response workflow with auto-notification to RBI within 2–6 hours
- Third-party IT vendor risk register and assessment portal
- IS audit checklist and evidence collector
- BCP/DR planning templates

---

#### Regulatory Intelligence Engine (The Killer Feature)
**No competitor has this at scale.**

What it does:
- AI crawler monitors RBI, SEBI, IRDAI, MeitY websites in real time
- Classifies every new circular — which regulation it amends, which customers are affected
- Sends plain-English summary to the right compliance officer within 2 hours
- Generates action checklist: "What you need to do and by when"
- Delivered via WhatsApp + email + in-app notification

---

### 🟢 Phase 3 — Expansion Modules

#### Module 5: SEBI Broker Compliance
- Algo trading strategy registration workflow
- WCAG 2.1 digital accessibility audit tool + remediation tracker
- Automated SEBI reporting to NSE/BSE
- Compliance calendar for brokers and RAs

#### Module 6: RBI Co-Lending & Group Regulation (Jan 2026)
- Co-lending arrangement compliance checker
- Group exposure limit dashboard
- Auto-generated RBI implementation plan templates
- Ongoing regulatory breach monitoring and alerts

---

## 3. Phase 0 — Validate Before You Build <a name="phase-0"></a>
**Timeline: Weeks 1–4 | Budget: ₹0–50K**

> Do not write a single line of product code until Phase 0 is complete.

### Steps

**Step 1: Build your target list**
- Identify 50 NBFCs, digital lenders, and payment fintechs with 20–500 employees
- Sources: Tracxn, Crunchbase, RBI's public NBFC list, LinkedIn
- Prioritize Series A–B companies — big enough to pay, small enough to move fast

**Step 2: Run 20 discovery calls**
- Call Compliance Officers, CTOs, and Heads of Legal
- One core question: *"Walk me through how you currently handle RBI/DPDP compliance."*
- Listen. Do not pitch. Map every tool they use, every pain point, every manual step
- Goal: confirm the pain is real and budget exists

**Step 3: Build the DPDP readiness checker (no-code)**
- 20-question web form using Typeform + Notion + GPT-4
- Outputs a "DPDP Compliance Score" with a basic gap summary
- Share for free on LinkedIn and fintech WhatsApp groups
- Gate the detailed gap report behind a 30-minute demo call
- Build time: 3 days. This is your first sales motion.

**Step 4: Get 3 LOIs (Letters of Intent)**
- From your 20 calls, secure 3 non-binding LOIs to pay ₹25–75K/month when product is ready
- This is your green light to build
- **Do not proceed to Phase 1 without at least 3 LOIs**

### Phase 0 Exit Criteria
- [ ] 20 discovery calls completed
- [ ] Top 3 compliance pain points confirmed by real users
- [ ] DPDP readiness checker live
- [ ] 3 signed LOIs in hand

---

## 4. Phase 1 — Build the MVP <a name="phase-1"></a>
**Timeline: Months 1–4 | Budget: ₹25–42L | Target: ₹5–10L MRR**

### Steps

**Step 1: Legal and infrastructure foundation**
- Register Private Limited company (MCA)
- Get reviewed by a fintech lawyer: NDA template, SaaS agreement, Data Processing Agreement
- Set up AWS Mumbai region (ap-south-1) — mandatory for RBI data localization
- Configure SOC-2-ready architecture from Day 1
- Budget: ₹3–5L

**Step 2: Build Module 1 — DPDP Compliance Manager**
- Consent management dashboard
- Data inventory and mapping tool
- Rights request workflow (erasure, access, correction)
- Breach incident log with 72-hour notification trigger
- Build time: 8–10 weeks

**Step 3: Build Module 2 — KYC/AML Workflow Engine**
- Customer risk scoring engine (low/medium/high)
- Suspicious transaction flagging rules engine
- STR/CTR report auto-generation in FIU-IND format
- Immutable audit trail for all KYC decisions
- API-first design for integration with existing onboarding stacks
- Build time: 6–8 weeks

**Step 4: Build the unified compliance dashboard**
- Single screen: all obligations, status (green/amber/red), deadlines, overdue items
- Real-time "compliance health score"
- This is the screen your customer's CCO opens every morning

**Step 5: Onboard first 5 paying customers**
- Convert 3 LOI holders + find 2 more through your discovery call pipeline
- Provide white-glove onboarding — set it up for them personally
- Charge full price. Do not discount at this stage.
- Use these 5 customers to find every edge case before scaling

### Phase 1 Exit Criteria
- [ ] Company registered and legal docs in place
- [ ] DPDP + KYC modules in production
- [ ] 5 paying customers onboarded
- [ ] Zero critical bugs
- [ ] NPS score > 50
- [ ] ₹5–10L MRR

---

## 5. Phase 2 — Expand the Platform <a name="phase-2"></a>
**Timeline: Months 5–9 | Target: ₹25–40L MRR, 20–30 customers**

### Steps

**Step 1: Build Module 3 — RBI Digital Lending Directions**
- Key Fact Statement auto-generator
- Cooling-off period enforcement workflow
- Borrower communication audit trail
- Public product disclosure auto-updater
- Target buyers: all NBFCs and digital lending fintechs

**Step 2: Build the Regulatory Intelligence Engine**
- AI crawler monitoring RBI, SEBI, IRDAI, MeitY
- Circular classification model (fine-tuned BERT)
- Customer impact mapping ("this circular affects your KYC workflow")
- Plain-English alerts via WhatsApp, email, and in-app within 2 hours
- This is your biggest retention and differentiation driver

**Step 3: Build Module 4 — Cybersecurity Compliance**
- RBI Cyber Resilience Framework checklist
- Policy document generator
- Incident response workflow with RBI auto-notification
- Vendor risk register
- IS audit evidence vault

**Step 4: Launch CA/law firm referral program**
- Partner with 10 fintech-focused CA firms and law firms
- They refer clients, you pay 15–20% of first-year contract value
- Referrals close 3x faster than cold outreach
- This becomes your primary growth channel in Phase 2

**Step 5: Raise seed round**
- Target: ₹3–8Cr at ₹25–40Cr valuation
- Target investors: Blume Ventures, Stellaris, Prime Venture Partners, Elevation Capital
- Pitch narrative: "Regulation is structural, not cyclical. Every Indian fintech is a mandatory buyer. We are building the compliance infrastructure layer."

### Phase 2 Exit Criteria
- [ ] 20–30 customers
- [ ] 4 compliance modules live
- [ ] Regulatory intelligence engine active
- [ ] CA/law firm referral program with 10 partners
- [ ] Seed round closed
- [ ] NRR > 110%
- [ ] ₹25–40L MRR

---

## 6. Phase 3 — Scale and Defend <a name="phase-3"></a>
**Timeline: Months 10–18 | Target: ₹1Cr+ MRR, 50+ customers**

### Steps

**Step 1: Add SEBI broker compliance module**
- Algo trading registration workflow
- WCAG 2.1 accessibility audit tool
- SEBI reporting automation to NSE/BSE
- Opens 3,000+ broker and RA accounts as a new segment

**Step 2: Launch enterprise tier — go upmarket**
- Target large NBFCs (AUM ₹2,000Cr+), small finance banks, payment aggregators
- Hire 2 enterprise sales reps with existing fintech relationships
- Average enterprise contract: ₹2–10L/month
- Offer on-premise / private cloud deployment option for security-conscious buyers

**Step 3: Get ISO 27001 + SOC 2 Type II certified**
- Start the audit process at Month 10 — takes 4–6 months
- Non-negotiable for enterprise and bank deals
- Without this, you lose every large deal to a "security review" that never completes
- Budget: ₹15–25L for audit and implementation

**Step 4: Launch compliance training product**
- Annual AML / KYC / DPDP certification courses for fintech staff
- Price: ₹5,000–15,000 per employee
- Sell to existing customer base first — zero incremental infra cost
- Turns your platform into a complete compliance OS

**Step 5: Series A fundraise + international exploration**
- Target: ₹20–40Cr Series A
- At ₹1Cr MRR with NRR 120%+, valuation target ₹80–150Cr
- Use capital to explore UAE and Singapore — both have complex fintech regulatory environments
- India-built compliance expertise travels well to emerging markets

### Phase 3 Exit Criteria
- [ ] 50+ customers
- [ ] RBI + SEBI coverage live
- [ ] ISO 27001 + SOC 2 Type II certified
- [ ] Enterprise tier with 5+ large accounts
- [ ] Training product live
- [ ] Series A closed
- [ ] ₹1Cr+ MRR

---

## 7. Tech Stack <a name="tech-stack"></a>

| Layer | Technology | Reason |
|---|---|---|
| Backend | Node.js + TypeScript or Python (FastAPI) | Speed + ecosystem; Python if AI-heavy team |
| Frontend | Next.js + Tailwind CSS + shadcn/ui | SSR for data freshness, rapid UI iteration |
| Primary DB | PostgreSQL | Structured compliance records, audit trails |
| Cache | Redis | Session management, real-time alerts |
| Document storage | AWS S3 (encrypted) | Compliance docs, evidence files, reports |
| AI layer | Anthropic Claude API + fine-tuned BERT | Circular summarization + classification |
| Infrastructure | AWS Mumbai (ap-south-1) | RBI data localization requirement |
| Containers | ECS / Fargate | Scalable, independently deployable modules |
| Secrets | HashiCorp Vault | Secrets management |
| Monitoring | CloudWatch + Datadog | Compliance-grade audit logging |

### Security — Non-Negotiable from Day 1
- AES-256 encryption for all data at rest
- TLS 1.3 for all data in transit
- Role-based access control (RBAC) with least-privilege principle
- Immutable, append-only audit logs
- Multi-factor authentication enforced for all users
- Regular penetration testing

### Key API Integrations to Build Early
- **FIU-IND API** — STR/CTR automated filing
- **RBI CKYC Registry** — KYC record access and filing
- **DigiLocker API** — KYC document verification
- **GSTN APIs** — NBFC compliance cross-checks
- **Aadhaar e-KYC** — via licensed KUA partner

### Estimated Build Cost (Phase 0–1)

| Item | Estimated Cost |
|---|---|
| Engineering (2 devs × 4 months) | ₹15–25L |
| Legal setup + fintech lawyer | ₹3–5L |
| AWS infra + tools + APIs (Year 1) | ₹2–4L |
| Sales, marketing, events | ₹5–8L |
| **Total** | **₹25–42L** |

---

## 8. Team Building <a name="team-building"></a>

| Role | When to Hire | Notes |
|---|---|---|
| **You (Founder)** | Day 1 | Product vision, customer discovery, sales. Founder sells first 10 deals personally. |
| **Co-founder / Lead Engineer** | Before Phase 1 | Full-stack, ideally fintech experience. Equity co-founder preferred over hired CTO. Most critical hire. |
| **Compliance Advisor** | Phase 1 | Former RBI/SEBI officer or senior NBFC compliance professional. Retainer ₹50K–1.5L/month or 0.5–1% equity. Validates every module you build. |
| **2nd Engineer** | Phase 2, Month 5 | Backend-focused. Owns regulatory intelligence engine and API integrations. |
| **Sales/BD** | Phase 2, Month 6 | Existing NBFC/fintech relationships. Ex-compliance officer or fintech law firm background preferred. |
| **Security Engineer** | Phase 3 | Owns SOC 2, ISO 27001, pen testing. Unblocks enterprise deals. |

---

## 9. Pricing Model <a name="pricing-model"></a>

> **Pricing principle:** Anchor to the pain, not your cost. In-house compliance team = ₹40–80L/year. Your annual contract should feel like a fraction of that.

### Tiers

| Tier | Price | Target Customer | Modules Included |
|---|---|---|---|
| **Starter** | ₹25,000/month | Seed–Series A fintechs, AUM < ₹100Cr | KYC/AML + DPDP + compliance calendar + basic audit trail |
| **Growth** | ₹75,000/month | Series A–C, AUM ₹100Cr–2,000Cr | Starter + RBI Digital Lending + STR/CTR auto-filing + cyber compliance + regulatory intelligence alerts |
| **Enterprise** | ₹2L–10L/month | Large NBFCs, banks, payment aggregators | Everything + multi-regulator coverage + on-premise option + white-glove onboarding + 99.9% SLA |

**Annual prepay:** Offer 2 months free for annual contracts. Locks revenue, kills budget-review churn.

### Additional Revenue Streams
- **Regulatory filing fees:** ₹500–2,000 per automated filing (STR, incident reports)
- **Compliance health audit:** ₹2–5L one-time gap analysis — best sales tool and standalone revenue
- **Compliance training courses:** ₹5,000–15,000 per employee per year (AML, KYC, DPDP certification)

---

## 10. GTM Strategy <a name="gtm-strategy"></a>

### Target Buyer (Primary)
**Who:** Salaried compliance officer at an NBFC or digital lending fintech, 50–500 employees, Series A–B stage, AUM ₹100–2,000 crore.

**Their pain:** Regulatory burden is identical to a large NBFC, but they can't afford a full compliance team. One regulatory miss could cost them their RBI license.

### Stakeholder Map
| Stakeholder | Role | How to Win Them |
|---|---|---|
| Chief Compliance Officer | Champion — uses it daily | Make them look like heroes. Show them how it saves hours. |
| CFO | Economic buyer — signs PO | ROI pitch: "₹75K/month vs ₹80L/year in-house team" |
| CTO | Technical gatekeeper | API-first, sandbox environment, thorough documentation |
| Board / Risk Committee | Blocker at large firms | SOC 2 cert + ISO 27001 + on-premise deployment option |

### Acquisition Channels

**Channel 1: Compliance health audit as a sales tool** (Highest conversion)
- Offer a free 30-minute "RBI Compliance Health Audit" to 50 target fintechs
- Output: AI-generated gap report against all applicable regulations
- Gap report closes the sale. Conversion target: 30% from audit to paid.

**Channel 2: Regulatory change content marketing** (Best for pipeline)
- Publish plain-English breakdown of every new RBI/SEBI circular within 24 hours
- Build a weekly newsletter: *"Compliance Watch India"*
- Target: 5,000 compliance officers as subscribers = warm pipeline
- Positions you as the authority before you pitch a product

**Channel 3: CA / law firm referral partnerships** (Fastest to close)
- Partner with 10 fintech-focused CA firms and law firms (AZB, Cyril Amarchand, etc.)
- They refer clients to you, you pay 15–20% first-year referral fee
- Clients trust their CA's recommendation — these close 3x faster

**Channel 4: Fintech association events** (Brand building)
- Sponsor and speak at: NASSCOM FutureOfFintech, FICCI Fintech, IIF events
- Cost: ₹2–5L/year in sponsorships
- Return: 50+ warm leads per event

---

## 11. Success Metrics <a name="success-metrics"></a>

### North Star Metric: MRR (Monthly Recurring Revenue)

### Key Metrics to Track
| Metric | Target | Why It Matters |
|---|---|---|
| MRR | See milestones below | Primary growth indicator |
| NRR (Net Revenue Retention) | > 120% | Expansion revenue > churn. Every new regulation = upsell. |
| CAC (Customer Acquisition Cost) | < ₹50K in Phase 1 | Keeps payback period under 3 months |
| Time-to-Value | < 2 weeks | How fast customer closes their first compliance gap |
| NPS | > 50 | Product-market fit indicator |

### Milestone Targets

| Milestone | MRR Target | Customers | Key Achievement |
|---|---|---|---|
| End of Phase 0 | ₹0 | 0 (3 LOIs) | 3 LOIs, 20 discovery calls, DPDP checker live |
| End of Phase 1 (Month 4) | ₹5–10L | 5 | DPDP + KYC modules live, NPS > 50 |
| End of Phase 2 (Month 9) | ₹25–40L | 20–30 | Seed round closed, regulatory intelligence live |
| End of Phase 3 (Month 18) | ₹1Cr+ | 50+ | ISO 27001 certified, Series A closed |

---

## 12. Fundraising Targets <a name="fundraising-targets"></a>

| Round | When | Amount | Valuation | Use of Funds |
|---|---|---|---|---|
| **Bootstrapped / Angel** | Phase 0–1 | ₹25–50L | — | Build MVP, first 5 customers, legal setup |
| **Seed** | End of Phase 2 (Month 9) | ₹3–8Cr | ₹25–40Cr | Hire sales + engineering, add SEBI module, ISO 27001 |
| **Series A** | End of Phase 3 (Month 18) | ₹20–40Cr | ₹80–150Cr | Enterprise sales team, UAE/Singapore expansion |

### Seed Pitch Narrative
> "India has 9,000+ fintech firms. Every single one is a mandatory buyer of compliance infrastructure — not because they want to, but because the government requires it. The DPDP Act, RBI Digital Lending Directions, and SEBI deadlines have created a compliance emergency with no good software solution. We automate what every fintech currently does manually, at a fraction of the cost of an in-house team. Regulation is our GTM. It never goes away. It only gets more complex."

---

## Quick Reference: What to Do This Week

If you're starting from zero today:

1. **Day 1–3:** Build the DPDP readiness checker (Typeform + GPT-4). Share it in 5 fintech WhatsApp groups.
2. **Day 4–7:** Make a list of 50 target NBFCs from RBI's public NBFC register.
3. **Week 2:** Start booking discovery calls. Target 20 calls in 3 weeks.
4. **Week 3:** Reach out to one fintech-focused CA firm about a referral partnership.
5. **Week 4:** Evaluate if you have 3 LOIs. If yes — find your technical co-founder and start Phase 1.

---

*Document version: March 2026 | Built for Indian fintech compliance market*
