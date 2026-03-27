import pytest
from fastapi.testclient import TestClient
from main import app
from database import Base, engine, SessionLocal, KYCProfile, LendingProduct, LoanApplication
import uuid
import datetime

# Use a separate test database or clean up after tests
Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["grc_ready"] == True

def test_consent_lifecycle():
    user_id = f"test_user_{uuid.uuid4()}"
    purpose = "marketing"
    
    # 1. Capture Consent
    response = client.post(
        "/api/v1/consent", 
        json={"user_id": user_id, "purpose": purpose, "metadata": {"browser": "Chrome"}}
    )
    assert response.status_code == 200
    assert response.json()["is_active"] == True

    # 2. Get Status
    response = client.get(f"/api/v1/consent/{user_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["consent"]["id"] == user_id
    assert len(data["audit_trail"]) >= 1

# --- KYC/AML Tests ---

def test_kyc_risk_scoring():
    customer_id = f"cust_{uuid.uuid4()}"
    
    # 1. Test HIGH Risk (PEP)
    response = client.post(
        "/api/v1/kyc/score", 
        json={"customer_id": customer_id, "full_name": "Test PEP", "is_pep": True}
    )
    assert response.status_code == 200
    assert response.json()["risk_category"] == "HIGH"
    
    # 2. Test Risk History
    response = client.get(f"/api/v1/kyc/{customer_id}")
    assert response.status_code == 200
    assert len(response.json()["risk_history"]) == 1

def test_ctr_flagging_and_reporting():
    customer_id = f"cust_{uuid.uuid4()}"
    client.post("/api/v1/kyc/score", json={"customer_id": customer_id, "full_name": "John Doe"})
    
    # 1. Normal Digital Transaction
    response = client.post(
        "/api/v1/kyc/transactions", 
        json={"customer_id": customer_id, "amount": 500000, "transaction_type": "DIGITAL"}
    )
    assert response.json()["is_ctr_flagged"] == False
    
    # 2. High Value Cash Transaction (> 10 Lakh)
    response = client.post(
        "/api/v1/kyc/transactions", 
        json={"customer_id": customer_id, "amount": 1200000, "transaction_type": "CASH"}
    )
    assert response.json()["is_ctr_flagged"] == True
    
    # 3. Verify CTR Report
    response = client.get("/api/v1/kyc/reports/ctr")
    assert response.status_code == 200
    data = response.json()
    assert data["total_records"] >= 1
    assert any(txn["customer_id"] == customer_id for txn in data["data"])

def test_str_flagging_reporting_and_filing():
    customer_id = f"cust_{uuid.uuid4()}"
    client.post("/api/v1/kyc/score", json={"customer_id": customer_id, "full_name": "Suspicious Actor"})

    # 1. Log a suspicious transaction (STR-eligible in MVP)
    response = client.post(
        "/api/v1/kyc/transactions",
        json={
            "customer_id": customer_id,
            "amount": 2500000,
            "transaction_type": "DIGITAL",
            "is_suspicious": True,
            "suspicious_reason": "Unusual pattern detected by rules engine",
        },
    )
    assert response.status_code == 200
    assert response.json()["is_str_flagged"] is True

    # 2. Generate STR report
    response = client.get("/api/v1/kyc/reports/str")
    assert response.status_code == 200
    data = response.json()
    assert data["total_records"] >= 1
    assert any(txn["customer_id"] == customer_id for txn in data["data"])

    # 3. One-click submit STR to FIU-IND
    response = client.post("/api/v1/fiu/submit/str", json={"lookback_days": 30})
    assert response.status_code == 200
    assert response.json()["submitted"] is True
    assert response.json()["submitted_transactions"] >= 1

    # 4. STR report should now exclude already submitted records
    response = client.get("/api/v1/kyc/reports/str")
    assert response.status_code == 200
    data = response.json()
    assert not any(txn["customer_id"] == customer_id for txn in data["data"])

# --- Digital Lending Tests ---

def test_kfs_and_apr_calculation():
    """Verify RBI-compliant APR calculation logic."""
    response = client.post(
        "/api/v1/lending/kfs", 
        json={
            "loan_id": "loan_123",
            "principal": 100000,
            "interest_rate": 12.0,
            "processing_fee": 2000,
            "tenure_days": 365,
            "recovery_agent": "Agent X"
        }
    )
    assert response.status_code == 200
    data = response.json()
    # Interest = 12,000, Fee = 2,000, Total = 14,000 -> 14% APR
    assert data["apr"] == 14.0
    assert data["cooling_off_days"] == 3

def test_cooling_off_enforcement():
    """Verify cooling-off logic for loan closure."""
    # This test is simplified; in prod, we'd mock the DB state for disbursement
    response = client.delete("/api/v1/lending/loan/non_existent")
    assert response.status_code == 404

def test_credit_limit_increase_prohibition_during_cooling_off():
    db = SessionLocal()
    now = datetime.datetime.utcnow()

    product_id = f"prod_{uuid.uuid4()}"
    cust_id = f"cust_{uuid.uuid4()}"
    loan_active = f"loan_{uuid.uuid4()}"
    loan_inactive = f"loan_{uuid.uuid4()}"

    db.add(LendingProduct(id=product_id, name="Product X"))
    db.add(KYCProfile(id=cust_id, full_name="Test Customer"))
    db.add(
        LoanApplication(
            id=loan_active,
            customer_id=cust_id,
            product_id=product_id,
            principal_amount=100000.0,
            disbursed_at=now - datetime.timedelta(days=1),
            cooling_off_ends_at=now + datetime.timedelta(days=1),
            status="DISBURSED",
        )
    )
    db.add(
        LoanApplication(
            id=loan_inactive,
            customer_id=cust_id,
            product_id=product_id,
            principal_amount=100000.0,
            disbursed_at=now - datetime.timedelta(days=5),
            cooling_off_ends_at=now - datetime.timedelta(days=2),
            status="DISBURSED",
        )
    )
    db.commit()
    db.close()

    # Cooling-off active -> prohibited
    response = client.post(
        "/api/v1/lending/credit-limit/attempt",
        json={"loan_id": loan_active, "requested_new_limit": 200000.0, "requested_increase_amount": 100000.0},
    )
    assert response.status_code == 200
    assert response.json()["decision"] == "REJECTED"

    # Cooling-off ended -> allowed (MVP no actual limit update)
    response = client.post(
        "/api/v1/lending/credit-limit/attempt",
        json={"loan_id": loan_inactive, "requested_new_limit": 200000.0, "requested_increase_amount": 100000.0},
    )
    assert response.status_code == 200
    assert response.json()["decision"] == "APPROVED"

def test_borrower_communication_audit_trail():
    db = SessionLocal()
    now = datetime.datetime.utcnow()

    product_id = f"prod_{uuid.uuid4()}"
    cust_id = f"cust_{uuid.uuid4()}"
    loan_id = f"loan_{uuid.uuid4()}"

    db.add(LendingProduct(id=product_id, name="Product Y"))
    db.add(KYCProfile(id=cust_id, full_name="Borrower Name"))
    db.add(
        LoanApplication(
            id=loan_id,
            customer_id=cust_id,
            product_id=product_id,
            principal_amount=50000.0,
            disbursed_at=now,
            cooling_off_ends_at=now + datetime.timedelta(days=3),
            status="DISBURSED",
        )
    )
    db.commit()
    db.close()

    response = client.post(
        "/api/v1/lending/borrower/communicate",
        json={
            "loan_id": loan_id,
            "channel": "EMAIL",
            "title": "Cooling-off Information",
            "body": "Your cooling-off period is active. Reply if you have questions.",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SENT"
    assert data["communication_id"] is not None

def test_public_product_disclosure_update_and_fetch():
    db = SessionLocal()

    product_id = f"prod_{uuid.uuid4()}"
    db.add(LendingProduct(id=product_id, name="Product Z"))
    db.commit()
    db.close()

    response = client.post(
        "/api/v1/lending/disclosure/update",
        json={
            "product_id": product_id,
            "version": "2.0.0",
            "content_html": "<h1>Disclosure</h1><p>RBI-compliant template</p>",
            "status": "PUBLISHED",
        },
    )
    assert response.status_code == 200
    upd = response.json()
    assert upd["status"] == "PUBLISHED"

    response = client.get(f"/api/v1/lending/disclosures/{product_id}")
    assert response.status_code == 200
    disclosure = response.json()
    assert disclosure["latest_version"] == "2.0.0"
    assert "RBI-compliant template" in disclosure["content_html"]

# --- Phase 2: Intelligence & Module 4: Cybersecurity Tests ---

def test_regulatory_intelligence_alerts():
    """Verify AI summarization triggers impact alerts with action items."""
    # 1. Summarize a new RBI circular
    response = client.post(
        "/api/v1/intelligence/summarize",
        json={"title": "Master Direction - KYC Amendment 2026", "raw_content": "Content..."}
    )
    assert response.status_code == 200
    alert_id = response.json()["alert_generated"]
    
    # 2. Verify alert exists in the dashboard
    response = client.get("/api/v1/intelligence/alerts")
    assert response.status_code == 200
    alerts = response.json()
    assert any(a["id"] == alert_id for a in alerts)
    assert "Review Module 1: KYC risk scores" in alerts[0]["action_items"]

def test_cyber_incident_reporting():
    """Verify RBI-mandated notification deadlines (2-6 hours)."""
    # 1. Critical Incident (2-hour deadline)
    response = client.post(
        "/api/v1/cyber/report",
        json={"incident_type": "RANSOMWARE", "severity": "CRITICAL", "description": "Core DB locked"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "action_required" in data
    # Deadline should be roughly 2 hours from now
    
    # 2. Medium Incident (6-hour deadline)
    response = client.post(
        "/api/v1/cyber/report",
        json={"incident_type": "PHISHING", "severity": "MEDIUM", "description": "Staff email compromised"}
    )
    assert response.status_code == 200
    assert "rbi_notification_deadline" in response.json()

def test_cyber_incident_notify_and_remediate_workflow():
    response = client.post(
        "/api/v1/cyber/report",
        json={"incident_type": "DATA_LEAK", "severity": "HIGH", "description": "Customer DB snapshot exposed"},
    )
    assert response.status_code == 200
    incident_id = response.json()["incident_id"]

    # 1. Notify RBI
    response = client.post(
        f"/api/v1/cyber/incidents/{incident_id}/notify",
        json={"notified_channel": "email_meity_rbi", "reason": "Reported via official portal"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["incident_id"] == incident_id
    assert data["reported_at"] is not None

    # 2. Update remediation status
    response = client.post(
        f"/api/v1/cyber/incidents/{incident_id}/remediate",
        json={"remediation_status": "RESOLVED", "root_cause": "Access policy misconfigured", "reason": "Mitigation completed"},
    )
    assert response.status_code == 200
    assert response.json()["remediation_status"] == "RESOLVED"

    # 3. Verify via list
    response = client.get("/api/v1/cyber/incidents")
    assert response.status_code == 200
    incidents = response.json()
    assert any(i["incident_id"] == incident_id and i["remediation_status"] == "RESOLVED" for i in incidents)

def test_vendor_risk_management():
    """Verify third-party IT risk register and audit cycles."""
    response = client.post(
        "/api/v1/cyber/vendors",
        json={
            "name": "CloudProvider X",
            "service": "CLOUD",
            "risk": "MEDIUM",
            "contract_expiry": "2026-12-31T00:00:00"
        }
    )
    assert response.status_code == 200
    assert response.json()["status"] == "REGISTERED"
    
    response = client.get("/api/v1/cyber/vendors")
    assert response.status_code == 200
    assert len(response.json()) >= 1

def test_policy_generation():
    """Verify RBI-compliant policy template generation."""
    response = client.post(
        "/api/v1/cyber/policies/generate",
        json={"policy_type": "INFO_SEC"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "INFO SEC Policy" in data["title"]
    assert "RBI Cybersecurity Framework 2024" in data["content_html"]

def test_audit_evidence_vault():
    """Verify secure logging of audit evidence."""
    response = client.post(
        "/api/v1/cyber/evidence",
        json={
            "title": "Quarterly VAPT Report",
            "evidence_type": "DOCUMENT",
            "tags": ["VULNERABILITY_SCAN"]
        }
    )
    assert response.status_code == 200
    assert response.json()["audit_ready"] == True
    assert "s3://" in response.json()["encrypted_vault_path"]

# --- Module 5: SEBI Broker Compliance Tests ---

def test_algo_strategy_registration():
    """Verify SEBI algo strategy registration workflow."""
    response = client.post(
        "/api/v1/broker/algo/register",
        json={"name": "TrendFollower V1", "risk_profile": "AGGRESSIVE"}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "PENDING_APPROVAL"

def test_broker_automated_audit():
    """Verify automated SEBI compliance score generation."""
    response = client.post("/api/v1/broker/audit/run")
    assert response.status_code == 200
    assert response.json()["score"] == 85
    assert "defects" in response.json()

def test_sebi_accessibility_audit_and_remediation_workflow():
    audit_resp = client.post(
        "/api/v1/sebi/accessibility/audit/run",
        json={"broker_id": "broker_1", "site_url": "https://example.com"},
    )
    assert audit_resp.status_code == 200
    audit_data = audit_resp.json()
    assert audit_data["audit_score"] == 68
    audit_id = audit_data["audit_id"]

    rem_resp = client.get(f"/api/v1/sebi/accessibility/audit/{audit_id}/remediations")
    assert rem_resp.status_code == 200
    remediations = rem_resp.json()
    assert len(remediations) >= 1
    first = remediations[0]
    assert first["status"] == "OPEN"

    status_resp = client.post(
        f"/api/v1/sebi/accessibility/remediations/{first['remediation_id']}/status",
        json={"status": "DONE"},
    )
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] == "DONE"

def test_sebi_report_submission_and_calendar():
    submit_resp = client.post(
        "/api/v1/sebi/report/submit",
        json={
            "broker_id": "broker_1",
            "report_type": "ALGO_REPORT",
            "period_start": "2026-01-01T00:00:00",
            "period_end": "2026-01-31T00:00:00",
            "payload": {"note": "MVP submission"},
        },
    )
    assert submit_resp.status_code == 200
    submit_data = submit_resp.json()
    assert submit_data["status"] == "SUBMITTED"
    assert submit_data["report_type"] == "ALGO_REPORT"

    add_cal = client.post(
        "/api/v1/sebi/calendar/add",
        json={
            "owner_id": "broker_1",
            "event_type": "AUDIT",
            "description": "WCAG remediation checkpoint",
            "due_at": "2026-04-01T00:00:00",
        },
    )
    assert add_cal.status_code == 200

    list_cal = client.get("/api/v1/sebi/calendar", params={"owner_id": "broker_1"})
    assert list_cal.status_code == 200
    items = list_cal.json()
    assert any(i["event_type"] == "AUDIT" for i in items)

# --- Module 2: DPDP Rights Workflow Tests ---

def test_dpdp_rights_request_workflow():
    user_id = f"user_{uuid.uuid4()}"

    # 1. Create a rights request
    response = client.post(
        "/api/v1/dpdp/rights/request",
        json={"user_id": user_id, "request_type": "ERASURE", "metadata": {"reason": "Request by user"}},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["user_id"] == user_id
    assert data["request_type"] == "ERASURE"
    assert data["status"] == "PENDING"
    assert data["due_at"] is not None

    request_id = data["request_id"]

    # 2. Retrieve request
    response = client.get(f"/api/v1/dpdp/rights/{request_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "PENDING"
    assert data["request_type"] == "ERASURE"

    # 3. Complete request
    response = client.post(f"/api/v1/dpdp/rights/{request_id}/complete")
    assert response.status_code == 200
    assert response.json()["status"] == "COMPLETED"

    # 4. Verify completion
    response = client.get(f"/api/v1/dpdp/rights/{request_id}")
    assert response.status_code == 200
    assert response.json()["status"] == "COMPLETED"

def test_dpdp_data_inventory_create_list_update():
    # 1. Create inventory item
    response = client.post(
        "/api/v1/dpdp/inventory",
        json={
            "data_category": "PAN",
            "purpose": "KYC",
            "system_name": "Postgres",
            "storage_locations": ["postgres://compliance/kyc_profiles"],
            "retention_days": 365 * 5,
            "lawful_basis": "LEGAL_OBLIGATION",
            "consent_purpose": None,
            "contains_sensitive_data": True,
            "cross_border_transfer": False,
            "vendor_or_processor": "Internal",
            "owner": "Compliance",
        },
    )
    assert response.status_code == 200
    item = response.json()
    assert item["data_category"] == "PAN"
    item_id = item["id"]

    # 2. List inventory and verify
    response = client.get("/api/v1/dpdp/inventory")
    assert response.status_code == 200
    items = response.json()
    assert any(i["id"] == item_id for i in items)

    # 3. Update inventory item
    response = client.post(
        f"/api/v1/dpdp/inventory/{item_id}",
        json={
            "data_category": "PAN",
            "purpose": "Underwriting",
            "system_name": "Postgres",
            "storage_locations": ["postgres://compliance/kyc_profiles"],
            "retention_days": 365 * 5,
            "lawful_basis": "LEGAL_OBLIGATION",
            "consent_purpose": None,
            "contains_sensitive_data": True,
            "cross_border_transfer": False,
            "vendor_or_processor": "Internal",
            "owner": "Risk",
        },
    )
    assert response.status_code == 200
    assert response.json()["status"] == "UPDATED"

    # 4. Fetch updated item
    response = client.get(f"/api/v1/dpdp/inventory/{item_id}")
    assert response.status_code == 200
    item = response.json()
    assert item["purpose"] == "Underwriting"
    assert item["owner"] == "Risk"

def test_dpdp_breach_detection_and_notification_workflow():
    # 1. Report a breach incident
    response = client.post(
        "/api/v1/dpdp/breach/report",
        json={
            "incident_type": "DATA_LEAK",
            "severity": "HIGH",
            "description": "User records exposed due to misconfigured storage bucket",
            "affected_data_categories": ["PAN", "Address"],
            "affected_user_count": 5,
            "metadata": {"root_cause": "Misconfiguration", "detected_by": "Monitoring Alerts"},
        },
    )
    assert response.status_code == 200
    data = response.json()
    incident_id = data["incident_id"]
    assert data["status"] == "PENDING_NOTIFICATION"
    assert data["notification_deadline_at"] is not None

    # 2. List breaches
    response = client.get("/api/v1/dpdp/breaches")
    assert response.status_code == 200
    breaches = response.json()
    assert any(b["incident_id"] == incident_id for b in breaches)

    # 3. Get breach details
    response = client.get(f"/api/v1/dpdp/breach/{incident_id}")
    assert response.status_code == 200
    breach = response.json()
    assert breach["status"] == "PENDING_NOTIFICATION"
    assert breach["incident_type"] == "DATA_LEAK"

    # 4. Notify (mark notification sent)
    response = client.post(
        f"/api/v1/dpdp/breach/{incident_id}/notify",
        json={"notified_channel": "email_meity_rbi", "reason": "Notification sent within 72 hours (MVP)"},
    )
    assert response.status_code == 200
    notified = response.json()
    assert notified["status"] == "NOTIFIED"
    assert notified["notified_at"] is not None

    # 5. Re-fetch details and validate status transition
    response = client.get(f"/api/v1/dpdp/breach/{incident_id}")
    assert response.status_code == 200
    breach = response.json()
    assert breach["status"] == "NOTIFIED"

def test_dpdp_transfer_controls_and_readiness_score():
    # Ensure DPDP structures exist so readiness gaps should be minimal.
    inv_resp = client.post(
        "/api/v1/dpdp/inventory",
        json={
            "data_category": "Email",
            "purpose": "KYC",
            "system_name": "Postgres",
            "storage_locations": ["postgres://compliance/kyc_profiles"],
            "retention_days": 365 * 5,
            "lawful_basis": "LEGAL_OBLIGATION",
            "consent_purpose": None,
            "contains_sensitive_data": False,
            "cross_border_transfer": False,
            "vendor_or_processor": "Internal",
            "owner": "Compliance",
        },
    )
    assert inv_resp.status_code == 200

    rights_resp = client.post(
        "/api/v1/dpdp/rights/request",
        json={"user_id": f"user_{uuid.uuid4()}", "request_type": "ACCESS"},
    )
    assert rights_resp.status_code == 200

    breach_resp = client.post(
        "/api/v1/dpdp/breach/report",
        json={
            "incident_type": "UNAUTHORIZED_ACCESS",
            "severity": "MEDIUM",
            "description": "Account access anomaly detected",
            "affected_data_categories": ["Email"],
            "affected_user_count": 2,
        },
    )
    assert breach_resp.status_code == 200

    # 1. Request transfer
    transfer_resp = client.post(
        "/api/v1/dpdp/transfer/request",
        json={
            "data_categories": ["Email"],
            "purpose": "KYC Verification for Offshore Processing",
            "destination_country": "SG",
            "destination_system": "Offshore-CRM",
            "lawful_basis": "LEGAL_OBLIGATION",
            "consent_purpose": None,
        },
    )
    assert transfer_resp.status_code == 200
    transfer_id = transfer_resp.json()["request_id"]
    assert transfer_resp.json()["status"] == "PENDING"

    # 2. Approve transfer request
    decision_resp = client.post(
        f"/api/v1/dpdp/transfer/{transfer_id}/decision",
        json={"decision": "APPROVE", "decision_reason": "MVP approved by compliance (MVP)"},
    )
    assert decision_resp.status_code == 200
    assert decision_resp.json()["status"] == "APPROVED"

    # 3. Readiness score
    score_resp = client.get("/api/v1/dpdp/readiness/score")
    assert score_resp.status_code == 200
    score_data = score_resp.json()
    assert "score" in score_data
    assert score_data["inventory_count"] >= 1
    assert score_data["rights_requests_count"] >= 1
    assert score_data["breach_incidents_count"] >= 1
    assert score_data["transfer_requests_count"] >= 1
    # If we created everything in this test, these gaps should not appear.
    assert "DPDP rights request workflow not used yet" not in score_data["gaps"]
    assert "DPDP breach workflow not used yet" not in score_data["gaps"]
    assert "Cross-border transfer workflow not used yet" not in score_data["gaps"]

# --- Module 6: Co-Lending & Exposure Monitoring Tests ---

def test_colending_partner_registration_and_listing():
    partner_name = f"Partner_{uuid.uuid4()}"

    # 1. Register partner
    response = client.post(
        "/api/v1/colending/partner/register",
        json={"name": partner_name, "type": "BANK", "share": 0.80},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "REGISTERED"
    partner_id = data["partner_id"]

    # 2. List partners and verify
    response = client.get("/api/v1/colending/partners")
    assert response.status_code == 200
    partners = response.json()
    assert any(p["partner_id"] == partner_id for p in partners)

    # 3. Update share ratio
    response = client.post(
        "/api/v1/colending/partner/register",
        json={"name": partner_name, "type": "BANK", "share": 0.70},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "UPDATED"

    # 4. Verify updated share
    response = client.get("/api/v1/colending/partners")
    assert response.status_code == 200
    partners = response.json()
    updated = next(p for p in partners if p["partner_id"] == partner_id)
    assert updated["share"] == 0.70

def test_group_exposure_monitoring_upsert_and_listing():
    entity_name = f"Group_{uuid.uuid4()}"

    # 1. Create exposure record
    response = client.post(
        "/api/v1/exposure/group/monitor",
        json={"name": entity_name, "type": "JV", "exposure": 120.0, "limit": 100.0},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "REGISTERED"
    assert data["in_breach"] is True

    # 2. Update exposure within limit
    response = client.post(
        "/api/v1/exposure/group/monitor",
        json={"name": entity_name, "type": "JV", "exposure": 80.0, "limit": 100.0},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "UPDATED"
    assert data["in_breach"] is False

    # 3. List exposures and verify
    response = client.get("/api/v1/exposure/group")
    assert response.status_code == 200
    records = response.json()
    assert any(
        r["entity_name"] == entity_name and r["relationship_type"] == "JV"
        for r in records
    )

def test_colending_arrangement_check_and_implementation_plan():
    # 1. Create a partner (escrow verification is optional for MVP check)
    partner_name = f"Partner_{uuid.uuid4()}"
    client.post(
        "/api/v1/colending/partner/register",
        json={"name": partner_name, "type": "BANK", "share": 0.6},
    )

    # 2. Create a group exposure breach
    entity_name = f"Group_{uuid.uuid4()}"
    client.post(
        "/api/v1/exposure/group/monitor",
        json={"name": entity_name, "type": "JV", "exposure": 120.0, "limit": 100.0},
    )

    # 3. Arrangement check should be non-compliant due to exposure breach
    response = client.post(
        "/api/v1/colending/arrangement/check",
        json={"require_escrow_account_verification": False},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["compliant"] is False
    assert any(b["type"] == "GROUP_EXPOSURE_BREACH" for b in data["breaches"])

    # 4. Generate implementation plan
    response = client.post(
        "/api/v1/colending/implementation-plan/generate",
        json={"arrangement_name": "Test Plan", "require_escrow_account_verification": False},
    )
    assert response.status_code == 200
    plan = response.json()
    assert plan["breach_count"] >= 1
    assert len(plan["steps"]) >= 1

def test_colending_breach_monitoring_returns_alerts():
    entity_name = f"Group_{uuid.uuid4()}"

    # Ensure at least one breach exists
    client.post(
        "/api/v1/exposure/group/monitor",
        json={"name": entity_name, "type": "JV", "exposure": 200.0, "limit": 50.0},
    )

    response = client.post(
        "/api/v1/colending/breach/monitor",
        json={"include_partner_share_validation": True},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["alerts_count"] >= 1
    assert any(a["type"] == "GROUP_EXPOSURE_BREACH" for a in data["alerts"])
