# Grievance Root-Cause Intelligence & Repeat-Complaint Prevention System

An AI-powered grievance analytics, bilingual NLP triage, root-cause clustering, geographical hotspot mapping, and preventive intervention tracking platform designed for **Madhya Pradesh Government Departments**.

---

## Key Capabilities

1. **Executive Command Dashboard**: Tracks total, resolved, pending/in-progress/escalated, and repeat complaints, resolution rate, district & department breakdowns, monthly trends, and high-priority issue alerts.
2. **Complaint Management Registry**: Full CRUD with search, multi-facet filters (district, department, status, priority, repeat flag), sorting, pagination, and automatic PII redaction.
3. **Bilingual AI Complaint Analyzer**: Supports **Hindi (Devanagari)**, **Hinglish**, and **English** text processing for department/category classification (Scikit-learn TF-IDF + Logistic Regression), keyword extraction, sentiment/urgency scoring, and cosine-similarity duplicate detection.
4. **Root Cause Intelligence**: Groups similar complaints using Agglomerative Clustering, detects recurring service-delivery problems, surfaces confidence scores and supporting complaint patterns, and explicitly labels outputs as **AI-Generated Hypotheses requiring officer verification**.
5. **Geographical Intelligence (Leaflet)**: Interactive Madhya Pradesh district map across 16 districts with Distribution Density, Hotspot Risk, Repeat Rate, and Department Overlay layers.
6. **Predictive Analytics**: Linear trend regression and momentum analysis highlighting accelerating categories, emerging risk areas, and trend alerts — strictly distinguishing **confirmed historical counts** from **AI forecast projections**.
7. **AI Officer Recommendations & Intervention Tracking**: Generates structured preventive recommendations (`Problem`, `Possible Root Cause`, `Suggested Intervention`), tracks approval/execution status, and plots pre/post-intervention complaint trends.
8. **Governance, Security & Reports**: Role-based access control (4 officer/auditor roles), automatic PII scrubbing, tamper-evident audit logs, configurable AI thresholds, and anonymized CSV/JSON report export.

---

## Project Architecture

```
├── docker-compose.yml          # PostgreSQL 16 + FastAPI backend container orchestration
├── backend/
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── app/
│   │   ├── main.py             # FastAPI application + lifespan DB seeding
│   │   ├── config.py           # Environment configuration (PostgreSQL or SQLite fallback)
│   │   ├── database.py         # SQLAlchemy 2.0 engine & session management
│   │   ├── models.py           # User, Complaint, RootCauseCluster, Intervention, AuditLog, SystemSetting
│   │   ├── schemas.py          # Pydantic v2 validation schemas
│   │   ├── security.py         # PBKDF2 password hashing, HMAC tokens, RBAC, PII scrubber, audit logging
│   │   ├── seed.py             # 230 anonymized synthetic MP grievances across 16 districts & 6 departments
│   │   ├── ai/                 # nlp.py, classifier.py, similarity.py, root_cause.py, forecasting.py, recommender.py
│   │   └── routers/            # auth.py, complaints.py, ai.py, analytics.py, interventions.py, governance.py
│   └── tests/test_api.py
└── frontend/
    ├── package.json
    ├── vite.config.js
    ├── tailwind.config.js
    └── src/
        ├── api/client.js
        ├── context/AuthContext.jsx
        ├── components/         # Layout, StatCard, StatusBadge, AiDisclaimerBanner, MpDistrictMap
        └── pages/              # All 10 pages (Login, Dashboard, Complaints, AI Analyzer, Root Cause, Districts, Predictive, Recommendations, Interventions, Reports & Settings)
```

---

## Installation & Execution

### 1. Backend Setup (Python 3.11+)

```bash
cd backend
pip install -r requirements.txt
```

**Database Configuration:**
- By default, the app runs out-of-the-box using local SQLite (`backend/data/grievance_intelligence.db`) so zero external setup is required.
- To run against **PostgreSQL**, set `DATABASE_URL` in `backend/.env` (or launch `docker compose up -d postgres`):
  ```env
  DATABASE_URL=postgresql+psycopg2://grievance_user:grievance_pass@localhost:5432/mp_grievance_db
  ```

**Start the FastAPI server:**
```bash
cd backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
API docs are available at `http://127.0.0.1:8000/docs`.

### 2. Frontend Setup (Node.js 18+)

```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

---

## Demo Officer Accounts (Synthetic Dataset)

| Role | Username | Password | Scope |
|---|---|---|---|
| State Nodal Officer (Admin) | `state.nodal` | `MpGov@2026` | Full access, settings, complaint deletion |
| District Collector (Bhopal) | `collector.bhopal` | `Bhopal@2026` | Complaint edits, intervention approvals, audit view |
| Department AI Analyst | `analyst.phe` | `Analyst@2026` | AI analysis, clustering, complaint triage |
| Governance Auditor | `auditor.gov` | `Audit@2026` | Read-only analytics, audit logs, report exports |

---

## Running Backend Tests

```bash
cd backend
python -m pytest -v
```

---

## Governance & Ethical Safeguards
- **Synthetic Data Only**: All 230 initial records use anonymized citizen tokens (`CIT-SYNTH-xxxx`).
- **PII Protection**: Phone numbers, 12-digit IDs, and email addresses are automatically redacted (`[REDACTED-PHONE]`, `[REDACTED-ID]`, `[REDACTED-EMAIL]`).
- **No Automated Punishments**: AI outputs are strictly decision-support aids and never trigger automated penalties against citizens or officers.
- **Explicit AI Labeling**: Root-cause clusters and predictive trends are clearly marked as unconfirmed model hypotheses or forecasts.
