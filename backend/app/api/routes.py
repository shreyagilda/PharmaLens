from datetime import date
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from ..services import overview, treatment, data_quality, explorer

router = APIRouter(prefix="/api")
DISCLAIMER = "Demonstration environment using synthetic healthcare and commercial data. Not intended for clinical decision-making."

def _guard(fn, *a):
    try: return fn(*a)
    except ValueError as e: raise HTTPException(status_code=422, detail=str(e))

Start = Query(date(2024, 1, 1), description="Period start (YYYY-MM-DD)")
End = Query(date(2024, 12, 31), description="Period end (YYYY-MM-DD)")

@router.get("/health")
def health(): return {"status": "ok", "disclaimer": DISCLAIMER}

@router.get("/overview/kpis")
def kpis(start: date = Start, end: date = End): return _guard(overview.kpis_with_comparison, start, end)
@router.get("/overview/trends")
def trends(): return overview.monthly_trends()
@router.get("/overview/funnel")
def funnel(start: date = Start, end: date = End): return _guard(overview.funnel, start, end)
@router.get("/overview/regional")
def regional(start: date = Start, end: date = End): return _guard(overview.regional, start, end)
@router.get("/overview/treatment-distribution")
def tdist(start: date = Start, end: date = End): return _guard(overview.treatment_distribution, start, end)
@router.get("/overview/market-share-trend")
def mst(): return overview.market_share_trend()
@router.get("/overview/insights")
def insights(start: date = Start, end: date = End): return _guard(overview.insights, start, end)

@router.get("/treatment/persistence")
def persistence(gap: int = Query(45, ge=0, le=365), months: int = Query(6, ge=1, le=24)):
    return {"permissible_gap_days": gap, "months": months, "rows": _guard(treatment.persistence, gap, months).to_dict("records"),
            "definition": "Share of line-1 episodes continuing >= N months; denominator limited to episodes with enough follow-up."}
@router.get("/treatment/switching")
def switching(gap: int = Query(45, ge=0, le=365)):
    r = _guard(treatment.switching, gap)
    return {"matrix": r["matrix"].to_dict(), "pct": r["pct"].to_dict(), "denominator": r["denominator"].to_dict(),
            "definition": "Percent of closed (non-censored) episodes of the from-brand followed by a different brand."}
@router.get("/treatment/lines")
def lines(gap: int = Query(45, ge=0, le=365)): return _guard(treatment.lines_of_therapy, gap).to_dict()

@router.get("/data-quality")
def dq(): return data_quality.run_checks()

@router.get("/explorer/catalogue")
def catalogue(): return explorer.catalogue()
@router.get("/explorer/preview/{table}")
def preview(table: str, limit: int = Query(20, ge=1, le=200)): return _guard(explorer.preview, table, limit)
@router.get("/explorer/missing/{table}")
def missing(table: str): return _guard(explorer.profile_missing, table)
@router.get("/explorer/examples")
def examples(): return explorer.EXAMPLES

class SQLRequest(BaseModel):
    sql: str = Field(..., min_length=1, max_length=5000)

@router.post("/explorer/query")
def run_sql(req: SQLRequest):
    try: return explorer.run_query(req.sql)
    except explorer.UnsafeQuery as e: raise HTTPException(status_code=400, detail=str(e))

# ---- market, forecast, assistant ----
from ..services import market, forecast, assistant, access

@router.get("/market/summary")
def market_summary(start: date = Start, end: date = End): return _guard(market.summary, start, end)
@router.get("/market/trend")
def market_trend(): return market.share_trend_with_growth()

@router.get("/forecast")
def forecast_ep(horizon: int = Query(12, ge=1, le=36), init_growth_pct: float | None = Query(None), persistence_pct: float | None = Query(None),
                discontinuation_rate_pct: float | None = Query(None), market_growth_pct: float | None = Query(None)):
    custom = None
    if any(v is not None for v in (init_growth_pct, persistence_pct, discontinuation_rate_pct, market_growth_pct)):
        custom = _guard(lambda: forecast.ForecastParams(init_growth_pct or 0.0, persistence_pct, discontinuation_rate_pct, market_growth_pct or 0.0, horizon))
    return forecast.scenarios(horizon, custom)

class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=300)

@router.post("/insights/ask")
def ask(req: AskRequest): return assistant.ask(req.question)
@router.get("/insights/history")
def history(): return list(assistant.HISTORY)
@router.get("/insights/examples")
def insight_examples(): return [e for _, _, e in assistant.INTENTS]

# ---- cohorts, reports, methodology ----
from fastapi.responses import Response
from ..services import cohort, reports

class CohortReq(BaseModel):
    disease: str | None = None; dx_from: date | None = None; dx_to: date | None = None
    age_min: int | None = None; age_max: int | None = None; gender: str | None = None
    region: int | None = None; brand: str | None = None; psp: bool | None = None
    def to_filter(self): return cohort.CohortFilter(**self.model_dump())

class CompareReq(BaseModel):
    cohort_a: CohortReq; cohort_b: CohortReq

@router.get("/cohort/options")
def cohort_options(): return cohort.options()
@router.post("/cohort/summary")
def cohort_summary(req: CohortReq): return _guard(lambda: cohort.summarise(req.to_filter()))
@router.post("/cohort/compare")
def cohort_compare(req: CompareReq): return _guard(lambda: cohort.compare(req.cohort_a.to_filter(), req.cohort_b.to_filter()))

def _file(fn_bytes, mime):
    fn, data = fn_bytes; return Response(content=data, media_type=mime, headers={"Content-Disposition": f'attachment; filename="{fn}"'})
@router.get("/reports/datasets")
def report_datasets(): return reports.SOURCES
@router.get("/reports/csv/{name}")
def report_csv(name: str, start: date = Start, end: date = End): return _file(_guard(reports.csv_export, name, start, end), "text/csv")
@router.get("/reports/excel")
def report_excel(start: date = Start, end: date = End): return _file(_guard(reports.excel_export, start, end), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
@router.get("/reports/pdf")
def report_pdf(start: date = Start, end: date = End): return _file(_guard(reports.pdf_export, start, end), "application/pdf")
@router.get("/reports/history")
def report_history(): return reports.history()

@router.get("/methodology")
def methodology():
    from pathlib import Path
    from database.data_dictionary import DICT
    md = (Path(__file__).resolve().parents[3] / "docs" / "methodology.md").read_text()
    return {"markdown": md, "data_dictionary": {t: {"description": d, "columns": c} for t, (d, c) in DICT.items()}}

@router.get("/treatment/stats")
def treatment_stats(gap: int = Query(45, ge=0, le=365)): return _guard(treatment.episode_stats, gap)
@router.get("/treatment/adherence")
def treatment_adherence(): return {"rows": treatment.adherence_by_brand(), "definition": "Per patient-brand, first 2024 fill to 2024-12-31; >=2 fills and >=90 days follow-up. PDC = unique covered days / period days; MPR = days' supply / period days."}

# ---- market access evidence workspace ----
from fastapi import UploadFile, File, Form

@router.get("/access/overview")
def access_overview(): return access.overview()

@router.get("/access/pricing")
def access_pricing(country: str | None = None, product: str | None = None):
    return access.list_pricing(country, product)

@router.get("/access/reimbursement")
def access_reimbursement(country: str | None = None, product: str | None = None):
    return access.list_reimbursement(country, product)

@router.get("/access/sources")
def access_sources(): return access.sources()

@router.post("/access/sources")
def create_access_source(title: str = Form(...), publisher: str = Form(...), url: str | None = Form(None),
                         publication_date: str | None = Form(None), notes: str | None = Form(None)):
    return access.add_source(title, publisher, url, publication_date, notes=notes)

@router.post("/access/documents/extract")
async def extract_access_document(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=415, detail="Upload a PDF document.")
    content = await file.read()
    if len(content) > 15 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="PDF exceeds the 15 MB limit.")
    return {"filename": file.filename, "findings": _guard(access.parse_document, file.filename, content),
            "notice": "Text extraction only. Findings are unverified until a human reviewer checks the cited page."}

@router.get("/access/findings")
def access_findings(): return access.findings()

class FindingReview(BaseModel):
    status: str
    note: str | None = None

@router.patch("/access/findings/{finding_id}")
def review_access_finding(finding_id: str, req: FindingReview):
    return _guard(access.review_finding, finding_id, req.status, req.note)
