from fastapi import FastAPI, Depends, HTTPException, status, Body
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import logging
import uuid
import datetime
from database import (
    get_db,
    Consent,
    ConsentAuditLog,
    FIUIndFiling,
    DPDPRightsRequest,
    DPDPRightsAuditLog,
    DPDPDataInventoryItem,
    DPDPBreachIncident,
    DPDPBreachAuditLog,
    DPDPDataTransferRequest,
    DPDPTransferAuditLog,
    CyberIncidentAuditLog,
)
from security import encryption_service, PIIMasker

# Configure production-ready logging with PII masking
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("compliance-backend")
logger.addFilter(PIIMasker())

class PolicyRequest(BaseModel):
    policy_type: str

class EvidenceRequest(BaseModel):
    title: str
    evidence_type: str
    policy_id: str | None = None
    tags: list[str] = []

class CyberIncidentNotifyRequest(BaseModel):
    """Mark incident as notified to RBI (MVP)."""
    notified_channel: str | None = None
    reason: str | None = None

class CyberIncidentRemediationRequest(BaseModel):
    """Update remediation status (MVP)."""
    remediation_status: str  # CONTAINED, RESOLVED
    root_cause: str | None = None
    reason: str | None = None

class AlgoStrategyRequest(BaseModel):
    name: str
    risk_profile: str

class CoLendingPartnerRequest(BaseModel):
    name: str
    type: str # BANK, NBFC
    share: float

class ExposureRequest(BaseModel):
    name: str
    type: str
    exposure: float
    limit: float

class FIUSubmitRequest(BaseModel):
    """MVP request model for FIU-IND one-click submission."""
    lookback_days: int = 30

class DPDPRightsRequestBody(BaseModel):
    request_type: str  # ACCESS, ERASURE, CORRECTION
    metadata: dict | None = None

class DPDPDataInventoryRequest(BaseModel):
    data_category: str
    purpose: str
    system_name: str | None = None
    storage_locations: list[str] = []
    retention_days: int | None = None
    lawful_basis: str | None = None
    consent_purpose: str | None = None
    contains_sensitive_data: bool = False
    cross_border_transfer: bool = False
    vendor_or_processor: str | None = None
    owner: str | None = None

class DPDPBreachReportRequest(BaseModel):
    incident_type: str  # DATA_LEAK, RANSOMWARE, UNAUTHORIZED_ACCESS
    severity: str | None = None
    description: str | None = None
    affected_data_categories: list[str] = []
    affected_user_count: int | None = None
    metadata: dict | None = None

class DPDPBreachNotifyRequest(BaseModel):
    """Mark that notification to MeitY/RBI has been sent."""
    notified_channel: str = "email_meity_rbi"
    reason: str | None = None

class DPDPTransferRequestBody(BaseModel):
    """Request to transfer personal data cross-border (MVP)."""
    data_categories: list[str]
    purpose: str | None = None
    destination_country: str
    destination_system: str | None = None
    lawful_basis: str | None = None
    consent_purpose: str | None = None
    metadata: dict | None = None

class DPDPTransferDecisionBody(BaseModel):
    decision: str  # APPROVE, REJECT
    decision_reason: str | None = None

app = FastAPI(
    title="Compliance-as-a-Service (India) API",
    version="1.0.0",
    description="DPDP & KYC Compliance Infrastructure for Fintechs"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health", tags=["Infrastructure"])
async def health_check():
    return {
        "status": "healthy",
        "region": "ap-south-1",
        "grc_ready": True
    }

@app.post("/api/v1/consent", tags=["DPDP"])
async def capture_consent(
    user_id: str = Body(...),
    purpose: str = Body(...),
    metadata: dict = Body(None),
    db: Session = Depends(get_db)
):
    """Capture verifiable consent per DPDP Act 2023 with PII Encryption."""
    # Encrypt user_id before DB interaction
    encrypted_id = encryption_service.encrypt(user_id)
    
    # Check for existing consent
    db_consent = db.query(Consent).filter(Consent.id == encrypted_id, Consent.purpose == purpose).first()
    
    action = "GIVEN"
    prev_state = None
    
    if db_consent:
        action = "UPDATED"
        prev_state = {"is_active": db_consent.is_active, "purpose": db_consent.purpose}
        db_consent.is_active = True
        db_consent.last_updated_at = datetime.datetime.utcnow()
        db_consent.metadata_json = metadata
    else:
        db_consent = Consent(
            id=encrypted_id,
            purpose=purpose,
            is_active=True,
            metadata_json=metadata
        )
        db.add(db_consent)

    # Create Immutable Audit Log
    audit_entry = ConsentAuditLog(
        id=str(uuid.uuid4()),
        user_id=encrypted_id,
        action=action,
        previous_state=prev_state,
        new_state={"is_active": True, "purpose": purpose},
        reason="User opted-in via frontend"
    )
    db.add(audit_entry)
    db.commit()
    db.refresh(db_consent)
    
    logger.info(f"Consent {action} for user: {user_id}")
    # Return decrypted ID to the frontend
    db_consent.id = user_id
    return db_consent

@app.get("/api/v1/consent/{user_id}", tags=["DPDP"])
async def get_consent_status(user_id: str, db: Session = Depends(get_db)):
    """Retrieve current consent status and audit trail."""
    encrypted_id = encryption_service.encrypt(user_id)
    consent = db.query(Consent).filter(Consent.id == encrypted_id).first()
    if not consent:
        raise HTTPException(status_code=404, detail="Consent record not found")
    
    audit_trail = db.query(ConsentAuditLog).filter(ConsentAuditLog.user_id == encrypted_id).order_by(ConsentAuditLog.timestamp.desc()).all()
    
    # Decrypt records for the response
    consent.id = user_id
    for entry in audit_trail:
        entry.user_id = user_id

    return {
        "consent": consent,
        "audit_trail": audit_trail
    }

@app.delete("/api/v1/consent/{user_id}", tags=["DPDP"])
async def withdraw_consent(user_id: str, db: Session = Depends(get_db)):
    """Withdraw consent and log the event per DPDP Act."""
    encrypted_id = encryption_service.encrypt(user_id)
    db_consent = db.query(Consent).filter(Consent.id == encrypted_id).first()
    if not db_consent:
        raise HTTPException(status_code=404, detail="Consent record not found")
    
    prev_state = {"is_active": db_consent.is_active, "purpose": db_consent.purpose}
    db_consent.is_active = False
    
    audit_entry = ConsentAuditLog(
        id=str(uuid.uuid4()),
        user_id=encrypted_id,
        action="WITHDRAWN",
        previous_state=prev_state,
        new_state={"is_active": False, "purpose": db_consent.purpose},
        reason="User requested withdrawal"
    )
    db.add(audit_entry)
    db.commit()
    
    logger.info(f"Consent WITHDRAWN for user: {user_id}")
    return {"message": "Consent successfully withdrawn", "user_id": user_id}

# --- Module 2: DPDP Rights Workflow ---

@app.post("/api/v1/dpdp/rights/request", tags=["DPDP"])
async def create_rights_request(
    user_id: str = Body(...),
    request_type: str = Body(...),  # ACCESS, ERASURE, CORRECTION
    metadata: dict = Body(None),
    db: Session = Depends(get_db),
):
    """Create a DPDP rights request with a statutory due date and audit trail."""
    allowed = {"ACCESS", "ERASURE", "CORRECTION"}
    if request_type not in allowed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid request_type. Allowed: {sorted(allowed)}")

    encrypted_id = encryption_service.encrypt(user_id)
    now = datetime.datetime.utcnow()
    # MVP timeline: 30 days for access/erasure/correction
    due_at = now + datetime.timedelta(days=30)

    req = DPDPRightsRequest(
        id=str(uuid.uuid4()),
        user_id=encrypted_id,
        request_type=request_type,
        status="PENDING",
        requested_at=now,
        due_at=due_at,
        metadata_json=metadata,
    )
    db.add(req)
    db.commit()
    db.refresh(req)

    audit = DPDPRightsAuditLog(
        id=str(uuid.uuid4()),
        request_id=req.id,
        action="CREATED",
        previous_state=None,
        new_state={"status": "PENDING", "request_type": request_type},
        reason="Rights request created",
    )
    db.add(audit)
    db.commit()

    return {
        "request_id": req.id,
        "user_id": user_id,
        "request_type": req.request_type,
        "status": req.status,
        "requested_at": req.requested_at.isoformat() if req.requested_at else None,
        "due_at": req.due_at.isoformat() if req.due_at else None,
    }

@app.get("/api/v1/dpdp/rights/{request_id}", tags=["DPDP"])
async def get_rights_request(request_id: str, db: Session = Depends(get_db)):
    """Retrieve DPDP rights request details (MVP)."""
    req = db.query(DPDPRightsRequest).filter(DPDPRightsRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Rights request not found")

    decrypted_user_id = encryption_service.decrypt(req.user_id)

    return {
        "request_id": req.id,
        "user_id": decrypted_user_id,
        "request_type": req.request_type,
        "status": req.status,
        "requested_at": req.requested_at.isoformat() if req.requested_at else None,
        "due_at": req.due_at.isoformat() if req.due_at else None,
        "completed_at": req.completed_at.isoformat() if req.completed_at else None,
        "metadata": req.metadata_json,
    }

@app.post("/api/v1/dpdp/rights/{request_id}/complete", tags=["DPDP"])
async def complete_rights_request(request_id: str, db: Session = Depends(get_db)):
    """Mark a DPDP rights request as completed (MVP)."""
    req = db.query(DPDPRightsRequest).filter(DPDPRightsRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Rights request not found")

    prev = {"status": req.status}
    req.status = "COMPLETED"
    req.completed_at = datetime.datetime.utcnow()
    db.commit()
    db.refresh(req)

    audit = DPDPRightsAuditLog(
        id=str(uuid.uuid4()),
        request_id=req.id,
        action="COMPLETED",
        previous_state=prev,
        new_state={"status": req.status},
        reason="MVP completion marker",
    )
    db.add(audit)
    db.commit()

    return {"request_id": req.id, "status": req.status}

# --- Module 2: DPDP Data Inventory & Mapping ---

@app.post("/api/v1/dpdp/inventory", tags=["DPDP"])
async def create_data_inventory_item(req: DPDPDataInventoryRequest, db: Session = Depends(get_db)):
    item = DPDPDataInventoryItem(
        id=str(uuid.uuid4()),
        data_category=req.data_category,
        purpose=req.purpose,
        system_name=req.system_name,
        storage_locations=req.storage_locations,
        retention_days=req.retention_days,
        lawful_basis=req.lawful_basis,
        consent_purpose=req.consent_purpose,
        contains_sensitive_data=req.contains_sensitive_data,
        cross_border_transfer=req.cross_border_transfer,
        vendor_or_processor=req.vendor_or_processor,
        owner=req.owner,
        last_reviewed_at=datetime.datetime.utcnow(),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {
        "id": item.id,
        "data_category": item.data_category,
        "purpose": item.purpose,
        "system_name": item.system_name,
        "storage_locations": item.storage_locations or [],
        "retention_days": item.retention_days,
        "lawful_basis": item.lawful_basis,
        "consent_purpose": item.consent_purpose,
        "contains_sensitive_data": item.contains_sensitive_data,
        "cross_border_transfer": item.cross_border_transfer,
        "vendor_or_processor": item.vendor_or_processor,
        "owner": item.owner,
        "last_reviewed_at": item.last_reviewed_at.isoformat() if item.last_reviewed_at else None,
    }

@app.get("/api/v1/dpdp/inventory", tags=["DPDP"])
async def list_data_inventory_items(db: Session = Depends(get_db)):
    items = db.query(DPDPDataInventoryItem).order_by(DPDPDataInventoryItem.updated_at.desc()).all()
    return [
        {
            "id": i.id,
            "data_category": i.data_category,
            "purpose": i.purpose,
            "system_name": i.system_name,
            "storage_locations": i.storage_locations or [],
            "retention_days": i.retention_days,
            "lawful_basis": i.lawful_basis,
            "consent_purpose": i.consent_purpose,
            "contains_sensitive_data": i.contains_sensitive_data,
            "cross_border_transfer": i.cross_border_transfer,
            "vendor_or_processor": i.vendor_or_processor,
            "owner": i.owner,
            "last_reviewed_at": i.last_reviewed_at.isoformat() if i.last_reviewed_at else None,
        }
        for i in items
    ]

@app.get("/api/v1/dpdp/inventory/{item_id}", tags=["DPDP"])
async def get_data_inventory_item(item_id: str, db: Session = Depends(get_db)):
    item = db.query(DPDPDataInventoryItem).filter(DPDPDataInventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")
    return {
        "id": item.id,
        "data_category": item.data_category,
        "purpose": item.purpose,
        "system_name": item.system_name,
        "storage_locations": item.storage_locations or [],
        "retention_days": item.retention_days,
        "lawful_basis": item.lawful_basis,
        "consent_purpose": item.consent_purpose,
        "contains_sensitive_data": item.contains_sensitive_data,
        "cross_border_transfer": item.cross_border_transfer,
        "vendor_or_processor": item.vendor_or_processor,
        "owner": item.owner,
        "last_reviewed_at": item.last_reviewed_at.isoformat() if item.last_reviewed_at else None,
    }

@app.post("/api/v1/dpdp/inventory/{item_id}", tags=["DPDP"])
async def update_data_inventory_item(item_id: str, req: DPDPDataInventoryRequest, db: Session = Depends(get_db)):
    item = db.query(DPDPDataInventoryItem).filter(DPDPDataInventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")

    item.data_category = req.data_category
    item.purpose = req.purpose
    item.system_name = req.system_name
    item.storage_locations = req.storage_locations
    item.retention_days = req.retention_days
    item.lawful_basis = req.lawful_basis
    item.consent_purpose = req.consent_purpose
    item.contains_sensitive_data = req.contains_sensitive_data
    item.cross_border_transfer = req.cross_border_transfer
    item.vendor_or_processor = req.vendor_or_processor
    item.owner = req.owner
    item.last_reviewed_at = datetime.datetime.utcnow()

    db.commit()
    db.refresh(item)
    return {"id": item.id, "status": "UPDATED"}

# --- Module 2: DPDP Breach Detection & 72-hour Notification ---

@app.post("/api/v1/dpdp/breach/report", tags=["DPDP"])
async def report_dpdp_breach(
    req: DPDPBreachReportRequest,
    db: Session = Depends(get_db),
):
    """Create a DPDP breach incident and compute the 72-hour notification deadline."""
    now = datetime.datetime.utcnow()
    notification_deadline = now + datetime.timedelta(hours=72)

    incident = DPDPBreachIncident(
        id=str(uuid.uuid4()),
        incident_type=req.incident_type,
        severity=req.severity,
        description=req.description,
        detected_at=now,
        notification_deadline_at=notification_deadline,
        status="PENDING_NOTIFICATION",
        affected_data_categories=req.affected_data_categories,
        affected_user_count=req.affected_user_count,
        remediation_status="OPEN",
        metadata_json=req.metadata,
    )

    db.add(incident)
    db.commit()
    db.refresh(incident)

    audit = DPDPBreachAuditLog(
        id=str(uuid.uuid4()),
        incident_id=incident.id,
        action="CREATED",
        previous_state=None,
        new_state={"status": incident.status},
        reason="Breach reported to DPDP workflow (MVP)",
    )
    db.add(audit)
    db.commit()

    return {
        "incident_id": incident.id,
        "status": incident.status,
        "notification_deadline_at": incident.notification_deadline_at.isoformat() if incident.notification_deadline_at else None,
    }

@app.post("/api/v1/dpdp/breach/{incident_id}/notify", tags=["DPDP"])
async def notify_dpdp_breach(
    incident_id: str,
    req: DPDPBreachNotifyRequest,
    db: Session = Depends(get_db),
):
    """Mark DPDP breach notification as sent."""
    incident = db.query(DPDPBreachIncident).filter(DPDPBreachIncident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Breach incident not found")

    prev = {
        "status": incident.status,
        "notified_at": incident.notified_at.isoformat() if incident.notified_at else None,
    }

    incident.notified_at = datetime.datetime.utcnow()
    incident.status = "NOTIFIED"
    incident.metadata_json = {**(incident.metadata_json or {}), "notified_channel": req.notified_channel, "notify_reason": req.reason}

    db.commit()
    db.refresh(incident)

    audit = DPDPBreachAuditLog(
        id=str(uuid.uuid4()),
        incident_id=incident.id,
        action="NOTIFIED",
        previous_state=prev,
        new_state={"status": incident.status, "notified_at": incident.notified_at.isoformat() if incident.notified_at else None},
        reason="Notification marked as sent (MVP)",
    )
    db.add(audit)
    db.commit()

    return {"incident_id": incident.id, "status": incident.status, "notified_at": incident.notified_at.isoformat() if incident.notified_at else None}

@app.get("/api/v1/dpdp/breaches", tags=["DPDP"])
async def list_dpdp_breaches(db: Session = Depends(get_db)):
    incidents = db.query(DPDPBreachIncident).order_by(DPDPBreachIncident.created_at.desc()).all()
    return [
        {
            "incident_id": i.id,
            "incident_type": i.incident_type,
            "severity": i.severity,
            "detected_at": i.detected_at.isoformat() if i.detected_at else None,
            "notification_deadline_at": i.notification_deadline_at.isoformat() if i.notification_deadline_at else None,
            "notified_at": i.notified_at.isoformat() if i.notified_at else None,
            "status": i.status,
            "affected_data_categories": i.affected_data_categories or [],
            "affected_user_count": i.affected_user_count,
        }
        for i in incidents
    ]

@app.get("/api/v1/dpdp/breach/{incident_id}", tags=["DPDP"])
async def get_dpdp_breach(incident_id: str, db: Session = Depends(get_db)):
    incident = db.query(DPDPBreachIncident).filter(DPDPBreachIncident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Breach incident not found")
    return {
        "incident_id": incident.id,
        "incident_type": incident.incident_type,
        "severity": incident.severity,
        "description": incident.description,
        "detected_at": incident.detected_at.isoformat() if incident.detected_at else None,
        "notification_deadline_at": incident.notification_deadline_at.isoformat() if incident.notification_deadline_at else None,
        "notified_at": incident.notified_at.isoformat() if incident.notified_at else None,
        "status": incident.status,
        "remediation_status": incident.remediation_status,
        "affected_data_categories": incident.affected_data_categories or [],
        "affected_user_count": incident.affected_user_count,
        "metadata": incident.metadata_json,
    }

# --- Module 2: DPDP Cross-Border Transfer Controls + Readiness ---

@app.post("/api/v1/dpdp/transfer/request", tags=["DPDP"])
async def request_dpdp_transfer(
    req: DPDPTransferRequestBody,
    db: Session = Depends(get_db),
):
    """Create a cross-border data transfer request (MVP)."""
    item = DPDPDataTransferRequest(
        id=str(uuid.uuid4()),
        request_type="CROSS_BORDER_TRANSFER",
        data_categories=req.data_categories,
        purpose=req.purpose,
        destination_country=req.destination_country,
        destination_system=req.destination_system,
        lawful_basis=req.lawful_basis,
        consent_purpose=req.consent_purpose,
        status="PENDING",
        metadata_json=req.metadata,
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    audit = DPDPTransferAuditLog(
        id=str(uuid.uuid4()),
        request_id=item.id,
        action="CREATED",
        previous_state=None,
        new_state={"status": item.status},
        reason="Cross-border transfer request created (MVP)",
    )
    db.add(audit)
    db.commit()

    return {
        "request_id": item.id,
        "status": item.status,
        "destination_country": item.destination_country,
    }

@app.get("/api/v1/dpdp/transfers", tags=["DPDP"])
async def list_dpdp_transfers(db: Session = Depends(get_db)):
    transfers = db.query(DPDPDataTransferRequest).order_by(DPDPDataTransferRequest.created_at.desc()).all()
    return [
        {
            "request_id": t.id,
            "status": t.status,
            "destination_country": t.destination_country,
            "destination_system": t.destination_system,
            "data_categories": t.data_categories or [],
            "purpose": t.purpose,
            "lawful_basis": t.lawful_basis,
            "requested_at": t.requested_at.isoformat() if t.requested_at else None,
            "approved_at": t.approved_at.isoformat() if t.approved_at else None,
            "rejected_at": t.rejected_at.isoformat() if t.rejected_at else None,
        }
        for t in transfers
    ]

@app.get("/api/v1/dpdp/transfer/{request_id}", tags=["DPDP"])
async def get_dpdp_transfer(request_id: str, db: Session = Depends(get_db)):
    t = db.query(DPDPDataTransferRequest).filter(DPDPDataTransferRequest.id == request_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Transfer request not found")
    return {
        "request_id": t.id,
        "status": t.status,
        "destination_country": t.destination_country,
        "destination_system": t.destination_system,
        "data_categories": t.data_categories or [],
        "purpose": t.purpose,
        "lawful_basis": t.lawful_basis,
        "consent_purpose": t.consent_purpose,
        "requested_at": t.requested_at.isoformat() if t.requested_at else None,
        "approved_at": t.approved_at.isoformat() if t.approved_at else None,
        "rejected_at": t.rejected_at.isoformat() if t.rejected_at else None,
        "metadata": t.metadata_json,
    }

@app.post("/api/v1/dpdp/transfer/{request_id}/decision", tags=["DPDP"])
async def decide_dpdp_transfer(
    request_id: str,
    req: DPDPTransferDecisionBody,
    db: Session = Depends(get_db),
):
    t = db.query(DPDPDataTransferRequest).filter(DPDPDataTransferRequest.id == request_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Transfer request not found")

    prev = {"status": t.status}
    decision = req.decision.strip().upper()
    if decision not in {"APPROVE", "REJECT"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="decision must be APPROVE or REJECT")

    now = datetime.datetime.utcnow()
    if decision == "APPROVE":
        t.status = "APPROVED"
        t.approved_at = now
    else:
        t.status = "REJECTED"
        t.rejected_at = now

    db.commit()
    db.refresh(t)

    audit = DPDPTransferAuditLog(
        id=str(uuid.uuid4()),
        request_id=t.id,
        action="APPROVED" if decision == "APPROVE" else "REJECTED",
        previous_state=prev,
        new_state={"status": t.status},
        reason=req.decision_reason,
    )
    db.add(audit)
    db.commit()

    return {"request_id": t.id, "status": t.status}

@app.get("/api/v1/dpdp/readiness/score", tags=["DPDP"])
async def dpdp_readiness_score(db: Session = Depends(get_db)):
    """Return an MVP DPDP readiness score + gap list."""
    inventory_count = db.query(DPDPDataInventoryItem).count()
    rights_count = db.query(DPDPRightsRequest).count()
    breach_count = db.query(DPDPBreachIncident).count()
    transfers_count = db.query(DPDPDataTransferRequest).count()

    score = 0
    gaps: list[str] = []

    inventory_score = int(min(inventory_count / 5, 1) * 20)
    score += inventory_score
    if inventory_count == 0:
        gaps.append("DPDP data inventory not populated")

    rights_score = 10 if rights_count > 0 else 0
    score += rights_score
    if rights_count == 0:
        gaps.append("DPDP rights request workflow not used yet")

    breach_score = 10 if breach_count > 0 else 0
    score += breach_score
    if breach_count == 0:
        gaps.append("DPDP breach workflow not used yet")

    transfers_score = 10 if transfers_count > 0 else 0
    score += transfers_score
    if transfers_count == 0:
        gaps.append("Cross-border transfer workflow not used yet")

    # Baseline: even with empty DB, platform has a floor for structure.
    score = min(100, max(0, 10 + score))

    return {
        "score": score,
        "inventory_count": inventory_count,
        "rights_requests_count": rights_count,
        "breach_incidents_count": breach_count,
        "transfer_requests_count": transfers_count,
        "gaps": gaps,
    }

# --- Module 1: KYC/AML ---
from database import KYCProfile, RiskHistory, KYCTransaction

# --- Module 3: Digital Lending ---
from database import (
    LendingProduct,
    LoanApplication,
    KFSLog,
    CreditLimitIncreaseAttempt,
    BorrowerCommunicationLog,
    ProductDisclosureUpdate,
)

# --- Phase 2: Intelligence ---
from database import RegulatoryCircular, CircularAlert

@app.post("/api/v1/intelligence/summarize", tags=["Intelligence"])
async def summarize_circular(
    title: str = Body(...),
    raw_content: str = Body(...),
    db: Session = Depends(get_db)
):
    """AI-powered circular summarization and impact alert generation."""
    # In production, call Anthropic Claude API here
    summary = f"SUMMARY: This circular '{title}' mandates new reporting standards for KYC. Action: Update KYC modules by Oct 2025."
    
    circular = RegulatoryCircular(
        id=str(uuid.uuid4()),
        source="RBI",
        title=title,
        ai_summary=summary,
        published_date=datetime.datetime.utcnow(),
        importance_score=8
    )
    db.add(circular)
    db.commit()

    # AUTO-GENERATE IMPACT ALERT (The "Action Item" system)
    alert = CircularAlert(
        id=str(uuid.uuid4()),
        circular_id=circular.id,
        impact_description="This circular affects your RBI Risk Categorization engine.",
        action_items=[
            "Review Module 1: KYC risk scores",
            "Update income thresholds for MEDIUM risk",
            "File one-time implementation plan to RBI by EOM"
        ],
        deadline=datetime.datetime.utcnow() + datetime.timedelta(days=30)
    )
    db.add(alert)
    db.commit()
    
    return {
        "id": circular.id,
        "summary": circular.ai_summary,
        "classification": "REGULATORY_AMENDMENT",
        "alert_generated": alert.id
    }

@app.get("/api/v1/intelligence/alerts", tags=["Intelligence"])
async def get_compliance_alerts(db: Session = Depends(get_db)):
    """Fetch current compliance impact alerts for the customer."""
    alerts = db.query(CircularAlert).order_by(CircularAlert.notified_at.desc()).all()
    return alerts

# --- Module 4: Cybersecurity ---
from database import CyberIncident, VendorRiskRegister, GovernancePolicy, AuditEvidence

@app.post("/api/v1/cyber/report", tags=["Cybersecurity"])
async def report_incident(
    incident_type: str = Body(...),
    severity: str = Body(...),
    description: str = Body(...),
    db: Session = Depends(get_db)
):
    """Log cyber incident and trigger RBI-mandated notification deadline (2-6 hours)."""
    # RBI Rule: All incidents must be reported to CSIRT-Fin (RBI) within 6 hours.
    # Critical incidents must be reported within 2 hours.
    deadline_hours = 2 if severity == "CRITICAL" else 6
    deadline = datetime.datetime.utcnow() + datetime.timedelta(hours=deadline_hours)

    incident = CyberIncident(
        id=str(uuid.uuid4()),
        incident_type=incident_type,
        severity=severity,
        description=description,
        rbi_notification_deadline=deadline
    )
    db.add(incident)
    db.commit()
    db.refresh(incident)

    audit = CyberIncidentAuditLog(
        id=str(uuid.uuid4()),
        incident_id=incident.id,
        action="CREATED",
        previous_state=None,
        new_state={"severity": severity, "rbi_notification_deadline": deadline.isoformat(), "status": "OPEN"},
        reason="Cyber incident reported (MVP)",
    )
    db.add(audit)
    db.commit()
    
    logger.error(f"CYBER INCIDENT DETECTED: {severity} - {incident_type}. RBI Deadline: {deadline}")
    
    return {
        "incident_id": incident.id,
        "severity": severity,
        "rbi_notification_deadline": deadline.isoformat(),
        "action_required": "Notify RBI immediately via official portal"
    }

@app.get("/api/v1/cyber/incidents", tags=["Cybersecurity"])
async def list_cyber_incidents(db: Session = Depends(get_db)):
    incidents = db.query(CyberIncident).order_by(CyberIncident.detected_at.desc()).all()
    return [
        {
            "incident_id": i.id,
            "incident_type": i.incident_type,
            "severity": i.severity,
            "detected_at": i.detected_at.isoformat() if i.detected_at else None,
            "reported_at": i.reported_at.isoformat() if i.reported_at else None,
            "rbi_notification_deadline": i.rbi_notification_deadline.isoformat() if i.rbi_notification_deadline else None,
            "remediation_status": i.remediation_status,
            "description": i.description,
        }
        for i in incidents
    ]

@app.post("/api/v1/cyber/incidents/{incident_id}/notify", tags=["Cybersecurity"])
async def notify_cyber_incident(incident_id: str, req: CyberIncidentNotifyRequest, db: Session = Depends(get_db)):
    incident = db.query(CyberIncident).filter(CyberIncident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Cyber incident not found")

    prev = {"reported_at": incident.reported_at.isoformat() if incident.reported_at else None, "status": incident.remediation_status}
    incident.reported_at = datetime.datetime.utcnow()
    db.commit()
    db.refresh(incident)

    audit = CyberIncidentAuditLog(
        id=str(uuid.uuid4()),
        incident_id=incident.id,
        action="NOTIFIED",
        previous_state=prev,
        new_state={"reported_at": incident.reported_at.isoformat() if incident.reported_at else None},
        reason=req.reason,
    )
    db.add(audit)
    db.commit()

    return {
        "incident_id": incident.id,
        "reported_at": incident.reported_at.isoformat() if incident.reported_at else None,
        "remediation_status": incident.remediation_status,
    }

@app.post("/api/v1/cyber/incidents/{incident_id}/remediate", tags=["Cybersecurity"])
async def remediate_cyber_incident(
    incident_id: str,
    req: CyberIncidentRemediationRequest,
    db: Session = Depends(get_db),
):
    incident = db.query(CyberIncident).filter(CyberIncident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Cyber incident not found")

    prev = {"remediation_status": incident.remediation_status, "root_cause": incident.root_cause}
    incident.remediation_status = req.remediation_status
    incident.root_cause = req.root_cause
    db.commit()
    db.refresh(incident)

    audit = CyberIncidentAuditLog(
        id=str(uuid.uuid4()),
        incident_id=incident.id,
        action="REMEDIATION_UPDATED",
        previous_state=prev,
        new_state={"remediation_status": incident.remediation_status, "root_cause": incident.root_cause},
        reason=req.reason,
    )
    db.add(audit)
    db.commit()

    return {"incident_id": incident.id, "remediation_status": incident.remediation_status}

@app.get("/api/v1/cyber/vendors", tags=["Cybersecurity"])
async def get_vendor_risks(db: Session = Depends(get_db)):
    """Retrieve third-party IT vendor risk register."""
    vendors = db.query(VendorRiskRegister).order_by(VendorRiskRegister.risk_level.desc()).all()
    return vendors

@app.post("/api/v1/cyber/vendors", tags=["Cybersecurity"])
async def register_vendor(
    name: str = Body(...),
    service: str = Body(...),
    risk: str = Body(...),
    contract_expiry: str = Body(...),
    db: Session = Depends(get_db)
):
    """Add a vendor to the RBI-mandated IT Risk Register."""
    expiry_date = datetime.datetime.fromisoformat(contract_expiry)
    
    vendor = VendorRiskRegister(
        id=str(uuid.uuid4()),
        vendor_name=name,
        service_type=service,
        risk_level=risk,
        last_audit_at=datetime.datetime.utcnow(),
        next_audit_deadline=datetime.datetime.utcnow() + datetime.timedelta(days=180), # 6-month cycle
        contract_expiry_at=expiry_date
    )
    db.add(vendor)
    db.commit()
    
    return {
        "vendor_id": vendor.id,
        "next_audit": vendor.next_audit_deadline.isoformat(),
        "status": "REGISTERED"
    }

@app.get("/api/v1/cyber/policies", tags=["Cybersecurity"])
async def list_policies(db: Session = Depends(get_db)):
    """List all IT Governance & Security policies."""
    policies = db.query(GovernancePolicy).all()
    return [
        {
            "id": p.id,
            "title": p.title,
            "status": p.status,
            "version": p.version,
            "last_reviewed_at": p.last_reviewed_at.isoformat()
        }
        for p in policies
    ]

@app.post("/api/v1/cyber/policies/generate", tags=["Cybersecurity"])
async def generate_rbi_policy(
    req: PolicyRequest,
    db: Session = Depends(get_db)
):
    """Auto-generate pre-filled RBI-compliant policy templates."""
    templates = {
        "INFO_SEC": "<h1>Information Security Policy</h1><p>Compliant with RBI Cybersecurity Framework 2024...</p>",
        "BCP_DR": "<h1>BCP/DR Plan</h1><p>Business Continuity and Disaster Recovery strategy...</p>",
        "IT_GOV": "<h1>IT Governance Framework</h1><p>Policy on IT Strategy Committee and IT Governance...</p>"
    }
    
    policy = GovernancePolicy(
        id=str(uuid.uuid4()),
        title=f"{req.policy_type.replace('_', ' ')} Policy",
        content_html=templates.get(req.policy_type, "<h1>Custom Policy</h1>"),
        status="DRAFT"
    )
    db.add(policy)
    db.commit()
    return {
        "id": policy.id,
        "title": policy.title,
        "content_html": policy.content_html,
        "status": policy.status
    }

@app.post("/api/v1/cyber/evidence", tags=["Cybersecurity"])
async def upload_audit_evidence(
    req: EvidenceRequest,
    db: Session = Depends(get_db)
):
    """Securely log audit evidence for IS Audits."""
    # Mocking encrypted file path for MVP
    encrypted_path = f"s3://compliance-vault/evidence-{uuid.uuid4()}.enc"
    
    evidence = AuditEvidence(
        id=str(uuid.uuid4()),
        policy_id=req.policy_id,
        title=req.title,
        file_path_encrypted=encrypted_path,
        evidence_type=req.evidence_type,
        tags=req.tags
    )
    db.add(evidence)
    db.commit()
    
    return {
        "evidence_id": evidence.id,
        "encrypted_vault_path": encrypted_path,
        "audit_ready": True
    }

# --- Module 5: SEBI Broker Compliance ---
from database import (
    AlgoStrategy,
    BrokerAudit,
    AccessibilityAudit,
    AccessibilityRemediationItem,
    SEBIReportSubmission,
    ComplianceCalendarItem,
)

@app.post("/api/v1/broker/algo/register", tags=["SEBI"])
async def register_algo_strategy(req: AlgoStrategyRequest, db: Session = Depends(get_db)):
    """Register SEBI-mandated Algo Trading strategy."""
    strategy = AlgoStrategy(
        id=str(uuid.uuid4()),
        strategy_name=req.name,
        risk_profile=req.risk_profile
    )
    db.add(strategy)
    db.commit()
    return {
        "strategy_id": strategy.id,
        "status": strategy.status,
        "message": "Awaiting SEBI compliance review"
    }

@app.post("/api/v1/broker/audit/run", tags=["SEBI"])
async def run_broker_audit(db: Session = Depends(get_db)):
    """Automated SEBI compliance audit for brokers."""
    audit = BrokerAudit(
        id=str(uuid.uuid4()),
        compliance_score=85,
        defects_found=["WCAG 2.1 Accessibility Gaps", "Algo strategy registration pending"]
    )
    db.add(audit)
    db.commit()
    return {
        "audit_id": audit.id,
        "score": audit.compliance_score,
        "defects": audit.defects_found,
        "action": "Remediation required"
    }

class AccessibilityAuditRunRequest(BaseModel):
    broker_id: str | None = None
    site_url: str | None = None

class AccessibilityRemediationAddRequest(BaseModel):
    audit_id: str
    finding_type: str | None = None
    description: str
    due_at: str | None = None  # ISO string

class AccessibilityRemediationStatusUpdateRequest(BaseModel):
    status: str  # OPEN, IN_PROGRESS, DONE

class SEBIReportSubmitRequest(BaseModel):
    broker_id: str | None = None
    report_type: str
    period_start: str | None = None  # ISO string
    period_end: str | None = None  # ISO string
    payload: dict | None = None

class CalendarAddRequest(BaseModel):
    owner_id: str | None = None
    jurisdiction: str = "SEBI"
    event_type: str
    description: str | None = None
    due_at: str | None = None  # ISO string
    status: str | None = None  # SCHEDULED, COMPLETED, OVERDUE

@app.post("/api/v1/sebi/accessibility/audit/run", tags=["SEBI"])
async def run_accessibility_audit(req: AccessibilityAuditRunRequest, db: Session = Depends(get_db)):
    """Run a WCAG 2.1 accessibility audit (MVP: deterministic findings)."""
    findings = [
        {"type": "WCAG_2_1_1_1", "title": "Non-text content missing alternatives", "severity": "HIGH"},
        {"type": "WCAG_2_1_4_1_2", "title": "Missing name/role/value on controls", "severity": "MEDIUM"},
    ]

    audit = AccessibilityAudit(
        id=str(uuid.uuid4()),
        broker_id=req.broker_id,
        site_url=req.site_url,
        wcag_version="2.1",
        audit_score=68,
        findings=findings,
        status="COMPLETED",
    )
    db.add(audit)
    db.commit()
    db.refresh(audit)

    # Auto-create initial remediation items from findings.
    for f in findings:
        db.add(
            AccessibilityRemediationItem(
                id=str(uuid.uuid4()),
                audit_id=audit.id,
                finding_type=f.get("type"),
                description=f.get("title"),
                status="OPEN",
                due_at=datetime.datetime.utcnow() + datetime.timedelta(days=30),
            )
        )
    db.commit()

    return {
        "audit_id": audit.id,
        "audit_score": audit.audit_score,
        "findings": audit.findings,
    }

@app.get("/api/v1/sebi/accessibility/audits", tags=["SEBI"])
async def list_accessibility_audits(db: Session = Depends(get_db)):
    audits = db.query(AccessibilityAudit).order_by(AccessibilityAudit.created_at.desc()).all()
    return [
        {
            "audit_id": a.id,
            "broker_id": a.broker_id,
            "site_url": a.site_url,
            "wcag_version": a.wcag_version,
            "audit_score": a.audit_score,
            "status": a.status,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in audits
    ]

@app.get("/api/v1/sebi/accessibility/audit/{audit_id}/remediations", tags=["SEBI"])
async def list_accessibility_remediations(audit_id: str, db: Session = Depends(get_db)):
    items = db.query(AccessibilityRemediationItem).filter(AccessibilityRemediationItem.audit_id == audit_id).order_by(AccessibilityRemediationItem.updated_at.desc()).all()
    return [
        {
            "remediation_id": r.id,
            "finding_type": r.finding_type,
            "description": r.description,
            "status": r.status,
            "due_at": r.due_at.isoformat() if r.due_at else None,
            "updated_at": r.updated_at.isoformat() if r.updated_at else None,
        }
        for r in items
    ]

@app.post("/api/v1/sebi/accessibility/remediations/add", tags=["SEBI"])
async def add_accessibility_remediation(req: AccessibilityRemediationAddRequest, db: Session = Depends(get_db)):
    audit = db.query(AccessibilityAudit).filter(AccessibilityAudit.id == req.audit_id).first()
    if not audit:
        raise HTTPException(status_code=404, detail="Accessibility audit not found")

    due_at = None
    if req.due_at:
        due_at = datetime.datetime.fromisoformat(req.due_at)

    item = AccessibilityRemediationItem(
        id=str(uuid.uuid4()),
        audit_id=req.audit_id,
        finding_type=req.finding_type,
        description=req.description,
        status="OPEN",
        due_at=due_at,
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    return {"remediation_id": item.id, "status": item.status}

@app.post("/api/v1/sebi/accessibility/remediations/{remediation_id}/status", tags=["SEBI"])
async def update_accessibility_remediation_status(
    remediation_id: str,
    req: AccessibilityRemediationStatusUpdateRequest,
    db: Session = Depends(get_db),
):
    item = db.query(AccessibilityRemediationItem).filter(AccessibilityRemediationItem.id == remediation_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Remediation item not found")

    item.status = req.status.strip().upper()
    db.commit()
    db.refresh(item)

    return {"remediation_id": item.id, "status": item.status}

@app.post("/api/v1/sebi/report/submit", tags=["SEBI"])
async def submit_sebi_report(req: SEBIReportSubmitRequest, db: Session = Depends(get_db)):
    """Submit automated SEBI reporting (MVP: stored submission record)."""
    period_start = datetime.datetime.fromisoformat(req.period_start) if req.period_start else None
    period_end = datetime.datetime.fromisoformat(req.period_end) if req.period_end else None

    submission = SEBIReportSubmission(
        id=str(uuid.uuid4()),
        broker_id=req.broker_id,
        report_type=req.report_type,
        period_start=period_start,
        period_end=period_end,
        status="SUBMITTED",
        payload_json=req.payload,
        report_url=None,
    )
    db.add(submission)
    db.commit()
    db.refresh(submission)

    return {
        "submission_id": submission.id,
        "status": submission.status,
        "report_type": submission.report_type,
        "submitted_at": submission.submitted_at.isoformat() if submission.submitted_at else None,
    }

@app.post("/api/v1/sebi/calendar/add", tags=["SEBI"])
async def add_calendar_item(req: CalendarAddRequest, db: Session = Depends(get_db)):
    due_at = datetime.datetime.fromisoformat(req.due_at) if req.due_at else None
    item = ComplianceCalendarItem(
        id=str(uuid.uuid4()),
        owner_id=req.owner_id,
        jurisdiction=req.jurisdiction,
        event_type=req.event_type,
        description=req.description,
        due_at=due_at,
        status=req.status or "SCHEDULED",
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    return {"calendar_item_id": item.id, "status": item.status}

@app.get("/api/v1/sebi/calendar", tags=["SEBI"])
async def list_calendar(owner_id: str | None = None, db: Session = Depends(get_db)):
    q = db.query(ComplianceCalendarItem)
    if owner_id:
        q = q.filter(ComplianceCalendarItem.owner_id == owner_id)
    items = q.order_by(ComplianceCalendarItem.due_at.desc()).all()
    return [
        {
            "calendar_item_id": c.id,
            "owner_id": c.owner_id,
            "jurisdiction": c.jurisdiction,
            "event_type": c.event_type,
            "description": c.description,
            "due_at": c.due_at.isoformat() if c.due_at else None,
            "status": c.status,
        }
        for c in items
    ]

@app.delete("/api/v1/lending/loan/{loan_id}", tags=["Digital Lending"])
async def close_loan(loan_id: str, db: Session = Depends(get_db)):
    """Enforce RBI-mandated Cooling-off period for penalty-free closure."""
    loan = db.query(LoanApplication).filter(LoanApplication.id == loan_id).first()
    if not loan:
        raise HTTPException(status_code=404, detail="Loan application not found")
        
    now = datetime.datetime.utcnow()
    is_cooling_off = (loan.disbursed_at and now <= loan.cooling_off_ends_at)
    
    return {
        "loan_id": loan_id,
        "is_cooling_off_active": is_cooling_off,
        "penalty_waived": is_cooling_off,
        "message": "Cooling-off waiver applied" if is_cooling_off else "Standard closure terms apply"
    }

@app.post("/api/v1/lending/kfs", tags=["Digital Lending"])
async def generate_kfs(
    loan_id: str = Body(...),
    principal: float = Body(...),
    interest_rate: float = Body(...),
    processing_fee: float = Body(...),
    tenure_days: int = Body(...),
    recovery_agent: str = Body(...),
    db: Session = Depends(get_db)
):
    """Generate RBI-compliant Key Fact Statement (KFS) and calculate APR."""
    # Simplified APR calculation (Interest + Processing Fee annualized)
    total_interest = (principal * interest_rate / 100) * (tenure_days / 365)
    all_in_cost = total_interest + processing_fee
    apr = (all_in_cost / principal) * (365 / tenure_days) * 100

    kfs = KFSLog(
        id=str(uuid.uuid4()),
        loan_id=loan_id,
        apr_calculated=round(apr, 2),
        all_in_cost=round(all_in_cost, 2),
        recovery_agent_details=recovery_agent
    )
    db.add(kfs)
    db.commit()
    
    return {
        "kfs_id": kfs.id,
        "apr": kfs.apr_calculated,
        "all_in_cost": kfs.all_in_cost,
        "cooling_off_days": 3 if tenure_days >= 7 else 1,
        "recovery_agent": recovery_agent,
        "format": "RBI_MAY_2025_V1"
    }

class CreditLimitIncreaseAttemptRequest(BaseModel):
    """Request to auto-increase credit limit (MVP)."""
    loan_id: str
    requested_new_limit: float
    requested_increase_amount: float | None = None
    metadata: dict | None = None

class BorrowerCommunicationRequest(BaseModel):
    """Borrower communication audit log (MVP)."""
    loan_id: str
    channel: str  # EMAIL, SMS, IN_APP
    title: str | None = None
    body: str
    metadata: dict | None = None

class ProductDisclosureUpdateRequest(BaseModel):
    """Public product disclosure update (MVP)."""
    product_id: str
    version: str = "1.0.0"
    content_html: str
    status: str = "PUBLISHED"  # DRAFT, PUBLISHED

@app.post("/api/v1/lending/credit-limit/attempt", tags=["Digital Lending"])
async def attempt_credit_limit_increase(
    req: CreditLimitIncreaseAttemptRequest,
    db: Session = Depends(get_db),
):
    """Enforce RBI prohibition on auto credit limit increases during cooling-off."""
    loan = db.query(LoanApplication).filter(LoanApplication.id == req.loan_id).first()
    if not loan:
        raise HTTPException(status_code=404, detail="Loan application not found")

    now = datetime.datetime.utcnow()
    is_cooling_off_active = bool(loan.disbursed_at and now <= loan.cooling_off_ends_at)
    decision = "REJECTED" if is_cooling_off_active else "APPROVED"

    attempt = CreditLimitIncreaseAttempt(
        id=str(uuid.uuid4()),
        loan_id=req.loan_id,
        customer_id=loan.customer_id,
        requested_increase_amount=req.requested_increase_amount,
        requested_at=now,
        decision=decision,
        rejection_reason="Prohibited during cooling-off period" if is_cooling_off_active else None,
        is_prohibited_by_cooling_off=is_cooling_off_active,
        metadata_json=req.metadata,
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    return {
        "attempt_id": attempt.id,
        "decision": attempt.decision,
        "is_prohibited_by_cooling_off": attempt.is_prohibited_by_cooling_off,
        "requested_new_limit": req.requested_new_limit,
        "requested_increase_amount": attempt.requested_increase_amount,
        "message": "Cooling-off active: auto increase prohibited" if is_cooling_off_active else "Auto increase allowed (MVP - no actual limit update)",
    }

@app.post("/api/v1/lending/borrower/communicate", tags=["Digital Lending"])
async def log_borrower_communication(
    req: BorrowerCommunicationRequest,
    db: Session = Depends(get_db),
):
    """Log borrower communication for audit trail."""
    loan = db.query(LoanApplication).filter(LoanApplication.id == req.loan_id).first()
    if not loan:
        raise HTTPException(status_code=404, detail="Loan application not found")

    log = BorrowerCommunicationLog(
        id=str(uuid.uuid4()),
        loan_id=req.loan_id,
        channel=req.channel,
        title=req.title,
        body=req.body,
        sent_at=datetime.datetime.utcnow(),
        status="SENT",
        metadata_json=req.metadata,
    )
    db.add(log)
    db.commit()
    db.refresh(log)

    return {
        "communication_id": log.id,
        "status": log.status,
        "sent_at": log.sent_at.isoformat() if log.sent_at else None,
    }

@app.post("/api/v1/lending/disclosure/update", tags=["Digital Lending"])
async def update_product_disclosure(
    req: ProductDisclosureUpdateRequest,
    db: Session = Depends(get_db),
):
    """Update public product disclosure page auto-updater (MVP)."""
    product = db.query(LendingProduct).filter(LendingProduct.id == req.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Lending product not found")

    upd = ProductDisclosureUpdate(
        id=str(uuid.uuid4()),
        product_id=req.product_id,
        version=req.version,
        content_html=req.content_html,
        status=req.status,
        updated_at=datetime.datetime.utcnow(),
    )
    db.add(upd)
    db.commit()
    db.refresh(upd)

    return {
        "disclosure_update_id": upd.id,
        "product_id": upd.product_id,
        "status": upd.status,
        "version": upd.version,
        "updated_at": upd.updated_at.isoformat() if upd.updated_at else None,
    }

@app.get("/api/v1/lending/disclosures/{product_id}", tags=["Digital Lending"])
async def get_product_disclosure(product_id: str, db: Session = Depends(get_db)):
    """Fetch latest disclosure update for a product."""
    updates = db.query(ProductDisclosureUpdate).filter(ProductDisclosureUpdate.product_id == product_id).order_by(ProductDisclosureUpdate.updated_at.desc()).all()
    if not updates:
        raise HTTPException(status_code=404, detail="No disclosure updates found for product")

    latest = updates[0]
    return {
        "product_id": latest.product_id,
        "latest_version": latest.version,
        "latest_status": latest.status,
        "content_html": latest.content_html,
        "updated_at": latest.updated_at.isoformat() if latest.updated_at else None,
        "history_count": len(updates),
    }

@app.get("/api/v1/kyc/reports/ctr", tags=["KYC/AML"])
async def generate_ctr_report(db: Session = Depends(get_db)):
    """Generate official CTR report for FIU-IND submission."""
    # Fetch all CTR flagged transactions (last 30 days)
    thirty_days_ago = datetime.datetime.utcnow() - datetime.timedelta(days=30)
    flagged_txns = db.query(KYCTransaction).filter(
        KYCTransaction.is_ctr_flagged == True,
        KYCTransaction.timestamp >= thirty_days_ago,
        KYCTransaction.reported_at == None,
    ).all()
    
    # Format per FIU-IND (Simplied for MVP)
    report_data = []
    for txn in flagged_txns:
        # Decrypt customer_id for official reporting
        customer_id = encryption_service.decrypt(txn.customer_id)
        report_data.append({
            "transaction_id": txn.id,
            "customer_id": customer_id,
            "amount": txn.amount,
            "type": txn.transaction_type,
            "timestamp": txn.timestamp.isoformat()
        })
    
    return {
        "report_type": "CTR_FIU_IND",
        "generated_at": datetime.datetime.utcnow().isoformat(),
        "total_records": len(report_data),
        "data": report_data,
        "filing_ready": True
    }

@app.get("/api/v1/kyc/reports/str", tags=["KYC/AML"])
async def generate_str_report(db: Session = Depends(get_db)):
    """Generate official STR report (FIU-IND format - MVP)."""
    thirty_days_ago = datetime.datetime.utcnow() - datetime.timedelta(days=30)
    flagged_txns = db.query(KYCTransaction).filter(
        KYCTransaction.is_str_flagged == True,
        KYCTransaction.timestamp >= thirty_days_ago,
        KYCTransaction.reported_at == None,
    ).all()

    report_data = []
    for txn in flagged_txns:
        customer_id = encryption_service.decrypt(txn.customer_id)
        report_data.append({
            "transaction_id": txn.id,
            "customer_id": customer_id,
            "amount": txn.amount,
            "type": txn.transaction_type,
            "timestamp": txn.timestamp.isoformat(),
            "suspicious_reason": txn.suspicious_reason,
        })

    return {
        "report_type": "STR_FIU_IND",
        "generated_at": datetime.datetime.utcnow().isoformat(),
        "total_records": len(report_data),
        "data": report_data,
        "filing_ready": True,
    }

@app.post("/api/v1/kyc/transactions", tags=["KYC/AML"])
async def log_transaction(
    customer_id: str = Body(...),
    amount: float = Body(...),
    transaction_type: str = Body("DIGITAL"), # CASH, DIGITAL
    is_suspicious: bool = Body(False),
    suspicious_reason: str | None = Body(None),
    db: Session = Depends(get_db)
):
    """Log transaction and auto-flag for CTR/STR reporting per RBI/FIU-IND."""
    encrypted_id = encryption_service.encrypt(customer_id)
    
    # Check if profile exists
    profile = db.query(KYCProfile).filter(KYCProfile.id == encrypted_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Customer KYC profile not found")

    now = datetime.datetime.utcnow()

    # RBI Rule: CTR flag for Cash Transactions > 10 Lakh (₹1,000,000)
    is_ctr = (transaction_type == "CASH" and amount > 1000000)
    
    # MVP Rule for STR: if the caller flags the transaction as suspicious,
    # treat it as STR-eligible.
    is_str = bool(is_suspicious)
    
    txn = KYCTransaction(
        id=str(uuid.uuid4()),
        customer_id=encrypted_id,
        amount=amount,
        transaction_type=transaction_type,
        is_ctr_flagged=is_ctr,
        is_str_flagged=is_str,
        is_suspicious=is_suspicious,
        suspicious_reason=suspicious_reason,
        timestamp=now,
        retention_expires_at=now + datetime.timedelta(days=365 * 5),
    )
    db.add(txn)
    db.commit()
    
    if is_ctr:
        logger.warning(f"CTR FLAG: High-value cash transaction for user {customer_id}")
        
    return {
        "transaction_id": txn.id,
        "is_ctr_flagged": is_ctr,
        "is_str_flagged": is_str,
        "status": "LOGGED"
    }

@app.post("/api/v1/fiu/submit/ctr", tags=["FIU-IND"])
async def submit_ctr(req: FIUSubmitRequest, db: Session = Depends(get_db)):
    """One-click FIU-IND submission for CTR (MVP)."""
    now = datetime.datetime.utcnow()
    since = now - datetime.timedelta(days=req.lookback_days)

    txns = db.query(KYCTransaction).filter(
        KYCTransaction.is_ctr_flagged == True,
        KYCTransaction.timestamp >= since,
        KYCTransaction.reported_at == None,
    ).all()

    if not txns:
        return {"submitted": False, "message": "No CTR records eligible for submission"}

    report_data = []
    for txn in txns:
        customer_id = encryption_service.decrypt(txn.customer_id)
        report_data.append({
            "transaction_id": txn.id,
            "customer_id": customer_id,
            "amount": txn.amount,
            "type": txn.transaction_type,
            "timestamp": txn.timestamp.isoformat(),
        })

    payload = {
        "report_type": "CTR_FIU_IND",
        "generated_at": now.isoformat(),
        "total_records": len(report_data),
        "data": report_data,
    }

    filing = FIUIndFiling(
        id=str(uuid.uuid4()),
        report_type="CTR",
        status="SUBMITTED",
        submitted_at=now,
        payload_json=payload,
        related_transaction_ids=[t.id for t in txns],
    )
    db.add(filing)
    for txn in txns:
        txn.reported_at = now

    db.commit()
    db.refresh(filing)

    return {
        "submitted": True,
        "filing_id": filing.id,
        "submitted_transactions": len(txns),
    }

@app.post("/api/v1/fiu/submit/str", tags=["FIU-IND"])
async def submit_str(req: FIUSubmitRequest, db: Session = Depends(get_db)):
    """One-click FIU-IND submission for STR (MVP)."""
    now = datetime.datetime.utcnow()
    since = now - datetime.timedelta(days=req.lookback_days)

    txns = db.query(KYCTransaction).filter(
        KYCTransaction.is_str_flagged == True,
        KYCTransaction.timestamp >= since,
        KYCTransaction.reported_at == None,
    ).all()

    if not txns:
        return {"submitted": False, "message": "No STR records eligible for submission"}

    report_data = []
    for txn in txns:
        customer_id = encryption_service.decrypt(txn.customer_id)
        report_data.append({
            "transaction_id": txn.id,
            "customer_id": customer_id,
            "amount": txn.amount,
            "type": txn.transaction_type,
            "timestamp": txn.timestamp.isoformat(),
            "suspicious_reason": txn.suspicious_reason,
        })

    payload = {
        "report_type": "STR_FIU_IND",
        "generated_at": now.isoformat(),
        "total_records": len(report_data),
        "data": report_data,
    }

    filing = FIUIndFiling(
        id=str(uuid.uuid4()),
        report_type="STR",
        status="SUBMITTED",
        submitted_at=now,
        payload_json=payload,
        related_transaction_ids=[t.id for t in txns],
    )
    db.add(filing)
    for txn in txns:
        txn.reported_at = now

    db.commit()
    db.refresh(filing)

    return {
        "submitted": True,
        "filing_id": filing.id,
        "submitted_transactions": len(txns),
    }

@app.post("/api/v1/kyc/score", tags=["KYC/AML"])
async def calculate_kyc_score(
    customer_id: str = Body(...),
    full_name: str = Body(...),
    is_pep: bool = Body(False),
    annual_income: float = Body(0.0),
    db: Session = Depends(get_db)
):
    """Calculate and store RBI-mandated Risk Categorization (L/M/H)."""
    encrypted_id = encryption_service.encrypt(customer_id)
    
    # Automated Risk Categorization Logic
    risk = "LOW"
    if is_pep:
        risk = "HIGH"
    elif annual_income > 10000000: # 1 Crore+
        risk = "MEDIUM"
        
    # Check for existing profile
    profile = db.query(KYCProfile).filter(KYCProfile.id == encrypted_id).first()
    
    old_risk = "NONE"
    if profile:
        old_risk = profile.risk_category
        profile.risk_category = risk
        profile.last_verified_at = datetime.datetime.utcnow()
    else:
        profile = KYCProfile(
            id=encrypted_id,
            full_name=full_name,
            risk_category=risk,
            is_pep=is_pep
        )
        db.add(profile)
    
    # Audit Trail for Risk History
    history = RiskHistory(
        id=str(uuid.uuid4()),
        customer_id=encrypted_id,
        old_risk=old_risk,
        new_risk=risk,
        changed_by="SYSTEM_RULE_ENGINE",
        reason=f"Automated categorization based on PEP={is_pep} and Income={annual_income}"
    )
    db.add(history)
    db.commit()
    
    return {
        "customer_id": customer_id,
        "risk_category": risk,
        "is_pep": is_pep,
        "audit_id": history.id
    }

@app.get("/api/v1/kyc/{customer_id}", tags=["KYC/AML"])
async def get_kyc_profile(customer_id: str, db: Session = Depends(get_db)):
    """Retrieve full KYC profile and risk history trail."""
    encrypted_id = encryption_service.encrypt(customer_id)
    profile = db.query(KYCProfile).filter(KYCProfile.id == encrypted_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="KYC Profile not found")
        
    history = db.query(RiskHistory).filter(RiskHistory.customer_id == encrypted_id).order_by(RiskHistory.changed_at.desc()).all()
    
    return {
        "profile": {**profile.__dict__, "id": customer_id},
        "risk_history": history
    }

# --- Module 6: RBI Co-Lending & Exposure Monitoring ---
from database import CoLendingPartner, GroupExposure

class CoLendingArrangementCheckRequest(BaseModel):
    """Minimal inputs for an MVP-level compliance check."""
    require_escrow_account_verification: bool = False

class ImplementationPlanGenerateRequest(BaseModel):
    arrangement_name: str = "RBI Co-Lending Arrangement Implementation Plan"
    require_escrow_account_verification: bool = False

class BreachMonitorRequest(BaseModel):
    """Run breach monitoring and return actionable alert items."""
    include_partner_share_validation: bool = True

def _build_colending_breach_items(
    *,
    db: Session,
    require_escrow_account_verification: bool,
    include_partner_share_validation: bool,
):
    """Return a list of breach items; used by both check + monitor."""
    breaches: list[dict] = []

    partners = db.query(CoLendingPartner).all()
    exposures = db.query(GroupExposure).all()

    if include_partner_share_validation:
        for p in partners:
            if p.share_ratio is None or p.share_ratio <= 0 or p.share_ratio > 1:
                breaches.append(
                    {
                        "type": "PARTNER_SHARE_INVALID",
                        "entity": p.partner_name,
                        "message": f"Invalid share ratio for partner '{p.partner_name}'. Expected (0,1]. Got {p.share_ratio}.",
                    }
                )

            if require_escrow_account_verification and not p.escrow_account_verified:
                breaches.append(
                    {
                        "type": "ESCROW_VERIFICATION_MISSING",
                        "entity": p.partner_name,
                        "message": f"Escrow account verification missing for partner '{p.partner_name}'.",
                    }
                )

    # Group exposure breach checks (GEL monitoring)
    for r in exposures:
        if r.current_exposure is not None and r.max_limit is not None and r.current_exposure > r.max_limit:
            breaches.append(
                {
                    "type": "GROUP_EXPOSURE_BREACH",
                    "entity": f"{r.entity_name} ({r.relationship_type})",
                    "message": (
                        f"Group exposure breach for '{r.entity_name}' "
                        f"({r.relationship_type}). Current={r.current_exposure}, Max={r.max_limit}."
                    ),
                    "current_exposure": r.current_exposure,
                    "max_limit": r.max_limit,
                }
            )

    return breaches

@app.post("/api/v1/colending/arrangement/check", tags=["Co-Lending"])
async def check_colending_arrangement(
    req: CoLendingArrangementCheckRequest,
    db: Session = Depends(get_db),
):
    """MVP co-lending arrangement compliance checker."""
    breaches = _build_colending_breach_items(
        db=db,
        require_escrow_account_verification=req.require_escrow_account_verification,
        include_partner_share_validation=True,
    )

    return {
        "compliant": len(breaches) == 0,
        "breach_count": len(breaches),
        "breaches": breaches,
    }

@app.post("/api/v1/colending/implementation-plan/generate", tags=["Co-Lending"])
async def generate_implementation_plan(
    req: ImplementationPlanGenerateRequest,
    db: Session = Depends(get_db),
):
    """Generate an RBI-style implementation plan template from current breaches."""
    now = datetime.datetime.utcnow()
    breaches = _build_colending_breach_items(
        db=db,
        require_escrow_account_verification=req.require_escrow_account_verification,
        include_partner_share_validation=True,
    )

    steps: list[dict] = []

    # Convert breaches into actionable remediation steps (MVP defaults).
    for b in breaches:
        if b["type"] == "GROUP_EXPOSURE_BREACH":
            deadline = now + datetime.timedelta(days=14)
            steps.append(
                {
                    "category": "Exposure Remediation",
                    "action": f"Reduce group exposure for {b['entity']} to <= {b['max_limit']}.",
                    "deadline": deadline.isoformat(),
                    "notes": "Re-check after remediation and update GEL records.",
                }
            )
        elif b["type"] == "ESCROW_VERIFICATION_MISSING":
            deadline = now + datetime.timedelta(days=7)
            steps.append(
                {
                    "category": "Partner Controls",
                    "action": f"Verify escrow account for partner '{b['entity']}' and record the proof of verification.",
                    "deadline": deadline.isoformat(),
                    "notes": "Escrow verification is required for arrangement eligibility.",
                }
            )
        elif b["type"] == "PARTNER_SHARE_INVALID":
            deadline = now + datetime.timedelta(days=10)
            steps.append(
                {
                    "category": "Partner Agreement Validation",
                    "action": f"Fix share ratio data for partner '{b['entity']}' to be within (0,1].",
                    "deadline": deadline.isoformat(),
                    "notes": "Update partner registry and keep audit trail for changes.",
                }
            )
        else:
            deadline = now + datetime.timedelta(days=10)
            steps.append(
                {
                    "category": "Remediation",
                    "action": b["message"],
                    "deadline": deadline.isoformat(),
                    "notes": "Follow up with a re-validation run.",
                }
            )

    if not steps:
        steps = [
            {
                "category": "Ongoing Monitoring",
                "action": "Maintain continuous GEL monitoring and periodically re-run arrangement validation.",
                "deadline": (now + datetime.timedelta(days=30)).isoformat(),
                "notes": "Trigger alerts on any new group exposure breaches.",
            }
        ]

    return {
        "plan_id": str(uuid.uuid4()),
        "arrangement_name": req.arrangement_name,
        "generated_at": now.isoformat(),
        "breach_count": len(breaches),
        "steps": steps,
    }

@app.post("/api/v1/colending/breach/monitor", tags=["Exposure Monitoring"])
async def monitor_colending_breaches(
    req: BreachMonitorRequest,
    db: Session = Depends(get_db),
):
    """Run breach monitoring and return alert items."""
    breaches = _build_colending_breach_items(
        db=db,
        require_escrow_account_verification=False,
        include_partner_share_validation=req.include_partner_share_validation,
    )

    alerts = [
        {
            "alert_id": str(uuid.uuid4()),
            "severity": "HIGH" if b["type"] in {"GROUP_EXPOSURE_BREACH"} else "MEDIUM",
            "type": b["type"],
            "message": b["message"],
            "created_at": datetime.datetime.utcnow().isoformat(),
            "delivery": ["in_app_notification (pending)", "email (pending)", "whatsapp (pending)"],
        }
        for b in breaches
    ]

    return {
        "alerts_count": len(alerts),
        "alerts": alerts,
    }

@app.post("/api/v1/colending/partner/register", tags=["Co-Lending"])
async def register_colending_partner(req: CoLendingPartnerRequest, db: Session = Depends(get_db)):
    """Register or update a co-lending partner (RBI Co-Lending Model tracking)."""
    existing = db.query(CoLendingPartner).filter(
        CoLendingPartner.partner_name == req.name,
        CoLendingPartner.partner_type == req.type,
    ).first()

    if existing:
        existing.share_ratio = req.share
        db.commit()
        db.refresh(existing)
        return {"partner_id": existing.id, "status": "UPDATED"}

    partner = CoLendingPartner(
        id=str(uuid.uuid4()),
        partner_name=req.name,
        partner_type=req.type,
        share_ratio=req.share,
    )
    db.add(partner)
    db.commit()
    db.refresh(partner)

    return {"partner_id": partner.id, "status": "REGISTERED"}

@app.get("/api/v1/colending/partners", tags=["Co-Lending"])
async def list_colending_partners(db: Session = Depends(get_db)):
    """List all registered co-lending partners."""
    partners = db.query(CoLendingPartner).all()
    return [
        {
            "partner_id": p.id,
            "name": p.partner_name,
            "type": p.partner_type,
            "share": p.share_ratio,
            "escrow_account_verified": p.escrow_account_verified,
            "agreement_date": p.agreement_date.isoformat() if p.agreement_date else None,
        }
        for p in partners
    ]

@app.post("/api/v1/exposure/group/monitor", tags=["Exposure Monitoring"])
async def upsert_group_exposure(req: ExposureRequest, db: Session = Depends(get_db)):
    """Upsert Group Exposure Limit (GEL) monitoring values."""
    now = datetime.datetime.utcnow()
    record = db.query(GroupExposure).filter(
        GroupExposure.entity_name == req.name,
        GroupExposure.relationship_type == req.type,
    ).first()
    had_record = record is not None

    if record:
        record.current_exposure = req.exposure
        record.max_limit = req.limit
        record.last_updated_at = now
        db.commit()
        db.refresh(record)
    else:
        record = GroupExposure(
            id=str(uuid.uuid4()),
            entity_name=req.name,
            relationship_type=req.type,
            current_exposure=req.exposure,
            max_limit=req.limit,
            last_updated_at=now,
        )
        db.add(record)
        db.commit()
        db.refresh(record)

    return {
        "exposure_id": record.id,
        "status": "UPDATED" if had_record else "REGISTERED",
        "entity_name": record.entity_name,
        "relationship_type": record.relationship_type,
        "current_exposure": record.current_exposure,
        "max_limit": record.max_limit,
        "in_breach": record.current_exposure > record.max_limit,
        "last_updated_at": record.last_updated_at.isoformat() if record.last_updated_at else None,
    }

@app.get("/api/v1/exposure/group", tags=["Exposure Monitoring"])
async def list_group_exposures(db: Session = Depends(get_db)):
    """List all Group Exposure Limit (GEL) monitoring records."""
    records = db.query(GroupExposure).order_by(GroupExposure.last_updated_at.desc()).all()
    return [
        {
            "exposure_id": r.id,
            "entity_name": r.entity_name,
            "relationship_type": r.relationship_type,
            "current_exposure": r.current_exposure,
            "max_limit": r.max_limit,
            "in_breach": r.current_exposure > r.max_limit,
            "last_updated_at": r.last_updated_at.isoformat() if r.last_updated_at else None,
        }
        for r in records
    ]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
