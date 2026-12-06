"""Pydantic schemas for VitaTwin API."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    database_mode: str
    ai_provider: str


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=6, max_length=128)
    medical_notes: str = Field(default="", max_length=2000)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UpdateMedicalNotesRequest(BaseModel):
    medical_notes: str = Field(default="", max_length=2000)


class UserProfileResponse(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    medical_notes: str
    encrypted_preview: str
    created_at: datetime


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserProfileResponse


class AuditEventItem(BaseModel):
    id: int
    actor: str
    action: str
    resource: str
    details: dict[str, Any]
    timestamp_iso: str
    prev_hash: str
    entry_hash: str

    model_config = ConfigDict(from_attributes=True)


class AuditVerificationResponse(BaseModel):
    valid: bool
    checked_count: int
    broken_at_id: int | None
    message: str
    events: list[AuditEventItem]
