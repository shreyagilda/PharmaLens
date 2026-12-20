"""CSV / Excel / PDF exports with report history. Files are written to /reports and logged."""
import io, json
from datetime import date, datetime, timezone
from pathlib import Path
import pandas as pd
from . import overview, market, treatment, data_quality
from .. import db

REPORT_DIR = db.ROOT / "reports"
SOURCES = {"kpi_summary": "patients, diagnoses, prescriptions, brand_market", "monthly_trends": "prescriptions", "regional": "patients, regions, prescriptions",
           "treatment_distribution": "prescriptions", "brand_summary": "brand_market", "persistence": "prescriptions", "data_quality": "all tables"}

def dataset(name: str, start: date, end: date) -> pd.DataFrame:
    overview.validate_period(start, end)
    if name == "kpi_summary":
        k = overview.kpis(start, end); return pd.DataFrame([{"metric": m, "value": v} for m, v in k.items() if m != "period"])
    if name == "monthly_trends": return pd.DataFrame(overview.monthly_trends())
    if name == "regional": return pd.DataFrame(overview.regional(start, end))
    if name == "treatment_distribution": return pd.DataFrame(overview.treatment_distribution(start, end))
    if name == "brand_summary": return pd.DataFrame(market.summary(start, end)["brands"])
    if name == "persistence": return treatment.persistence(overview.GAP, 6)
    if name == "data_quality": return pd.DataFrame(data_quality.run_checks()["checks"])
    raise ValueError(f"Unknown dataset '{name}'. Choose from {sorted(SOURCES)}")

def _log(kind, name, start, end, filename):
    REPORT_DIR.mkdir(exist_ok=True); h = REPORT_DIR / "history.json"
    hist = json.loads(h.read_text()) if h.exists() else []
    hist.insert(0, {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "format": kind, "dataset": name, "period": f"{start} to {end}", "file": filename})
    h.write_text(json.dumps(hist[:100], indent=1))

def history(): 
    h = REPORT_DIR / "history.json"; return json.loads(h.read_text()) if h.exists() else []

def csv_export(name, start, end):
    df = dataset(name, start, end); fn = f"pharmalens_{name}_{start}_{end}.csv"; _log("csv", name, start, end, fn)
    meta = f"# PharmaLens export | dataset={name} | period={start} to {end} | source={SOURCES[name]} | synthetic data, not for clinical decision-making\n"
    return fn, (meta + df.to_csv(index=False)).encode()

def excel_export(start, end):
    buf = io.BytesIO(); k = overview.kpis(start, end)
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        pd.DataFrame({"item": ["Report", "Period", "Generated (UTC)", "Disclaimer", "Methodology", "Limitations"],
                      "detail": ["PharmaLens KPI workbook", f"{start} to {end}", datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                 "Demonstration environment using synthetic healthcare and commercial data. Not intended for clinical decision-making.",
                                 "See docs/methodology.md: PDC unique covered days, 45-day permissible gap, line-1 persistence.", "Left-censored history; synthetic; descriptive associations only."]}).to_excel(xw, sheet_name="About", index=False)
        for n in SOURCES: dataset(n, start, end).to_excel(xw, sheet_name=n[:31], index=False)
        for ws in xw.book.worksheets:
            for col in ws.columns: ws.column_dimensions[col[0].column_letter].width = min(48, max(12, max(len(str(c.value or "")) for c in col[:50]) + 2))
    fn = f"pharmalens_workbook_{start}_{end}.xlsx"; _log("excel", "all", start, end, fn); return fn, buf.getvalue()

def pdf_export(start, end):
    from reportlab.lib.pagesizes import A4; from reportlab.lib import colors; from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    buf = io.BytesIO(); doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=36, rightMargin=36, topMargin=36, bottomMargin=36); st = getSampleStyleSheet(); S = []
    def tbl(df, cols=None):
        d = df[cols] if cols else df; data = [list(map(str, d.columns))] + [[(f"{v:,.1f}" if isinstance(v, float) else f"{v:,}" if isinstance(v, int) else str(v)) for v in r] for r in d.itertuples(index=False)]
        t = Table(data, repeatRows=1); t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0b1f3a")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTSIZE", (0, 0), (-1, -1), 8), ("GRID", (0, 0), (-1, -1), .25, colors.grey)])); return t
    k = overview.kpis(start, end); cmp_ = overview.kpis_with_comparison(start, end)["previous_period"]
    S += [Paragraph("PharmaLens - Executive Report", st["Title"]), Paragraph(f"Reporting period: {start} to {end} | Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC", st["Normal"]),
          Paragraph("<i>Demonstration environment using synthetic healthcare and commercial data. Not intended for clinical decision-making.</i>", st["Normal"]), Spacer(1, 10),
          Paragraph("Filters", st["Heading2"]), Paragraph("Global filter: reporting period only (all patients, all regions, all brands).", st["Normal"]),
          Paragraph("Key performance indicators", st["Heading2"]), tbl(dataset("kpi_summary", start, end)), Spacer(1, 8)]
    if cmp_: S += [Paragraph(f"Previous-period comparison ({cmp_['period']['start']} to {cmp_['period']['end']})", st["Heading3"]), tbl(pd.DataFrame([{"metric": m, "previous": v["previous"], "change_pct": v["delta_pct"]} for m, v in cmp_["changes"].items()]))]
    S += [Paragraph("Executive insights", st["Heading2"])] + [Paragraph("- " + i["insight"] + " <i>Caveat: " + i["caveat"] + "</i>", st["Normal"]) for i in overview.insights(start, end)]
    b = pd.DataFrame(market.summary(start, end)["brands"])[["brand", "units", "unit_share_pct", "sales_share_pct", "new_starts"]]
    S += [Paragraph("Brand performance", st["Heading2"]), tbl(b), Paragraph("Treatment persistence (6 months, 45-day gap)", st["Heading2"]), tbl(treatment.persistence(45, 6)),
          Paragraph("Methodology", st["Heading2"]), Paragraph("Treated = distinct patients with at least one valid fill in the period. Persistence = share of line-1 episodes lasting 6+ months with a 45-day permissible gap; denominator limited to episodes with enough follow-up. PDC counts unique covered days with overlaps carried forward.", st["Normal"]),
          Paragraph("Sources", st["Heading2"]), Paragraph("patients, diagnoses, prescriptions (rx_clean view), treatment_events, brand_market, regions (DuckDB).", st["Normal"]),
          Paragraph("Limitations", st["Heading2"]), Paragraph("Synthetic data with injected quality defects (excluded, not deleted); history before 2023 is not observed; differences are descriptive and not causal.", st["Normal"])]
    doc.build(S); fn = f"pharmalens_executive_report_{start}_{end}.pdf"; _log("pdf", "executive_report", start, end, fn); return fn, buf.getvalue()
