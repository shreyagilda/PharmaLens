# PharmaLens - Healthcare Intelligence & Commercial Analytics Platform

A portfolio-grade pharmaceutical commercial analytics application: synthetic healthcare and commercial data → DuckDB → analytical SQL/Python services → FastAPI → React dashboard. Built to demonstrate brand-strategy analytics skills (patient cohorts, journeys, persistence, adherence, market share, scenario forecasting, data quality).

> **Demonstration environment using synthetic healthcare and commercial data. Not intended for clinical decision-making.** All brands, companies, patients and regions are fictional.

## Features (all nine modules are wired to the backend)
| Module | What it does |
|---|---|
| Executive Overview | KPIs with previous-period deltas, funnel, monthly trends, regional view, treatment distribution, market-share trend, auto-generated insights |
| Patient Intelligence | Cohort builder (disease, dx date, age, gender, region, treatment, programme), two-cohort comparison, inclusion/exclusion criteria, small-cell suppression, no identifiers |
| Treatment Analytics | Lines of therapy, switching matrix with denominators, persistence with configurable permissible gap, discontinuation, duration, PDC & MPR |
| Market Intelligence | Share, YoY/MoM, product mix, regional share, new starts, competitor benchmarking, correlation ≠ causation caveats |
| Forecasting & Scenarios | Transparent patient-flow engine; conservative/base/optimistic plus custom scenario; assumptions shown; *not* validated ML |
| Data Explorer | Catalogue, previews, dictionary, missing-value profiling, 18 data-quality checks, guarded read-only SQL editor |
| AI Insights | Local intent-detection assistant over approved calculations; returns period, definition, numerator/denominator, sources, caveats; refuses unknown questions; query history |
| Reports & Exports | CSV (filtered), Excel workbook, PDF executive report, generation history |
| Methodology | Metric definitions, assumptions, limitations, full data dictionary |

## Architecture
```mermaid
flowchart LR
  G[scripts/generate_data.py<br/>seeded synthetic CSVs] --> B[database/build_db.py<br/>schema.sql + indexes]
  B --> D[(DuckDB<br/>pharmalens.duckdb)]
  D --> S[Analytical services<br/>cohort · treatment · adherence · market · forecast · data_quality · assistant · reports]
  Q[sql/*.sql<br/>rx_clean · funnel · initiations] --> S
  S --> A[FastAPI /api/*<br/>Pydantic validation]
  A --> F[React + TypeScript + Vite<br/>Tailwind · Recharts · TanStack Table]
  T[Pytest<br/>100 tests] -.-> S
  T -.-> A
```

## Technology stack
React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide, React Router, TanStack Table · Python 3.11+, FastAPI, Pydantic, Pandas, NumPy, SciPy, scikit-learn · DuckDB · Pytest · openpyxl, ReportLab. No paid APIs or external services; runs comfortably on 16 GB RAM (the whole dataset is ~4 MB).

## Repository layout
```
backend/app/{api,services}   FastAPI routes and analytical services
database/                    schema.sql, build_db.py, data_dictionary.py
sql/                         analytical SQL (rx_clean view, funnel, initiations)
data/synthetic/              generated CSVs (+ data/pharmalens.duckdb)
frontend/                    React app
tests/                       pytest suite (analytics, API, invalid inputs, all endpoints)
reports/                     generated exports and history.json
docs/                        methodology.md, data_dictionary.md
scripts/                     generate_data.py, smoke_test.py
```

## Database schema
Tables: `patients`, `diagnoses`, `medical_claims`, `prescriptions`, `treatment_events`, `specialty_pharmacy`, `psp_enrolment`, `regions`, `sdoh`, `brand_market` (+ `brand_reference` master). Primary keys and indexes are defined in `database/schema.sql`. Foreign keys are enforced on reference tables (`sdoh→regions`); transactional foreign keys are **logical** so injected defects (orphan keys, duplicates) can be loaded, detected and reported rather than rejected. Full column documentation: `docs/data_dictionary.md`.

Approximate sizes: 10,000 patients · 20,000 diagnoses · 50,000 claims · ~24,000 prescriptions · 20,000 treatment events · ~14,800 specialty-pharmacy records · 3,000 PSP enrolments · 1,200 brand-market rows (24 months × 5 brands × 10 regions).

## Analytical methodology (summary)
- **`rx_clean` view** excludes invalid/duplicate/unmapped/orphan prescription rows without deleting them.
- **PDC** counts unique covered days; overlapping supply is carried forward, never double-counted. **MPR** = days' supply / period days (may exceed 1).
- **Persistence**: line-1 episodes lasting ≥ N months, configurable permissible gap (default 45 days), denominator limited to episodes with enough follow-up.
- **Switching**: transitions between brands across consecutive episodes; denominator = closed episodes of the from-brand; same-brand restarts are re-initiations.
- **Forecast**: `active[t] = active[t-1] + initiations[t] − active[t-1]·attrition`; attrition scaled by chosen persistence. Assumption-based scenarios only.
Full details: [`docs/methodology.md`](docs/methodology.md) (also in the app under Methodology).

## Installation & execution
```bash
# 1) Backend
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                      # optional
python scripts/generate_data.py                           # seeded CSVs (seed=42, reproducible)
python database/data_dictionary.py                        # docs/data_dictionary.md
python database/build_db.py                               # builds data/pharmalens.duckdb
uvicorn backend.app.main:app --reload --port 8000

# 2) Frontend (new terminal)
cd frontend && npm install && npm run dev                 # http://localhost:5173
```
Shortcuts: `make setup data db api web test`. API docs: http://localhost:8000/docs. Production frontend build: `cd frontend && npm run build`.

## Tests
```bash
python -m pytest tests -q          # 100 tests
python scripts/smoke_test.py       # against a running API; hits every GET endpoint
cd frontend && npm run typecheck && npm run build
```
Coverage: cohort construction, diagnosed/treated counts, initiation, switching, PDC/MPR (overlaps, gaps, edge cases), persistence (monotonic in gap), forecast arithmetic and scenario ordering, market-share calculations (cross-checked against independent SQL), data-quality checks (exact injected-defect counts), SQL-injection/unsafe-query rejection, invalid API inputs, exports (CSV/Excel/PDF), every GET endpoint.

## Example questions for AI Insights
How many patients initiated treatment last quarter? · Which therapy has better persistence? · Which region has the highest patient growth? · What is the current brand market share? · Explain the data-quality limitations. · Compare PDC and MPR.

## Screenshots
Run the app and save captures into `docs/screenshots/` (Overview, Patient Intelligence, Treatment, Forecasting, Data Explorer, AI Insights), then reference them here.

## Screenshots

### Executive Overview
![Executive Overview](screenshots/Screenshot%20(1).png)
![Executive Overview - Trends](screenshots/Screenshot%20(2).png)

### Patient Intelligence
![Patient Intelligence](screenshots/Screenshot%20(4).png)

### Market Intelligence
![Market Intelligence](screenshots/Screenshot%20(5).png)

### Data Explorer
![Data Explorer](screenshots/Screenshot%20(6).png)

### AI Insights
![AI Insights](screenshots/Screenshot%20(7).png)

## Limitations
- Synthetic data: relationships are plausible but not clinically validated; two demonstration indications only.
- 24-month window is left-censored: pre-2023 history is unobserved, so early-2023 active counts ramp up and "existing patients" are identified from initiation events dated before 2023.
- Brand persistence/adherence comparisons are descriptive and not risk-adjusted; patient and market tables are independent synthetic sources.
- Forecasts are assumption-based scenario arithmetic, not statistical or ML models; they ignore seasonality and competitive events.
- AI Insights covers six approved intents; anything else is declined. Query history is in-memory; report history is a JSON file.
- SQL editor safety relies on a keyword validator **and** a read-only DuckDB connection with external access disabled; it is for a local demo, not a hardened multi-tenant service.
- Browser screenshots are not auto-generated.


## Market Access Evidence Workspace

The **Pricing & Reimbursement Intelligence** workspace is available at `/access` in the frontend.

### Capabilities
- Separate SQLite evidence store for pricing observations, reimbursement evidence, payer policies, sources and extracted findings.
- Country/product filters and provenance-aware research tables.
- PDF text extraction into candidate pricing, reimbursement and payer excerpts, retaining page numbers.
- Human review workflow: pending, verified, rejected and needs update.
- API endpoints under `/api/access/*`.

### Data integrity
The initial access records are **fictional demonstration records** and are explicitly marked `synthetic_demo`. They must not be presented as actual pharmaceutical prices, payer policies or HTA decisions. Uploaded PDF excerpts are extracted using deterministic text matching; extraction is not an LLM and does not verify the truth of a statement. A reviewer must inspect the cited source page before marking an excerpt verified.

The access workspace uses `data/access_research.sqlite3` by default. Set `PHARMALENS_ACCESS_DB` to change its location. This evidence store is separate from the read-only DuckDB analytics database used by the existing commercial analytics modules.

### Run locally
Install backend dependencies with `pip install -r requirements.txt`, then run `uvicorn backend.app.main:app --reload` from the repository root. In another terminal, run `cd frontend && npm install && npm run dev`. The Vite development server proxies `/api` to the backend (see `vite.config.ts`).

### Verification
Run `python -m pytest tests -q` from the repository root. Run `cd frontend && npm run typecheck && npm run build` to verify the frontend.
