"""Catalog of the 7 core blood biomarkers with plain-Romanian explanations and reference intervals."""
from __future__ import annotations

import io
import re
from typing import Any
from pypdf import PdfReader

BIOMARKER_CATALOG: dict[str, dict[str, Any]] = {
    "ferritin": {
        "code": "ferritin",
        "name": "Feritină (Rezerva de Fier)",
        "unit": "ng/mL",
        "ref_min": 30.0,
        "ref_max": 200.0,
        "plain_role": "Arată cât fier are corpul pus deoparte în 'depozit' (scade cu luni înainte să apară anemia clasică).",
        "aliases": [r"feritin[ăa]", r"ferritin"],
        "low_explain": "Depozitul de fier este golit — cauză frecventă de oboseală, amețeli, căderea părului și lipsă de concentrare.",
        "high_explain": "Valoare peste interval — poate apărea în inflamații sau suplimentare excesivă cu fier.",
    },
    "hemoglobin": {
        "code": "hemoglobin",
        "name": "Hemoglobină",
        "unit": "g/dL",
        "ref_min": 12.5,
        "ref_max": 16.5,
        "plain_role": "Proteina din globulele roșii care duce oxigenul de la plămâni la creier și mușchi.",
        "aliases": [r"hemoglobin[ăa]", r"\bhgb\b", r"\bhb\b"],
        "low_explain": "Sub limită (anemie): sângele transportă mai puțin oxigen, dând oboseală la efort mic și paloare.",
        "high_explain": "Peste limită: apare frecvent la deshidratare, fumat sau efort la altitudine.",
    },
    "glucose": {
        "code": "glucose",
        "name": "Glicemie bazală (Zahărul din sânge)",
        "unit": "mg/dL",
        "ref_min": 70.0,
        "ref_max": 99.0,
        "plain_role": "Măsoară nivelul zahărului din sânge dimineața pe nemâncate.",
        "aliases": [r"glicemi[ea]", r"glucoz[ăa]", r"glucose"],
        "low_explain": "Hipoglicemie (prea puțin zahăr în sânge): poate da tremurături, transpirații și slăbiciune.",
        "high_explain": "Peste 99 mg/dL pe nemâncate indică tendință spre rezistență la insulină / prediabet — merită verificată și Hemoglobina glicată (HbA1c).",
    },
    "ldl": {
        "code": "ldl",
        "name": "Colesterol LDL („Colesterolul rău”)",
        "unit": "mg/dL",
        "ref_min": 40.0,
        "ref_max": 115.0,
        "plain_role": "Fracțiunea de colesterol care, în exces, se poate depune treptat pe pereții vaselor de sânge.",
        "aliases": [r"\bldl\b", r"colesterol\s+ldl"],
        "low_explain": "Valoare scăzută — de obicei favorabilă cardiovascular.",
        "high_explain": "LDL crescut: recomandă reducerea grăsimilor trans/prăjelilor, mișcare regulată și evaluare lipidică completă.",
    },
    "tgp": {
        "code": "tgp",
        "name": "TGP / ALT (Enzima Ficatului)",
        "unit": "U/L",
        "ref_min": 5.0,
        "ref_max": 40.0,
        "plain_role": "Indicatorul principal de liniște sau suprasolicitare a celulelor ficatului.",
        "aliases": [r"\btgp\b", r"\balt\b", r"alaninaminotransferaz"],
        "low_explain": "Valoare mică fără semnificație de boală.",
        "high_explain": "Ficat suprasolicitat: apare des după analgezice/antiinflamatoare, alcool, mese grele sau ficat gras.",
    },
    "creatinine": {
        "code": "creatinine",
        "name": "Creatinină serică (Rinichi)",
        "unit": "mg/dL",
        "ref_min": 0.60,
        "ref_max": 1.20,
        "plain_role": "Arată cât de eficient filtrează și curăță rinichii sângele în fiecare zi.",
        "aliases": [r"creatinin[ăa]", r"creatinine"],
        "low_explain": "Poate apărea la masă musculară redusă.",
        "high_explain": "Peste prag: poate indica deshidratare, suplimente de creatină/proteine în exces sau filtrare renală încetinită.",
    },
    "vitamin_d": {
        "code": "vitamin_d",
        "name": "Vitamina D (25-OH)",
        "unit": "ng/mL",
        "ref_min": 30.0,
        "ref_max": 100.0,
        "plain_role": "Esentială pentru imunitate, fixarea calciului în oase, somn și energie.",
        "aliases": [r"vitamina\s*d", r"25-oh", r"colecalciferol"],
        "low_explain": "Deficit de Vitamina D (foarte comun iarna și la munca de birou): scade imunitatea și tonusul muscular.",
        "high_explain": "Exces de Vitamina D (apare aproape exclusiv la supradozare de suplimente).",
    },
}


def classify_reading(code: str, value: float) -> tuple[str, str]:
    """Return (status, plain_explanation) for one measured value."""
    meta = BIOMARKER_CATALOG[code]
    lo = float(meta["ref_min"])
    hi = float(meta["ref_max"])
    span = hi - lo

    if value < lo:
        return "low", meta["low_explain"]
    if value > hi:
        return "high", meta["high_explain"]
    # Within 10% of the lower or upper limit -> borderline warning!
    if value <= lo + 0.10 * span:
        return "borderline", f"Atenție: valoare la limita de jos ({value} {meta['unit']}, minimul fiind {lo}). {meta['low_explain']}"
    if value >= hi - 0.10 * span:
        return "borderline", f"Atenție: valoare aproape de plafonul maxim ({value} {meta['unit']}, maximul fiind {hi}). {meta['high_explain']}"
    return "normal", f"Valoare optimă în intervalul sănătos ({lo} – {hi} {meta['unit']})."


def extract_text_from_lab_pdf(pdf_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(pdf_bytes))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def parse_biomarkers_from_text(raw_text: str) -> list[dict[str, Any]]:
    """Extract recognized biomarkers and numeric values from Synevo / Regina Maria text or PDF."""
    normalized = raw_text.replace(",", ".")
    found: list[dict[str, Any]] = []

    for code, meta in BIOMARKER_CATALOG.items():
        for alias in meta["aliases"]:
            pattern = rf"(?:{alias})[^\d\n]{{0,35}}(\d+(?:\.\d+)?)"
            match = re.search(pattern, normalized, flags=re.IGNORECASE)
            if match:
                val = float(match.group(1))
                status, expl = classify_reading(code, val)
                found.append(
                    {
                        "code": code,
                        "name": meta["name"],
                        "plain_role": meta["plain_role"],
                        "value": val,
                        "unit": meta["unit"],
                        "ref_min": meta["ref_min"],
                        "ref_max": meta["ref_max"],
                        "status": status,
                        "plain_explanation": expl,
                    }
                )
                break

    return found
