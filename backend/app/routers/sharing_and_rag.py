"""Endpoints for Medication Interactions, Grounded Clinical RAG, and 20-Minute Expiring Doctor QR Sharing."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import secrets
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ShareLink
from app.routers.labs import get_patient_timeline
from app.services.clinical_rag import answer_clinical_question
from app.services.crypto_vault import append_audit_event
from app.services.interaction_engine import SUBSTANCE_CATALOG, evaluate_interactions

router = APIRouter(tags=["interactions, rag & doctor-qr"])


class InteractionCheckRequest(BaseModel):
    profile_key: str = "ana_sportiva"
    substance_ids: list[str] = Field(default_factory=list)


class ClinicalQuestionRequest(BaseModel):
    profile_key: str = "ana_sportiva"
    question: str = Field(min_length=3, max_length=500)


class CreateShareLinkRequest(BaseModel):
    profile_key: str = "ana_sportiva"
    doctor_label: str = Field(default="Dr. Medic Specialist", max_length=120)
    expire_minutes: int = Field(default=20, ge=1, le=1440)


@router.get("/api/interactions/catalog")
def get_substance_catalog() -> list[dict[str, str]]:
    return SUBSTANCE_CATALOG


@router.post("/api/interactions/check")
def check_patient_interactions(payload: InteractionCheckRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    timeline = get_patient_timeline(payload.profile_key, db)
    latest_map = {item["code"]: item for item in timeline["biomarker_series"]}
    return evaluate_interactions(payload.substance_ids, latest_map)


@router.post("/api/rag/ask")
def ask_clinical_guide(payload: ClinicalQuestionRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    timeline = get_patient_timeline(payload.profile_key, db)
    return answer_clinical_question(payload.question, timeline)


@router.post("/api/share/create", status_code=status.HTTP_201_CREATED)
def create_doctor_qr_share(payload: CreateShareLinkRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Generate a temporary (default 20-minute) read-only token for QR sharing with a physician."""
    # Ensure profile exists
    get_patient_timeline(payload.profile_key, db)

    token = secrets.token_urlsafe(18)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=payload.expire_minutes)

    link = ShareLink(
        token=token,
        patient_profile_key=payload.profile_key,
        doctor_label=payload.doctor_label.strip() or "Medic Consultant",
        expires_at=expires_at,
        revoked=False,
        views_count=0,
    )
    db.add(link)
    append_audit_event(
        db,
        actor="patient",
        action="share_qr.created",
        resource=f"profile:{payload.profile_key}",
        details={"doctor": link.doctor_label, "expire_minutes": payload.expire_minutes, "token_prefix": token[:8]},
    )
    db.commit()
    db.refresh(link)

    return {
        "token": link.token,
        "profile_key": link.patient_profile_key,
        "doctor_label": link.doctor_label,
        "expires_at": link.expires_at.isoformat(),
        "revoked": link.revoked,
        "views_count": link.views_count,
    }


@router.get("/api/share/{token}")
def access_shared_dossier_as_doctor(token: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Read-only doctor endpoint gated by token validity, non-revocation, and strict expiration clock."""
    link = db.scalar(select(ShareLink).where(ShareLink.token == token))
    if link is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linkul QR este invalid.")

    now = datetime.now(timezone.utc)
    exp = link.expires_at if link.expires_at.tzinfo else link.expires_at.replace(tzinfo=timezone.utc)

    if link.revoked:
        append_audit_event(
            db,
            actor=link.doctor_label,
            action="share_qr.blocked_revoked",
            resource=f"profile:{link.patient_profile_key}",
            details={"token_prefix": token[:8]},
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accesul QR a fost revocat de pacient!")

    if now >= exp:
        append_audit_event(
            db,
            actor=link.doctor_label,
            action="share_qr.blocked_expired",
            resource=f"profile:{link.patient_profile_key}",
            details={"token_prefix": token[:8]},
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Timpul de acces (20 minute) a expirat!")

    link.views_count += 1
    append_audit_event(
        db,
        actor=link.doctor_label,
        action="share_qr.viewed_by_doctor",
        resource=f"profile:{link.patient_profile_key}",
        details={"views_count": link.views_count, "token_prefix": token[:8]},
    )
    db.commit()

    timeline = get_patient_timeline(link.patient_profile_key, db)
    remaining_seconds = max(0, int((exp - now).total_seconds()))
    return {
        "doctor_label": link.doctor_label,
        "expires_at": exp.isoformat(),
        "remaining_seconds": remaining_seconds,
        "views_count": link.views_count,
        "dossier": timeline,
    }


@router.post("/api/share/{token}/revoke")
def revoke_doctor_qr_share(token: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    link = db.scalar(select(ShareLink).where(ShareLink.token == token))
    if link is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linkul QR nu a fost găsit.")

    link.revoked = True
    append_audit_event(
        db,
        actor="patient",
        action="share_qr.revoked_immediately",
        resource=f"profile:{link.patient_profile_key}",
        details={"token_prefix": token[:8]},
    )
    db.commit()
    return {"revoked": True, "token": token}
