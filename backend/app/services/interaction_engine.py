"""Deterministic Medication, Supplement & Blood-Test Interference Engine."""
from __future__ import annotations

from typing import Any

SUBSTANCE_CATALOG: list[dict[str, str]] = [
    {"id": "iron_supplement", "name": "Supliment de Fier", "category": "mineral"},
    {"id": "calcium_supplement", "name": "Calciu / Lactate", "category": "mineral"},
    {"id": "coffee", "name": "Cafea / Ceai Negru (dimineața)", "category": "food"},
    {"id": "vitamin_d_supp", "name": "Vitamina D3", "category": "vitamin"},
    {"id": "creatine", "name": "Creatină (Supliment sală)", "category": "supplement"},
    {"id": "ibuprofen", "name": "Ibuprofen (Nurofen)", "category": "medication"},
    {"id": "aspirin", "name": "Aspirină (Acid acetilsalicilic)", "category": "medication"},
    {"id": "paracetamol", "name": "Paracetamol", "category": "medication"},
    {"id": "statin", "name": "Statină (Atorvastatină / Rosuvastatină - colesterol)", "category": "medication"},
    {"id": "grapefruit", "name": "Suc de Grapefruit", "category": "food"},
]

# Pairwise collisions: (item_a, item_b, severity, title, explanation, action_advice)
_PAIR_CONFLICTS: list[tuple[str, str, str, str, str, str]] = [
    (
        "iron_supplement",
        "coffee",
        "warning",
        "Cafeaua blochează absorbția Fierului cu până la 60%",
        "Taninurile și polifenolii din cafea/ceai leagă fierul în stomac și nu îl mai lasă să treacă în sânge (de aceea Feritina rămâne jos chiar dacă iei pastile!).",
        "Ia suplimentul de Fier cu apă și puțină Vitamina C, la cel puțin 2 ore distanță de cafea.",
    ),
    (
        "iron_supplement",
        "calcium_supplement",
        "warning",
        "Calciul și Fierul concurează pe aceeași 'ușă' de absorbție",
        "Luate la aceeași masă, calciul blochează absorbția fierului.",
        "Ia Fierul dimineața și Calciul / lactatele la prânz sau seara.",
    ),
    (
        "ibuprofen",
        "aspirin",
        "critical",
        "Risc dublu gastric + anularea protecției cardiace a Aspirinei",
        "Ibuprofenul luat împreună cu Aspirina crește semnificativ riscul de iritație/sângerare gastrică și poate împiedica efectul antiagregant al aspirinei.",
        "Nu le asocia fără acordul medicului; discută un protector gastric sau o alternativă analgezică.",
    ),
    (
        "statin",
        "grapefruit",
        "critical",
        "Grapefruit-ul blochează enzima care elimină Statina din corp",
        "Sucul de grapefruit oprește enzima CYP3A4 din intestin/ficat, făcând ca doza de statină din sânge să crească periculos (risc de dureri musculare și creștere TGP).",
        "Evită complet sucul de grapefruit pe durata tratamentului cu statine.",
    ),
    (
        "ibuprofen",
        "paracetamol",
        "info",
        "Asociere frecventă analgezică — atenție la dozajul cumulativ",
        "Au mecanisme diferite (rinichi vs. ficat), dar folosirea repetată zile la rând cere hidratare și respectarea dozelor maxime zilnice.",
        "Folosește doar pe termen scurt și evită alcoolul simultan cu Paracetamolul.",
    ),
]

# Lab sheet interferences: (substance_id, biomarker_code, effect_direction, explanation)
_LAB_INTERFERENCES: list[tuple[str, str, str, str]] = [
    (
        "creatine",
        "creatinine",
        "crește fals",
        "Suplimentul de Creatină se transformă natural în creatinină — poate face Creatinina să pară peste limită pe buletin fără ca rinichii să fie bolnavi!",
    ),
    (
        "paracetamol",
        "tgp",
        "poate crește",
        "Paracetamolul este procesat de ficat; luat în zilele dinaintea recoltării, poate ridica temporar enzima hepatică TGP (ALT).",
    ),
    (
        "statin",
        "tgp",
        "poate crește ușor",
        "Statinele acționează în ficat pentru a scădea colesterolul LDL și pot da o creștere ușoară a TGP — de aceea TGP se monitorizează periodic.",
    ),
    (
        "ibuprofen",
        "creatinine",
        "poate crește ușor",
        "Antiinflamatoarele (Ibuprofen) reduc temporar fluxul sanguin renal, mai ales dacă ești deshidratat la recoltare.",
    ),
]


def evaluate_interactions(selected_ids: list[str], latest_biomarkers: dict[str, Any] | None = None) -> dict[str, Any]:
    """Check selected medications/supplements/foods for pairwise conflicts and lab-result distortions."""
    chosen = set(selected_ids)
    name_map = {item["id"]: item["name"] for item in SUBSTANCE_CATALOG}
    markers = latest_biomarkers or {}

    pair_alerts: list[dict[str, Any]] = []
    for a, b, severity, title, expl, advice in _PAIR_CONFLICTS:
        if a in chosen and b in chosen:
            pair_alerts.append(
                {
                    "item_a": name_map.get(a, a),
                    "item_b": name_map.get(b, b),
                    "severity": severity,
                    "title": title,
                    "explanation": expl,
                    "advice": advice,
                }
            )

    lab_alerts: list[dict[str, Any]] = []
    for sub_id, marker_code, direction, expl in _LAB_INTERFERENCES:
        if sub_id in chosen:
            marker_info = markers.get(marker_code)
            is_currently_flagged = bool(marker_info and marker_info.get("latest_status") in ("high", "borderline"))
            lab_alerts.append(
                {
                    "substance": name_map.get(sub_id, sub_id),
                    "biomarker_code": marker_code,
                    "biomarker_name": marker_info["name"] if marker_info else marker_code.upper(),
                    "direction": direction,
                    "matches_patient_abnormality": is_currently_flagged,
                    "explanation": expl,
                }
            )

    return {
        "selected_count": len(chosen),
        "pair_conflicts": pair_alerts,
        "lab_interferences": lab_alerts,
    }
