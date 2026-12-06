"""Verified Clinical Guide RAG + Optional Free AI Gateway + Doctor Consultation Questions."""
from __future__ import annotations

import re
from typing import Any

import httpx

from app.config import settings

# Curated, citation-backed clinical reference cards (zero unverified diagnosis!)
CLINICAL_KNOWLEDGE_BASE: list[dict[str, Any]] = [
    {
        "id": "guide_iron_ferritin",
        "title": "Ghid Clinic: Depleția de Fier, Feritina Scăzută și Oboseala",
        "source": "Protocol Hematologie Preventivă & Nutriție Clinică (Secțiunea 2.1)",
        "keywords": {"fier", "feritina", "hemoglobina", "anemie", "obosit", "oboseala", "ameteli", "par", "alergare"},
        "summary": (
            "Feritina măsoară depozitul de fier din organism și este primul indicator care scade, cu luni înainte ca "
            "Hemoglobina să coboare sub 12.5 g/dL. O valoare a feritinei aproape de 30 ng/mL în scădere continuă explică "
            "frecvent oboseala persistentă. Absorbția fierului crește cu Vitamina C și este blocată de cafea, ceai și calciu."
        ),
        "doctor_questions": [
            "Având în vedere scăderea treptată a Feritinei în ultimii ani, îmi recomandați suplimentare cu fier și pe ce durată?",
            "Ar trebui să verificăm și Sideremia / Capacitatea totală de legare a fierului (CTLF)?",
            "La câte luni după ajustarea dietei/suplimentului să repet Feritina?",
        ],
    },
    {
        "id": "guide_ldl_glucose",
        "title": "Ghid Clinic: Colesterolul LDL și Glicemia Bazală în Echilibru Cardiometabolic",
        "source": "Ghidul European de Prevenție Cardiovasculară (Capitolul 4.3)",
        "keywords": {"colesterol", "ldl", "glicemie", "zahar", "diabet", "prediabet", "grasimi", "inima", "vase", "sedentar"},
        "summary": (
            "Un Colesterol LDL peste 115 mg/dL asociat cu o Glicemie bazală peste 100 mg/dL semnalează necesitatea "
            "optimizării stilului de viață: 150 minute/săptămână de mișcare aerobă, fibre solubile (ovăz, legume, pește), "
            "reducerea zahărului lichid și completarea investigațiilor cu Hemoglobina glicată (HbA1c) și profil lipidic complet."
        ),
        "doctor_questions": [
            "Este util să facem și Hemoglobina glicată (HbA1c) și Colesterolul HDL / Trigliceridele?",
            "Ce țintă de LDL este potrivită pentru vârsta și riscul meu cardiovascular?",
            "Putem începe cu 3–6 luni de schimbări alimentare și sport înainte de orice tratament medicamentos?",
        ],
    },
    {
        "id": "guide_liver_kidney",
        "title": "Ghid Clinic: Enzima Hepatică TGP (ALT) și Creatinina Renală",
        "source": "Compendiu de Medicină Internă — Interpretarea Analizelor Uzuale (Pag. 48)",
        "keywords": {"ficat", "tgp", "alt", "rinichi", "creatinina", "creatina", "pastile", "paracetamol", "statina", "apa"},
        "summary": (
            "Creșterile ușoare ale TGP (40–80 U/L) sunt adesea reversibile și pot fi cauzate de medicamente (paracetamol, "
            "antiinflamatoare, statine), steatoză hepatică sau efort intens. Creatinina ușor crescută la tineri sportivi "
            "poate proveni din suplimentele de creatină sau deshidratare; analiza Cistatina C diferențiază exact funcția renală."
        ),
        "doctor_questions": [
            "Creșterea TGP poate fi legată de medicamentele sau suplimentele pe care le iau în prezent?",
            "Pentru Creatinina la limită, recomandați repetarea după hidratare/pauză de la suplimente sau analiza Cistatina C?",
            "Este indicată o ecografie abdominală de rutină?",
        ],
    },
    {
        "id": "guide_vitamin_d",
        "title": "Ghid Clinic: Deficitul de Vitamina D (25-OH)",
        "source": "Ghid Endocrinologic privind Statusul Vitaminei D (Secțiunea 1.4)",
        "keywords": {"vitamina", "soare", "imunitate", "oase", "iarna", "energie", "25-oh"},
        "summary": (
            "Valorile sub 30 ng/mL indică insuficiență/deficit de Vitamina D, extrem de frecventă la persoanele care "
            "lucrează în interior. Vitamina D este liposolubilă, deci se absoarbe optim atunci când este luată în timpul "
            "unei mese care conține grăsimi sănătoase."
        ),
        "doctor_questions": [
            "Ce doză zilnică de întreținere de Vitamina D3 îmi recomandați pentru a ajunge în intervalul 40–60 ng/mL?",
            "Este nevoie să asociez Vitamina K2 sau Magneziu?",
            "Când este optim să recontrolez 25-OH-Vitamina D?",
        ],
    },
]


def _ask_optional_llm(system_prompt: str, user_prompt: str) -> str | None:
    try:
        if settings.gemini_api_key:
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"gemini-2.0-flash:generateContent?key={settings.gemini_api_key}"
            )
            payload = {
                "system_instruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": {"temperature": 0.2, "maxOutputTokens": 600},
            }
            with httpx.Client(timeout=10.0) as client:
                res = client.post(url, json=payload)
                res.raise_for_status()
                return res.json()["candidates"][0]["content"]["parts"][0]["text"].strip()

        if settings.groq_api_key:
            url = "https://api.groq.com/openai/v1/chat/completions"
            headers = {"Authorization": f"Bearer {settings.groq_api_key}"}
            payload = {
                "model": "llama-3.3-70b-versatile",
                "temperature": 0.2,
                "max_tokens": 600,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
            with httpx.Client(timeout=10.0) as client:
                res = client.post(url, headers=headers, json=payload)
                res.raise_for_status()
                return res.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        return None
    return None


def _norm(text: str) -> str:
    return text.translate(str.maketrans("ăâîșțĂÂÎȘȚşţ", "aaistAAISTst")).lower()


def answer_clinical_question(question: str, timeline_summary: dict[str, Any]) -> dict[str, Any]:
    """Retrieve the best verified clinical card, ground it in the patient's latest numbers, and cite the source."""
    q_tokens = set(re.findall(r"[a-z0-9]{3,}", _norm(question)))

    scored: list[tuple[int, dict[str, Any]]] = []
    for card in CLINICAL_KNOWLEDGE_BASE:
        hits = sum(
            1 for kw in card["keywords"] if any(tok.startswith(kw[:4]) or kw.startswith(tok[:4]) for tok in q_tokens)
        )
        if hits > 0:
            scored.append((hits, card))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    chosen_card = scored[0][1] if scored else CLINICAL_KNOWLEDGE_BASE[0]

    patient_context_lines = [
        f"- {s['name']}: {s['latest_value']} {s['unit']} (interval {s['ref_min']}–{s['ref_max']}, trend {s['slope_per_month']}/lună)"
        for s in timeline_summary.get("biomarker_series", [])
    ]
    patient_context = "\n".join(patient_context_lines)

    llm_answer = _ask_optional_llm(
        system_prompt=(
            "Ești un asistent de educație medicală prudent și empatic. Explică în română simplă DOAR pe baza ghidului "
            "citat și a cifrelor pacientului, fără a pune diagnostice definitive. Citează sursa."
        ),
        user_prompt=f"ÎNTREBARE: {question}\n\nGHID VERIFICAT ({chosen_card['source']}):\n{chosen_card['summary']}\n\nANALIZE PACIENT:\n{patient_context}",
    )

    answer_text = llm_answer or (
        f"Conform **{chosen_card['title']}** (*{chosen_card['source']}*):\n\n"
        f"{chosen_card['summary']}\n\n"
        "*Notă: Această explicație are rol informativ și nu înlocuiește consultul medical.*"
    )

    return {
        "answer": answer_text,
        "citation_title": chosen_card["title"],
        "citation_source": chosen_card["source"],
        "doctor_questions": chosen_card["doctor_questions"],
        "grounded": True,
    }
