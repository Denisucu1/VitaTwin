"""Lab report endpoints: 3-year demo patient loader, PDF/text lab upload, and multi-year timeline analysis."""
from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import BiomarkerReading, LabReport
from app.services.biomarker_catalog import (
    classify_reading,
    BIOMARKER_CATALOG,
    extract_text_from_lab_pdf,
    parse_biomarkers_from_text,
)
from app.services.crypto_vault import append_audit_event
from app.services.sample_patients import DEMO_PATIENTS, get_demo_patient
from app.services.trend_engine import analyze_patient_timeline, compute_report_health_score

router = APIRouter(prefix="/api/labs", tags=["labs & trends"])


def ensure_demo_profile_loaded(db: Session, profile_key: str) -> dict[str, Any]:
    """Seed the 3-year demo timeline for `profile_key` if not already in the database."""
    demo = get_demo_patient(profile_key)
    if demo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profilul demo nu există.")

    existing = db.scalars(select(LabReport).where(LabReport.patient_profile_key == profile_key)).all()
    if not existing:
        for rep_spec in demo["reports"]:
            readings_dicts: list[dict[str, Any]] = []
            for code, val in rep_spec["values"].items():
                meta = BIOMARKER_CATALOG[code]
                st, expl = classify_reading(code, float(val))
                readings_dicts.append(
                    {
                        "code": code,
                        "name": meta["name"],
                        "plain_role": meta["plain_role"],
                        "value": float(val),
                        "unit": meta["unit"],
                        "ref_min": meta["ref_min"],
                        "ref_max": meta["ref_max"],
                        "status": st,
                        "plain_explanation": expl,
                    }
                )
            score, summary = compute_report_health_score(readings_dicts)
            report = LabReport(
                patient_profile_key=profile_key,
                patient_label=demo["label"],
                lab_provider=rep_spec["lab_provider"],
                report_date=rep_spec["report_date"],
                health_score=score,
                summary=summary,
            )
            db.add(report)
            db.flush()
            for item in readings_dicts:
                db.add(BiomarkerReading(report_id=report.id, **item))

        append_audit_event(
            db,
            actor="system.seed",
            action="timeline.demo_loaded",
            resource=f"profile:{profile_key}",
            details={"reports_seeded": len(demo["reports"])},
        )
        db.commit()

    return demo


@router.get("/demo-profiles")
def list_demo_profiles() -> list[dict[str, Any]]:
    return [
        {
            "profile_key": p["profile_key"],
            "label": p["label"],
            "tagline": p["tagline"],
            "default_medications": p["default_medications"],
        }
        for p in DEMO_PATIENTS
    ]


@router.get("/timeline/{profile_key}")
def get_patient_timeline(profile_key: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    demo = get_demo_patient(profile_key)
    if demo is not None:
        ensure_demo_profile_loaded(db, profile_key)

    reports = list(
        db.scalars(
            select(LabReport)
            .options(selectinload(LabReport.readings))
            .where(LabReport.patient_profile_key == profile_key)
            .order_by(LabReport.report_date.asc())
        ).all()
    )
    if not reports:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nu există buletine pentru acest profil.")

    analysis = analyze_patient_timeline(reports)
    return {
        "profile_key": profile_key,
        "patient_label": reports[-1].patient_label,
        "default_medications": demo["default_medications"] if demo else [],
        "reports": [
            {
                "id": r.id,
                "report_date": r.report_date,
                "lab_provider": r.lab_provider,
                "health_score": r.health_score,
                "summary": r.summary,
                "readings": [
                    {
                        "code": rd.code,
                        "name": rd.name,
                        "plain_role": rd.plain_role,
                        "value": rd.value,
                        "unit": rd.unit,
                        "ref_min": rd.ref_min,
                        "ref_max": rd.ref_max,
                        "status": rd.status,
                        "plain_explanation": rd.plain_explanation,
                    }
                    for rd in r.readings
                ],
            }
            for r in reports
        ],
        **analysis,
    }


@router.post("/upload-pdf", status_code=status.HTTP_201_CREATED)
async def upload_lab_pdf(
    file: UploadFile = File(...),
    profile_key: str = Form(default="ana_sportiva"),
    report_date: str = Form(default=""),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Parse a real uploaded blood-test PDF and append it to the patient's timeline."""
    pdf_bytes = await file.read()
    if not pdf_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Fișierul PDF este gol.")

    raw_text = extract_text_from_lab_pdf(pdf_bytes)
    parsed = parse_biomarkers_from_text(raw_text)
    if not parsed:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Nu am găsit indicatori cunoscuți (Feritină, Hemoglobină, Glicemie, LDL, TGP, Creatinină, Vitamina D) în PDF.",
        )

    score, summary = compute_report_health_score(parsed)
    effective_date = report_date.strip() or date.today().isoformat()
    report = LabReport(
        patient_profile_key=profile_key,
        patient_label=f"Dosar {profile_key}",
        lab_provider=file.filename or "Buletin PDF",
        report_date=effective_date,
        health_score=score,
        summary=summary,
    )
    db.add(report)
    db.flush()
    for item in parsed:
        db.add(BiomarkerReading(report_id=report.id, **item))

    append_audit_event(
        db,
        actor="patient.upload",
        action="lab_report.uploaded_pdf",
        resource=f"report:{report.id}",
        details={"profile_key": profile_key, "markers_parsed": len(parsed), "date": effective_date},
    )
    db.commit()
    return get_patient_timeline(profile_key, db)


@router.post("/reset-demo/{profile_key}")
def reset_demo_profile(profile_key: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    db.execute(delete(LabReport).where(LabReport.patient_profile_key == profile_key))
    db.commit()
    return get_patient_timeline(profile_key, db)
