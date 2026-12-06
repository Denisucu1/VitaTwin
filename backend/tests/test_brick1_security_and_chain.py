"""Automated tests for VitaTwin Brick 1: AES/Fernet Field Encryption + Tamper-Evident SHA-256 Audit Chain."""
from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import select, text

from app.database import SessionLocal
from app.main import app
from app.models import User


def test_aes_encryption_at_rest_and_jwt_decryption():
    secret_note = "Alergie severă la penicilină; istoric familial de diabet tip 2."

    with TestClient(app) as client:
        reg = client.post(
            "/api/auth/register",
            json={
                "email": "denis@vitatwin.ro",
                "full_name": "Denis Patient",
                "password": "StrongPassword123!",
                "medical_notes": secret_note,
            },
        )
        assert reg.status_code == 201
        data = reg.json()
        token = data["access_token"]
        assert data["user"]["medical_notes"] == secret_note
        assert data["user"]["encrypted_preview"].startswith("gAAAAA")

        # Prove that inside the raw SQL database, the plain text DOES NOT EXIST!
        with SessionLocal() as db:
            db_user = db.scalar(select(User).where(User.email == "denis@vitatwin.ro"))
            assert db_user is not None
            assert "penicilină" not in db_user.encrypted_medical_notes
            assert db_user.encrypted_medical_notes.startswith("gAAAAA")

        # Authorized owner gets the decrypted note back via JWT
        me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
        assert me.json()["medical_notes"] == secret_note


def test_sha256_audit_chain_detects_database_tampering():
    with TestClient(app) as client:
        # 1. Create 2 chained audit events (register + login)
        client.post(
            "/api/auth/register",
            json={
                "email": "ana@vitatwin.ro",
                "full_name": "Ana Popescu",
                "password": "Password123!",
            },
        )
        client.post(
            "/api/auth/login",
            json={"email": "ana@vitatwin.ro", "password": "Password123!"},
        )

        # 2. Intact audit chain must pass 100% cryptographic verification
        ok_check = client.get("/api/audit/verify")
        assert ok_check.status_code == 200
        assert ok_check.json()["valid"] is True
        assert ok_check.json()["checked_count"] == 2

        # 3. Simulate a rogue DB admin secretly modifying row #1 directly in SQL!
        with SessionLocal() as db:
            db.execute(text("UPDATE audit_chain_events SET actor = 'hacker@evil.com' WHERE id = 1"))
            db.commit()

        # 4. SHA-256 verification immediately catches the tampering!
        tampered_check = client.get("/api/audit/verify")
        assert tampered_check.status_code == 200
        body = tampered_check.json()
        assert body["valid"] is False
        assert body["broken_at_id"] == 1
