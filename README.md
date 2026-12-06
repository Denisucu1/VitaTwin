# 🧬 VitaTwin — Digital Health Twin & Zero-Trust Clinical Portal

**Multi-year blood biomarker regression engine, drug-supplement-lab interaction analyzer, citation-grounded clinical RAG, 20-minute expiring QR doctor sharing, AES/Fernet field encryption, and SHA-256 tamper-evident audit chain.**

---

## ✨ Key Highlights

1. **Multi-Year Trend Regression & Early Depletion Warnings (`trend_engine.py`):**
   Applies ordinary least-squares linear regression across yearly lab reports (`2024 -> 2025 -> 2026`) to project values 6 months ahead—catching steep drops (e.g., falling Ferritin approaching anemia) *before* single-report reference ranges turn red.
2. **Medication, Supplement & Lab-Interference Radar (`interaction_engine.py`):**
   Flags both pairwise collisions (e.g., *Iron + Coffee/Calcium*, *Statin + Grapefruit*, *Ibuprofen + Aspirin*) and substances that distort blood tests (e.g., *Creatine* elevating serum Creatinine or *Paracetamol/Statins* nudging liver `TGP/ALT`).
3. **Grounded Clinical Guide RAG (`clinical_rag.py`):**
   Answers patient questions strictly from curated clinical protocols with source citations and prepares 3 targeted questions for the physician visit.
4. **Zero-Trust Security Architecture (`crypto_vault.py`):**
   - **Field-Level Encryption (`AES / Fernet`):** Sensitive patient notes are stored strictly as encrypted ciphertext (`gAAAAA...`) at rest in SQL.
   - **20-Minute Expiring QR Doctor Portal:** Generates a scannable QR code granting temporary read-only access without requiring doctor registration, with 1-click instant revocation.
   - **Tamper-Evident `SHA-256` Hash Chain:** Every access event hashes the previous event's digest so any unauthorized SQL modification or deletion is detected immediately.

---

## 🚀 Quick Start

### Instant Local Mode (Zero Docker Required)
```powershell
# 1. Start Backend (http://127.0.0.1:8001)
cd backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001

# 2. Start Frontend (http://localhost:5174)
cd frontend
npm install
npm run dev
```

### Full Docker Stack (`PostgreSQL 16 + pgvector` + `Redis 7` + `Nginx`)
```bash
docker compose up --build
```
