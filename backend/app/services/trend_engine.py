"""Multi-Year Time-Series Trend Regression & Cross-Biomarker Clinical Pattern Engine."""
from __future__ import annotations

from datetime import date
from typing import Any

from app.services.biomarker_catalog import BIOMARKER_CATALOG


def _parse_iso_days(iso_str: str) -> float:
    try:
        parts = [int(x) for x in iso_str[:10].split("-")]
        return float(date(parts[0], parts[1], parts[2]).toordinal())
    except Exception:
        return 0.0


def _linear_slope_per_month(points: list[tuple[str, float]]) -> float:
    """Ordinary least-squares linear regression slope expressed in units per 30.44-day month."""
    if len(points) < 2:
        return 0.0
    xs = [_parse_iso_days(dt) / 30.4375 for dt, _ in points]
    ys = [val for _, val in points]
    mean_x = sum(xs) / len(xs)
    mean_y = sum(ys) / len(ys)
    denom = sum((x - mean_x) ** 2 for x in xs)
    if denom < 1e-6:
        return 0.0
    numer = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    return numer / denom


def compute_report_health_score(readings: list[dict[str, Any]]) -> tuple[int, str]:
    """Compute a 0..100 health snapshot score for a single report."""
    penalties = 0
    abnormal = 0
    borderline = 0
    for r in readings:
        if r["status"] in ("low", "high"):
            penalties += 14
            abnormal += 1
        elif r["status"] == "borderline":
            penalties += 7
            borderline += 1

    score = max(20, min(100, 100 - penalties))
    if abnormal == 0 and borderline == 0:
        return score, "Toți indicatorii măsurați sunt în zona optimă."
    return (
        score,
        f"Scor buletin {score}/100: {abnormal} valori în afara limitelor și {borderline} valori la limită.",
    )


def analyze_patient_timeline(reports: list[Any]) -> dict[str, Any]:
    """Build multi-year biomarker series, 6-month mathematical projections, and cross-biomarker alerts."""
    ordered_reports = sorted(reports, key=lambda r: r.report_date)
    by_code: dict[str, list[tuple[str, float, str]]] = {}

    for rep in ordered_reports:
        for rd in rep.readings:
            by_code.setdefault(rd.code, []).append((rep.report_date, float(rd.value), rd.status))

    series_list: list[dict[str, Any]] = []
    latest_map: dict[str, dict[str, Any]] = {}
    early_warnings: list[dict[str, Any]] = []

    for code, meta in BIOMARKER_CATALOG.items():
        pts = by_code.get(code, [])
        if not pts:
            continue

        slope_month = _linear_slope_per_month([(d, v) for d, v, _ in pts])
        latest_date, latest_val, latest_status = pts[-1]
        projected_6m = max(0.0, round(latest_val + slope_month * 6.0, 2))

        lo = float(meta["ref_min"])
        hi = float(meta["ref_max"])
        trend_alert = ""
        months_to_breach: float | None = None

        if lo <= latest_val <= hi:
            if slope_month < -0.05 and projected_6m < lo:
                months_to_breach = round((latest_val - lo) / abs(slope_month), 1)
                trend_alert = (
                    f"Deși azi valoarea ({latest_val} {meta['unit']}) încă pare 'verde', scade cu ~{abs(round(slope_month, 2))} "
                    f"{meta['unit']}/lună. În acest ritm, în ~{months_to_breach} luni coboară sub limita minimă ({lo})!"
                )
            elif slope_month > 0.05 and projected_6m > hi:
                months_to_breach = round((hi - latest_val) / slope_month, 1)
                trend_alert = (
                    f"Azi valoarea ({latest_val} {meta['unit']}) e încă sub plafon, dar urcă cu ~{round(slope_month, 2)} "
                    f"{meta['unit']}/lună și ar depăși limita maximă ({hi}) în ~{months_to_breach} luni!"
                )

        if trend_alert:
            early_warnings.append(
                {
                    "severity": "warning",
                    "title": f"Tendință ascunsă pe {meta['name']}",
                    "explanation": trend_alert,
                }
            )

        item = {
            "code": code,
            "name": meta["name"],
            "plain_role": meta["plain_role"],
            "unit": meta["unit"],
            "ref_min": lo,
            "ref_max": hi,
            "latest_value": latest_val,
            "latest_status": latest_status,
            "slope_per_month": round(slope_month, 3),
            "projected_6m_value": projected_6m,
            "months_until_out_of_range": months_to_breach,
            "trend_alert": trend_alert,
            "history": [{"date": d, "value": v, "status": st} for d, v, st in pts],
        }
        series_list.append(item)
        latest_map[code] = item

    # Cross-Biomarker Clinical Correlations (connecting 2+ markers together!)
    correlations: list[dict[str, Any]] = list(early_warnings)

    fer = latest_map.get("ferritin")
    hgb = latest_map.get("hemoglobin")
    if fer and hgb and fer["slope_per_month"] < -1.0 and hgb["slope_per_month"] < -0.02:
        correlations.append(
            {
                "severity": "critical",
                "title": "Corelație Clinică: Epuizare latentă a depozitelor de Fier (Feritină ↓ + Hemoglobină ↓)",
                "explanation": (
                    " Atât rezerva de fier (Feritina), cât și Hemoglobina scad simultan de la un an la altul. "
                    "Acesta este tiparul clasic de anemie feriprivă în formare, chiar înainte ca buletinul standard să pună roșu!"
                ),
            }
        )

    glu = latest_map.get("glucose")
    ldl = latest_map.get("ldl")
    vitd = latest_map.get("vitamin_d")
    if glu and ldl and (glu["latest_value"] >= 100 or glu["slope_per_month"] > 0.3) and ldl["latest_value"] > 115:
        correlations.append(
            {
                "severity": "critical",
                "title": "Corelație Cardiometabolică: Colesterol LDL crescut + Glicemie în urcare",
                "explanation": (
                    "Creșterea simultană a zahărului bazal și a colesterolului LDL indică stres metabolic asociat "
                    "sedentarismului și alimentației; intervenția timpurie prin mișcare și somn are impact major."
                ),
            }
        )

    if vitd and vitd["latest_value"] < 30:
        correlations.append(
            {
                "severity": "warning",
                "title": "Deficit de Vitamina D cu impact pe energie și imunitate",
                "explanation": (
                    f"Vitamina D este la {vitd['latest_value']} ng/mL (sub pragul optim de 30 ng/mL), ceea ce poate amplifica starea de oboseală."
                ),
            }
        )

    tgp = latest_map.get("tgp")
    if tgp and tgp["latest_value"] > 40:
        correlations.append(
            {
                "severity": "warning",
                "title": "Suprasolicitare Hepatică (TGP / ALT peste 40 U/L)",
                "explanation": (
                    f"Enzima hepatică TGP a ajuns la {tgp['latest_value']} U/L. Verifică în tab-ul de Pastile dacă un tratament sau analgezic a contribuit la această creștere!"
                ),
            }
        )

    latest_score = ordered_reports[-1].health_score if ordered_reports else 100
    return {
        "reports_count": len(ordered_reports),
        "latest_health_score": latest_score,
        "biomarker_series": series_list,
        "clinical_correlations": correlations,
    }
