"""Three realistic 3-year patient timelines (2024 -> 2025 -> 2026) for instant 1-click demos."""
from __future__ import annotations

from typing import Any

DEMO_PATIENTS: list[dict[str, Any]] = [
    {
        "profile_key": "ana_sportiva",
        "label": "Ana (23 ani — Studentă & Alergătoare)",
        "tagline": "Toate analizele par 'în limite' pe hârtie, dar Feritina se prăbușește de 2 ani spre anemie!",
        "default_medications": ["iron_supplement", "coffee", "calcium_supplement"],
        "reports": [
            {
                "report_date": "2024-03-15",
                "lab_provider": "Synevo Brașov",
                "values": {
                    "ferritin": 96.0,
                    "hemoglobin": 14.2,
                    "glucose": 84.0,
                    "ldl": 88.0,
                    "tgp": 18.0,
                    "creatinine": 0.78,
                    "vitamin_d": 42.0,
                },
            },
            {
                "report_date": "2025-03-18",
                "lab_provider": "Synevo Brașov",
                "values": {
                    "ferritin": 58.0,
                    "hemoglobin": 13.3,
                    "glucose": 86.0,
                    "ldl": 91.0,
                    "tgp": 19.0,
                    "creatinine": 0.80,
                    "vitamin_d": 35.0,
                },
            },
            {
                "report_date": "2026-03-20",
                "lab_provider": "Regina Maria",
                "values": {
                    "ferritin": 32.0,
                    "hemoglobin": 12.6,
                    "glucose": 85.0,
                    "ldl": 89.0,
                    "tgp": 20.0,
                    "creatinine": 0.79,
                    "vitamin_d": 26.0,
                },
            },
        ],
    },
    {
        "profile_key": "alex_dev",
        "label": "Alex (27 ani — Programator Remote)",
        "tagline": "Muncă de birou: Vitamina D scăzută + creștere constantă pe Colesterol LDL și Glicemie.",
        "default_medications": ["creatine", "coffee"],
        "reports": [
            {
                "report_date": "2024-04-10",
                "lab_provider": "Regina Maria",
                "values": {
                    "ferritin": 115.0,
                    "hemoglobin": 15.1,
                    "glucose": 89.0,
                    "ldl": 101.0,
                    "tgp": 26.0,
                    "creatinine": 0.96,
                    "vitamin_d": 33.0,
                },
            },
            {
                "report_date": "2025-04-12",
                "lab_provider": "Regina Maria",
                "values": {
                    "ferritin": 112.0,
                    "hemoglobin": 15.0,
                    "glucose": 96.0,
                    "ldl": 114.0,
                    "tgp": 34.0,
                    "creatinine": 1.12,
                    "vitamin_d": 24.0,
                },
            },
            {
                "report_date": "2026-04-14",
                "lab_provider": "Synevo",
                "values": {
                    "ferritin": 110.0,
                    "hemoglobin": 14.9,
                    "glucose": 105.0,
                    "ldl": 134.0,
                    "tgp": 43.0,
                    "creatinine": 1.24,
                    "vitamin_d": 17.0,
                },
            },
        ],
    },
    {
        "profile_key": "elena_senior",
        "label": "Elena (61 ani — Tratament Cardiovascular & Antiinflamatoare)",
        "tagline": "Ficat suprasolicitat (TGP mărit) și interacțiuni între tratamentul de colesterol și analgezice.",
        "default_medications": ["statin", "ibuprofen", "aspirin", "grapefruit"],
        "reports": [
            {
                "report_date": "2024-02-20",
                "lab_provider": "MedLife",
                "values": {
                    "ferritin": 78.0,
                    "hemoglobin": 13.4,
                    "glucose": 95.0,
                    "ldl": 142.0,
                    "tgp": 28.0,
                    "creatinine": 0.89,
                    "vitamin_d": 29.0,
                },
            },
            {
                "report_date": "2025-02-22",
                "lab_provider": "MedLife",
                "values": {
                    "ferritin": 74.0,
                    "hemoglobin": 13.2,
                    "glucose": 101.0,
                    "ldl": 118.0,
                    "tgp": 41.0,
                    "creatinine": 1.04,
                    "vitamin_d": 27.0,
                },
            },
            {
                "report_date": "2026-02-25",
                "lab_provider": "MedLife",
                "values": {
                    "ferritin": 72.0,
                    "hemoglobin": 13.0,
                    "glucose": 107.0,
                    "ldl": 98.0,
                    "tgp": 56.0,
                    "creatinine": 1.19,
                    "vitamin_d": 25.0,
                },
            },
        ],
    },
]


def get_demo_patient(profile_key: str) -> dict[str, Any] | None:
    for item in DEMO_PATIENTS:
        if item["profile_key"] == profile_key:
            return item
    return None
