from sqlalchemy import create_engine, Column, String, DateTime, JSON, Boolean, ForeignKey, Float, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import datetime
import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:pass@db:5432/compliance")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Consent(Base):
    """Primary consent record per user/purpose."""
    __tablename__ = "consents"

    id = Column(String, primary_key=True, index=True) # Unique User ID or UUID
    purpose = Column(String, nullable=False) # e.g., "marketing", "kyc_verification"
    is_active = Column(Boolean, default=True)
    consent_given_at = Column(DateTime, default=datetime.datetime.utcnow)
    last_updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
    metadata_json = Column(JSON, nullable=True) # Browser, IP, Version of T&C

class ConsentAuditLog(Base):
    """Immutable audit trail for every consent action."""
    __tablename__ = "consent_audit_logs"

    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, index=True)
    action = Column(String) # GIVEN, UPDATED, WITHDRAWN
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    previous_state = Column(JSON, nullable=True)
    new_state = Column(JSON, nullable=True)
    reason = Column(String, nullable=True)

class DPDPRightsRequest(Base):
    """Track DPDP rights requests (access / erasure / correction) with statutory timelines."""
    __tablename__ = "dpdp_rights_requests"

    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, index=True)  # encrypted user id
    request_type = Column(String, index=True)  # ACCESS, ERASURE, CORRECTION
    status = Column(String, default="PENDING")  # PENDING, IN_PROGRESS, COMPLETED, REJECTED
    requested_at = Column(DateTime, default=datetime.datetime.utcnow)
    due_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    metadata_json = Column(JSON, nullable=True)

class DPDPRightsAuditLog(Base):
    """Immutable audit entries for each DPDP rights request transition."""
    __tablename__ = "dpdp_rights_audit_logs"

    id = Column(String, primary_key=True, index=True)
    request_id = Column(String, index=True)
    action = Column(String)  # CREATED, STATUS_UPDATED, COMPLETED
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    previous_state = Column(JSON, nullable=True)
    new_state = Column(JSON, nullable=True)
    reason = Column(String, nullable=True)

class DPDPDataInventoryItem(Base):
    """DPDP data inventory + mapping (what data, where it lives, retention, purpose)."""
    __tablename__ = "dpdp_data_inventory"

    id = Column(String, primary_key=True, index=True)
    data_category = Column(String, index=True)  # e.g. PAN, Aadhaar, Email, Address
    purpose = Column(String, index=True)  # e.g. KYC, Underwriting, Marketing
    system_name = Column(String, nullable=True)  # e.g. Postgres, S3, CRM
    storage_locations = Column(JSON, nullable=True)  # e.g. ["postgres://...", "s3://bucket/path"]
    retention_days = Column(Integer, nullable=True)
    lawful_basis = Column(String, nullable=True)  # CONSENT, CONTRACT, LEGAL_OBLIGATION, LEGITIMATE_USE
    consent_purpose = Column(String, nullable=True)  # Link to Consent.purpose when basis is CONSENT
    contains_sensitive_data = Column(Boolean, default=False)
    cross_border_transfer = Column(Boolean, default=False)
    vendor_or_processor = Column(String, nullable=True)
    owner = Column(String, nullable=True)
    last_reviewed_at = Column(DateTime, default=datetime.datetime.utcnow)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

class DPDPBreachIncident(Base):
    """DPDP personal data breach incident (detection + 72-hour notification workflow)."""
    __tablename__ = "dpdp_breach_incidents"

    id = Column(String, primary_key=True, index=True)
    incident_type = Column(String, index=True)  # DATA_LEAK, RANSOMWARE, UNAUTHORIZED_ACCESS, etc.
    severity = Column(String, nullable=True)  # LOW, MEDIUM, HIGH (MVP)
    detected_at = Column(DateTime, default=datetime.datetime.utcnow)
    notification_deadline_at = Column(DateTime, nullable=True)
    notified_at = Column(DateTime, nullable=True)
    status = Column(String, default="PENDING_NOTIFICATION")  # PENDING_NOTIFICATION, NOTIFIED, RESOLVED
    description = Column(String, nullable=True)
    affected_data_categories = Column(JSON, nullable=True)  # ["PAN", "Address", ...]
    affected_user_count = Column(Integer, nullable=True)
    remediation_status = Column(String, default="OPEN")  # OPEN, CONTAINED, RESOLVED
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

class DPDPBreachAuditLog(Base):
    """Immutable audit entries for DPDP breach incident lifecycle."""
    __tablename__ = "dpdp_breach_audit_logs"

    id = Column(String, primary_key=True, index=True)
    incident_id = Column(String, index=True)
    action = Column(String)  # CREATED, STATUS_UPDATED, NOTIFIED, RESOLVED
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    previous_state = Column(JSON, nullable=True)
    new_state = Column(JSON, nullable=True)
    reason = Column(String, nullable=True)

class DPDPDataTransferRequest(Base):
    """Cross-border personal data transfer control under DPDP."""
    __tablename__ = "dpdp_data_transfer_requests"

    id = Column(String, primary_key=True, index=True)
    request_type = Column(String, default="CROSS_BORDER_TRANSFER")  # MVP fixed
    data_categories = Column(JSON, nullable=True)  # ["PAN", "Address", ...]
    purpose = Column(String, nullable=True)
    destination_country = Column(String, index=True)
    destination_system = Column(String, nullable=True)
    lawful_basis = Column(String, nullable=True)
    consent_purpose = Column(String, nullable=True)
    status = Column(String, default="PENDING")  # PENDING, APPROVED, REJECTED
    requested_at = Column(DateTime, default=datetime.datetime.utcnow)
    approved_at = Column(DateTime, nullable=True)
    rejected_at = Column(DateTime, nullable=True)
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

class DPDPTransferAuditLog(Base):
    """Immutable audit log for cross-border transfer lifecycle."""
    __tablename__ = "dpdp_transfer_audit_logs"

    id = Column(String, primary_key=True, index=True)
    request_id = Column(String, index=True)
    action = Column(String)  # CREATED, APPROVED, REJECTED
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    previous_state = Column(JSON, nullable=True)
    new_state = Column(JSON, nullable=True)
    reason = Column(String, nullable=True)

class KYCProfile(Base):
    """Customer KYC profile per RBI Master Directions 2016."""
    __tablename__ = "kyc_profiles"

    id = Column(String, primary_key=True, index=True) # Encrypted PAN or Customer ID
    full_name = Column(String, nullable=False)
    risk_category = Column(String, default="LOW") # LOW, MEDIUM, HIGH
    is_pep = Column(Boolean, default=False) # Politically Exposed Person
    last_verified_at = Column(DateTime, default=datetime.datetime.utcnow)
    data_json = Column(JSON, nullable=True) # Aadhaar masking, address, etc.

class RiskHistory(Base):
    """Trail of risk categorization changes."""
    __tablename__ = "risk_history"

    id = Column(String, primary_key=True, index=True)
    customer_id = Column(String, ForeignKey("kyc_profiles.id"), index=True)
    old_risk = Column(String)
    new_risk = Column(String)
    changed_at = Column(DateTime, default=datetime.datetime.utcnow)
    changed_by = Column(String)
    reason = Column(String)
    is_manual_override = Column(Boolean, default=False)

class KYCTransaction(Base):
    """Transaction log for CTR/STR monitoring."""
    __tablename__ = "kyc_transactions"

    id = Column(String, primary_key=True, index=True)
    customer_id = Column(String, ForeignKey("kyc_profiles.id"), index=True)
    amount = Column(Float)
    transaction_type = Column(String)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    is_ctr_flagged = Column(Boolean, default=False)
    is_str_flagged = Column(Boolean, default=False) # Suspicious Transaction Report flag
    suspicious_reason = Column(String, nullable=True)
    is_suspicious = Column(Boolean, default=False) # Potential STR flag
    retention_expires_at = Column(DateTime, nullable=True) # 5-year retention
    reported_at = Column(DateTime, nullable=True) # When filed/submitted to FIU-IND

class LendingProduct(Base):
    """Product disclosure per RBI Digital Lending Directions."""
    __tablename__ = "lending_products"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    interest_rate_min = Column(Float)
    interest_rate_max = Column(Float)
    processing_fee_percentage = Column(Float)
    tenure_days_min = Column(Integer)
    tenure_days_max = Column(Integer)
    is_active = Column(Boolean, default=True)

class LoanApplication(Base):
    """Individual loan instance with cooling-off enforcement."""
    __tablename__ = "loan_applications"

    id = Column(String, primary_key=True, index=True)
    customer_id = Column(String, ForeignKey("kyc_profiles.id"), index=True)
    product_id = Column(String, ForeignKey("lending_products.id"))
    principal_amount = Column(Float)
    disbursed_at = Column(DateTime, nullable=True) # Start of cooling-off
    cooling_off_ends_at = Column(DateTime, nullable=True)
    is_fully_repaid = Column(Boolean, default=False)
    status = Column(String, default="APPLIED") # APPLIED, APPROVED, DISBURSED, CLOSED

class KFSLog(Base):
    """Audit trail for Key Fact Statements issued."""
    __tablename__ = "kfs_logs"

    id = Column(String, primary_key=True, index=True)
    loan_id = Column(String, index=True)
    apr_calculated = Column(Float)
    all_in_cost = Column(Float)
    generated_at = Column(DateTime, default=datetime.datetime.utcnow)
    recovery_agent_details = Column(String)

class RegulatoryCircular(Base):
    """Real-time monitoring log for RBI/SEBI/MeitY circulars."""
    __tablename__ = "regulatory_circulars"

    id = Column(String, primary_key=True, index=True)
    source = Column(String) # RBI, SEBI, MEITY
    title = Column(String)
    official_url = Column(String)
    published_date = Column(DateTime)
    ai_summary = Column(String, nullable=True)
    importance_score = Column(Integer, default=5) # 1-10

class CreditLimitIncreaseAttempt(Base):
    """Track credit limit increase attempts to enforce RBI prohibitions."""
    __tablename__ = "credit_limit_increase_attempts"

    id = Column(String, primary_key=True, index=True)
    loan_id = Column(String, ForeignKey("loan_applications.id"), index=True)
    customer_id = Column(String, index=True, nullable=True)
    requested_increase_amount = Column(Float)
    requested_at = Column(DateTime, default=datetime.datetime.utcnow)
    decision = Column(String, default="PENDING")  # APPROVED, REJECTED, PENDING
    rejection_reason = Column(String, nullable=True)
    is_prohibited_by_cooling_off = Column(Boolean, default=False)
    metadata_json = Column(JSON, nullable=True)

class BorrowerCommunicationLog(Base):
    """Audit trail for borrower communications."""
    __tablename__ = "borrower_communications"

    id = Column(String, primary_key=True, index=True)
    loan_id = Column(String, ForeignKey("loan_applications.id"), index=True)
    channel = Column(String, index=True)  # EMAIL, SMS, IN_APP
    title = Column(String, nullable=True)
    body = Column(String, nullable=True)
    sent_at = Column(DateTime, default=datetime.datetime.utcnow)
    status = Column(String, default="SENT")  # SENT, FAILED
    metadata_json = Column(JSON, nullable=True)

class ProductDisclosureUpdate(Base):
    """Public product disclosure updates (auto-updater MVP)."""
    __tablename__ = "product_disclosure_updates"

    id = Column(String, primary_key=True, index=True)
    product_id = Column(String, ForeignKey("lending_products.id"), index=True)
    version = Column(String, default="1.0.0")
    content_html = Column(String)
    status = Column(String, default="PUBLISHED")  # DRAFT, PUBLISHED
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

class CircularAlert(Base):
    """Customer-specific impact alerts generated by the AI engine."""
    __tablename__ = "circular_alerts"

    id = Column(String, primary_key=True, index=True)
    circular_id = Column(String, ForeignKey("regulatory_circulars.id"))
    impact_description = Column(String)
    action_items = Column(JSON) # List of steps for the customer
    deadline = Column(DateTime, nullable=True)
    notified_at = Column(DateTime, default=datetime.datetime.utcnow)

class CyberIncident(Base):
    """RBI-mandated Cyber Incident Reporting (July 2024 Framework)."""
    __tablename__ = "cyber_incidents"

    id = Column(String, primary_key=True, index=True)
    incident_type = Column(String) # PHISHING, MALWARE, RANSOMWARE, DATA_LEAK
    severity = Column(String) # LOW, MEDIUM, HIGH, CRITICAL
    detected_at = Column(DateTime, default=datetime.datetime.utcnow)
    reported_at = Column(DateTime, nullable=True) # Official RBI notification timestamp
    description = Column(String)
    root_cause = Column(String, nullable=True)
    remediation_status = Column(String, default="OPEN") # OPEN, CONTAINED, RESOLVED
    rbi_notification_deadline = Column(DateTime) # Auto-calculated (2-6 hours)

class CyberIncidentAuditLog(Base):
    """Immutable audit entries for cyber incident lifecycle changes."""
    __tablename__ = "cyber_incident_audit_logs"

    id = Column(String, primary_key=True, index=True)
    incident_id = Column(String, index=True)
    action = Column(String)  # CREATED, NOTIFIED, REMEDIATION_UPDATED
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    previous_state = Column(JSON, nullable=True)
    new_state = Column(JSON, nullable=True)
    reason = Column(String, nullable=True)

class VendorRiskRegister(Base):
    """Third-party IT vendor risk management."""
    __tablename__ = "vendor_risks"

    id = Column(String, primary_key=True, index=True)
    vendor_name = Column(String, nullable=False)
    service_type = Column(String) # CLOUD, API, MANAGED_IT
    risk_level = Column(String) # LOW, MEDIUM, HIGH
    last_audit_at = Column(DateTime)
    next_audit_deadline = Column(DateTime)
    is_compliant = Column(Boolean, default=True)
    contract_expiry_at = Column(DateTime)

class GovernancePolicy(Base):
    """RBI-compliant IT Governance & Security Policies."""
    __tablename__ = "governance_policies"

    id = Column(String, primary_key=True, index=True)
    title = Column(String, nullable=False) # e.g., "Information Security Policy"
    version = Column(String, default="1.0.0")
    content_html = Column(String) # Pre-filled RBI template content
    last_reviewed_at = Column(DateTime, default=datetime.datetime.utcnow)
    status = Column(String, default="DRAFT") # DRAFT, APPROVED, PUBLISHED

class AuditEvidence(Base):
    """Vault for storing evidence files for RBI IS Audits."""
    __tablename__ = "audit_evidence"

    id = Column(String, primary_key=True, index=True)
    policy_id = Column(String, ForeignKey("governance_policies.id"), nullable=True)
    title = Column(String, nullable=False)
    file_path_encrypted = Column(String) # S3 Path (Encrypted)
    uploaded_at = Column(DateTime, default=datetime.datetime.utcnow)
    evidence_type = Column(String) # LOG, SCREENSHOT, DOCUMENT
    tags = Column(JSON) # e.g., ["CYBER_INCIDENT", "VULNERABILITY_SCAN"]

class AlgoStrategy(Base):
    """SEBI-mandated Algo Trading Strategy Registration."""
    __tablename__ = "algo_strategies"

    id = Column(String, primary_key=True, index=True)
    strategy_name = Column(String, nullable=False)
    risk_profile = Column(String) # CONSERVATIVE, AGGRESSIVE
    sebi_registration_number = Column(String, nullable=True)
    status = Column(String, default="PENDING_APPROVAL") # PENDING_APPROVAL, APPROVED, REJECTED
    approved_at = Column(DateTime, nullable=True)

class BrokerAudit(Base):
    """SEBI Automated Reporting for Brokers."""
    __tablename__ = "broker_audits"

    id = Column(String, primary_key=True, index=True)
    audit_date = Column(DateTime, default=datetime.datetime.utcnow)
    compliance_score = Column(Integer)
    report_url = Column(String)
    defects_found = Column(JSON) # List of violations/gaps

class AccessibilityAudit(Base):
    """WCAG 2.1 accessibility audit (MVP)."""
    __tablename__ = "accessibility_audits"

    id = Column(String, primary_key=True, index=True)
    broker_id = Column(String, index=True, nullable=True)
    site_url = Column(String, nullable=True)
    wcag_version = Column(String, default="2.1")
    audit_score = Column(Integer, nullable=True)  # 0-100
    findings = Column(JSON, nullable=True)  # list of findings
    status = Column(String, default="COMPLETED")  # COMPLETED, IN_PROGRESS
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class AccessibilityRemediationItem(Base):
    """Remediation tracker for WCAG findings (MVP)."""
    __tablename__ = "accessibility_remediation_items"

    id = Column(String, primary_key=True, index=True)
    audit_id = Column(String, ForeignKey("accessibility_audits.id"), index=True)
    finding_type = Column(String, nullable=True)  # e.g. WCAG_2_1_1_1
    description = Column(String, nullable=True)
    status = Column(String, default="OPEN")  # OPEN, IN_PROGRESS, DONE
    due_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

class SEBIReportSubmission(Base):
    """Automated SEBI reporting submission tracking (MVP)."""
    __tablename__ = "sebi_report_submissions"

    id = Column(String, primary_key=True, index=True)
    broker_id = Column(String, index=True, nullable=True)
    report_type = Column(String, index=True)
    period_start = Column(DateTime, nullable=True)
    period_end = Column(DateTime, nullable=True)
    status = Column(String, default="SUBMITTED")  # SUBMITTED, FAILED, ACCEPTED
    submitted_at = Column(DateTime, default=datetime.datetime.utcnow)
    report_url = Column(String, nullable=True)
    payload_json = Column(JSON, nullable=True)

class ComplianceCalendarItem(Base):
    """Broker / RA compliance calendar items (MVP)."""
    __tablename__ = "compliance_calendar_items"

    id = Column(String, primary_key=True, index=True)
    owner_id = Column(String, index=True, nullable=True)  # broker_id or RA_id
    jurisdiction = Column(String, nullable=True)  # SEBI
    event_type = Column(String, nullable=True)  # REPORTING, AUDIT, REMEDIATION
    description = Column(String, nullable=True)
    due_at = Column(DateTime, nullable=True)
    status = Column(String, default="SCHEDULED")  # SCHEDULED, COMPLETED, OVERDUE
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class CoLendingPartner(Base):
    """RBI Co-Lending Model (CLM) Partner tracking."""
    __tablename__ = "colending_partners"

    id = Column(String, primary_key=True, index=True)
    partner_name = Column(String, nullable=False)
    partner_type = Column(String) # BANK, NBFC
    share_ratio = Column(Float) # e.g., 0.80 for 80% share
    escrow_account_verified = Column(Boolean, default=False)
    agreement_date = Column(DateTime)

class GroupExposure(Base):
    """RBI Group Exposure Limit (GEL) monitoring."""
    __tablename__ = "group_exposures"

    id = Column(String, primary_key=True, index=True)
    entity_name = Column(String, nullable=False)
    relationship_type = Column(String) # SUBSIDIARY, ASSOCIATE, JV
    current_exposure = Column(Float, default=0.0)
    max_limit = Column(Float)
    last_updated_at = Column(DateTime, default=datetime.datetime.utcnow)

class FIUIndFiling(Base):
    """Audit record for a FIU-IND filing (CTR/STR one-click submission)."""
    __tablename__ = "fiu_ind_filings"

    id = Column(String, primary_key=True, index=True)
    report_type = Column(String, index=True) # CTR, STR
    generated_at = Column(DateTime, default=datetime.datetime.utcnow)
    submitted_at = Column(DateTime, nullable=True)
    status = Column(String, default="GENERATED") # GENERATED, SUBMITTED
    payload_json = Column(JSON, nullable=True) # Submission payload (MVP)
    related_transaction_ids = Column(JSON, nullable=True) # txn ids included in filing
    submitted_by = Column(String, nullable=True) # User/system id (optional)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Create tables (In production, use Alembic)
Base.metadata.create_all(bind=engine)
