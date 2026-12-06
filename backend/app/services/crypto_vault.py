"""AES/Fernet Field Encryption + SHA-256 Tamper-Evident Audit Hash Chain."""
from __future__ import annotations

import base64
from datetime import datetime, timezone
import hashlib
import json
from typing import Any

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import AuditChainEvent


def _get_fernet() -> Fernet:
    """Derive a valid 32-byte URL-safe base64 AES/Fernet key from `field_encryption_secret`."""
    digest = hashlib.sha256(settings.field_encryption_secret.encode("utf-8")).digest()
    key = base64.urlsafe_b64encode(digest)
    return Fernet(key)


def encrypt_sensitive_text(plain_text: str) -> str:
    """Encrypt private medical text into unreadable AES ciphertext (`gAAAAA...`) before saving to SQL."""
    cleaned = (plain_text or "").strip()
    if not cleaned:
        return ""
    return _get_fernet().encrypt(cleaned.encode("utf-8")).decode("utf-8")


def decrypt_sensitive_text(cipher_text: str) -> str:
    """Decrypt AES ciphertext back into readable text only for the authorized user."""
    if not cipher_text:
        return ""
    try:
        return _get_fernet().decrypt(cipher_text.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        return "[Eroare decriptare: cheie invalidă sau text alterat]"


def _compute_seal(
    *,
    prev_hash: str,
    actor: str,
    action: str,
    resource: str,
    timestamp_iso: str,
    details: dict[str, Any],
) -> str:
    """Compute a deterministic SHA-256 digital seal chaining this row to `prev_hash`."""
    canonical_details = json.dumps(details or {}, sort_keys=True, ensure_ascii=False)
    payload = f"{prev_hash}|{actor}|{action}|{resource}|{timestamp_iso}|{canonical_details}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def append_audit_event(
    db: Session,
    *,
    actor: str,
    action: str,
    resource: str,
    details: dict[str, Any] | None = None,
) -> AuditChainEvent:
    """Append a new tamper-evident event linked mathematically to the latest event in the chain."""
    last_event = db.scalar(select(AuditChainEvent).order_by(AuditChainEvent.id.desc()))
    prev_hash = last_event.entry_hash if last_event is not None else "0" * 64
    ts_iso = datetime.now(timezone.utc).isoformat()
    safe_details = details or {}

    seal = _compute_seal(
        prev_hash=prev_hash,
        actor=actor,
        action=action,
        resource=resource,
        timestamp_iso=ts_iso,
        details=safe_details,
    )
    row = AuditChainEvent(
        actor=actor,
        action=action,
        resource=resource,
        details=safe_details,
        timestamp_iso=ts_iso,
        prev_hash=prev_hash,
        entry_hash=seal,
    )
    db.add(row)
    return row


def verify_audit_chain(db: Session) -> dict[str, Any]:
    """Recalculate every SHA-256 hash from row #1 to detect any database tampering or row deletion."""
    events = list(db.scalars(select(AuditChainEvent).order_by(AuditChainEvent.id.asc())).all())
    expected_prev = "0" * 64

    for ev in events:
        if ev.prev_hash != expected_prev:
            return {
                "valid": False,
                "checked_count": len(events),
                "broken_at_id": ev.id,
                "message": f"ALERTĂ DE SECURITATE: Lanțul de hash-uri a fost rupt înainte de evenimentul #{ev.id} (rând șters)!",
                "events": events,
            }

        recomputed = _compute_seal(
            prev_hash=ev.prev_hash,
            actor=ev.actor,
            action=ev.action,
            resource=ev.resource,
            timestamp_iso=ev.timestamp_iso,
            details=ev.details,
        )
        if recomputed != ev.entry_hash:
            return {
                "valid": False,
                "checked_count": len(events),
                "broken_at_id": ev.id,
                "message": f"ALERTĂ DE SECURITATE: Evenimentul #{ev.id} a fost modificat neautorizat în baza de date!",
                "events": events,
            }
        expected_prev = ev.entry_hash

    return {
        "valid": True,
        "checked_count": len(events),
        "broken_at_id": None,
        "message": f"Integritate 100% verificată criptografic ({len(events)} evenimente sigilate cu SHA-256).",
        "events": events,
    }
