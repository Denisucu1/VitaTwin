"""Automated tests for VitaTwin Bricks 2, 3, and 4:
- Multi-year trend math & hidden iron depletion detection
- Medication pairwise conflicts & false-positive lab interference
- Grounded clinical RAG with citations + doctor questions
- 20-minute expiring & instant-revocable QR doctor access audited in the SHA-256 chain
"""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


def test_three_year_trend_catches_falling_ferritin_before_anemia():
    with TestClient(app) as client:
        res = client.get("/api/labs/timeline/ana_sportiva")
        assert res.status_code == 200
        body = res.json()
        assert body["reports_count"] == 3

        ferritin = next(s for s in body["biomarker_series"] if s["code"] == "ferritin")
        # Latest value 32 is still >= 30 ref_min, YET slope is negative and 6-month projection < 30!
        assert ferritin["latest_value"] == 32.0
        assert ferritin["slope_per_month"] < -2.0
        assert ferritin["projected_6m_value"] < 30.0
        assert ferritin["months_until_out_of_range"] is not None
        assert len(body["clinical_correlations"]) >= 2


def test_medication_conflicts_and_lab_interference():
    with TestClient(app) as client:
        res = client.post(
            "/api/interactions/check",
            json={
                "profile_key": "elena_senior",
                "substance_ids": ["statin", "grapefruit", "ibuprofen", "aspirin"],
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert len(data["pair_conflicts"]) >= 2
        # Statin + elevated TGP in Elena's 2026 report must trigger lab interference flag
        tgp_flags = [x for x in data["lab_interferences"] if x["biomarker_code"] == "tgp"]
        assert len(tgp_flags) == 1
        assert tgp_flags[0]["matches_patient_abnormality"] is True


def test_grounded_rag_and_revocable_doctor_qr_share():
    with TestClient(app) as client:
        # 1. Grounded clinical RAG
        rag = client.post(
            "/api/rag/ask",
            json={
                "profile_key": "ana_sportiva",
                "question": "De ce sunt mereu obosită și îmi scade feritina?",
            },
        )
        assert rag.status_code == 200
        assert rag.json()["grounded"] is True
        assert len(rag.json()["doctor_questions"]) == 3

        # 2. Create 20-minute QR share link for doctor
        created = client.post(
            "/api/share/create",
            json={
                "profile_key": "ana_sportiva",
                "doctor_label": "Dr. Ionescu (Hematologie)",
                "expire_minutes": 20,
            },
        )
        assert created.status_code == 201
        token = created.json()["token"]

        # 3. Doctor views the dossier -> 200 OK & recorded in SHA-256 audit chain
        doctor_view = client.get(f"/api/share/{token}")
        assert doctor_view.status_code == 200
        assert doctor_view.json()["views_count"] == 1
        assert doctor_view.json()["dossier"]["profile_key"] == "ana_sportiva"

        # 4. Patient clicks "Revoke Immediately" -> next doctor access is blocked with 403 Forbidden!
        rev = client.post(f"/api/share/{token}/revoke")
        assert rev.status_code == 200
        blocked = client.get(f"/api/share/{token}")
        assert blocked.status_code == 403

        # 5. Entire SHA-256 audit chain remains 100% cryptographically valid!
        audit = client.get("/api/audit/verify")
        assert audit.json()["valid"] is True
        assert audit.json()["checked_count"] >= 4
