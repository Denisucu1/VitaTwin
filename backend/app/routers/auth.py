"""Authentication, AES-encrypted medical notes, and SHA-256 Audit Chain verification endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import (
    AuditEventItem,
    AuditVerificationResponse,
    AuthTokenResponse,
    LoginRequest,
    RegisterRequest,
    UpdateMedicalNotesRequest,
    UserProfileResponse,
)
from app.security import create_access_token, get_current_user, hash_password, verify_password
from app.services.crypto_vault import (
    append_audit_event,
    decrypt_sensitive_text,
    encrypt_sensitive_text,
    verify_audit_chain,
)

router = APIRouter(tags=["auth & security"])


def _to_user_response(user: User) -> UserProfileResponse:
    cipher = user.encrypted_medical_notes or ""
    return UserProfileResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        medical_notes=decrypt_sensitive_text(cipher),
        encrypted_preview=(cipher[:36] + "...") if cipher else "",
        created_at=user.created_at,
    )


@router.post("/api/auth/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def register_patient(payload: RegisterRequest, db: Session = Depends(get_db)) -> AuthTokenResponse:
    email = payload.email.strip().lower()
    if db.scalar(select(User).where(User.email == email)) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Există deja un cont cu acest email.")

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        encrypted_medical_notes=encrypt_sensitive_text(payload.medical_notes),
    )
    db.add(user)
    db.flush()

    append_audit_event(
        db,
        actor=email,
        action="patient.registered",
        resource=f"user:{user.id}",
        details={"encrypted_notes": bool(payload.medical_notes.strip())},
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email)
    return AuthTokenResponse(access_token=token, user=_to_user_response(user))


@router.post("/api/auth/login", response_model=AuthTokenResponse)
def login_patient(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthTokenResponse:
    email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email sau parolă incorectă.")

    append_audit_event(
        db,
        actor=email,
        action="patient.logged_in",
        resource=f"user:{user.id}",
    )
    db.commit()

    token = create_access_token(user.id, user.email)
    return AuthTokenResponse(access_token=token, user=_to_user_response(user))


@router.get("/api/auth/me", response_model=UserProfileResponse)
def get_my_profile(current_user: User = Depends(get_current_user)) -> UserProfileResponse:
    return _to_user_response(current_user)


@router.put("/api/auth/notes", response_model=UserProfileResponse)
def update_encrypted_notes(
    payload: UpdateMedicalNotesRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserProfileResponse:
    current_user.encrypted_medical_notes = encrypt_sensitive_text(payload.medical_notes)
    append_audit_event(
        db,
        actor=current_user.email,
        action="patient.updated_encrypted_notes",
        resource=f"user:{current_user.id}",
        details={"cipher_length": len(current_user.encrypted_medical_notes)},
    )
    db.commit()
    db.refresh(current_user)
    return _to_user_response(current_user)


@router.get("/api/audit/verify", response_model=AuditVerificationResponse)
def verify_audit_trail(db: Session = Depends(get_db)) -> AuditVerificationResponse:
    """Recalculate every SHA-256 hash in the audit log and prove whether any row was altered or deleted."""
    result = verify_audit_chain(db)
    return AuditVerificationResponse(
        valid=result["valid"],
        checked_count=result["checked_count"],
        broken_at_id=result["broken_at_id"],
        message=result["message"],
        events=[AuditEventItem.model_validate(ev) for ev in reversed(result["events"][-25:])],
    )
