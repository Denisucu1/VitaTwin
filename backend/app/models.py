"""SQLAlchemy tables for VitaTwin: Users, LabReports, Biomarkers, Medications, ShareLinks & AuditChain."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    """Patient account with AES/Fernet-encrypted private medical notes."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    # Stored strictly as AES/Fernet ciphertext in SQL (never plain text!)
    encrypted_medical_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    reports: Mapped[list["LabReport"]] = relationship(back_populates="owner", cascade="all, delete-orphan")


class LabReport(Base):
    """One blood-test report from a specific date (e.g. 2024-03-10, 2025-03-14, 2026-03-18)."""

    __tablename__ = "lab_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    patient_profile_key: Mapped[str] = mapped_column(String(64), default="custom", index=True, nullable=False)
    patient_label: Mapped[str] = mapped_column(String(140), nullable=False)
    lab_provider: Mapped[str] = mapped_column(String(100), default="Synevo / Regina Maria", nullable=False)
    report_date: Mapped[str] = mapped_column(String(16), nullable=False)  # ISO YYYY-MM-DD
    health_score: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    owner: Mapped["User | None"] = relationship(back_populates="reports")
    readings: Mapped[list["BiomarkerReading"]] = relationship(back_populates="report", cascade="all, delete-orphan")


class BiomarkerReading(Base):
    """A single measured blood marker inside a LabReport (e.g. Ferritin = 33 ng/mL, ref 30..200)."""

    __tablename__ = "biomarker_readings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("lab_reports.id", ondelete="CASCADE"), index=True, nullable=False)
    code: Mapped[str] = mapped_column(String(40), index=True, nullable=False)  # e.g. "ferritin", "ldl", "tgp"
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    plain_role: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    ref_min: Mapped[float] = mapped_column(Float, nullable=False)
    ref_max: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="normal", nullable=False)  # low | normal | borderline | high
    plain_explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)

    report: Mapped["LabReport"] = relationship(back_populates="readings")


class ShareLink(Base):
    """Temporary expiring QR token (e.g. 20 minutes) giving a doctor read-only access."""

    __tablename__ = "share_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    token: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    patient_profile_key: Mapped[str] = mapped_column(String(64), nullable=False)
    doctor_label: Mapped[str] = mapped_column(String(120), default="Medic Consultant", nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    views_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class AuditChainEvent(Base):
    """Tamper-evident audit trail where each row's SHA-256 seal includes the previous row's hash."""

    __tablename__ = "audit_chain_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    actor: Mapped[str] = mapped_column(String(120), nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    resource: Mapped[str] = mapped_column(String(80), nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    timestamp_iso: Mapped[str] = mapped_column(String(40), nullable=False)
    prev_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    entry_hash: Mapped[str] = mapped_column(String(64), nullable=False)
