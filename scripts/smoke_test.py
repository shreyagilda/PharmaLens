"""Hit every GET endpoint of a running API (python scripts/smoke_test.py http://localhost:8000)."""
import sys, httpx
base = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
paths = ["/api/health","/api/overview/kpis","/api/overview/trends","/api/overview/funnel","/api/overview/regional","/api/overview/treatment-distribution","/api/overview/market-share-trend","/api/overview/insights",
 "/api/treatment/persistence","/api/treatment/switching","/api/treatment/lines","/api/treatment/stats","/api/treatment/adherence","/api/market/summary","/api/market/trend","/api/forecast","/api/data-quality",
 "/api/explorer/catalogue","/api/explorer/preview/patients","/api/explorer/missing/patients","/api/explorer/examples","/api/cohort/options","/api/insights/examples","/api/insights/history","/api/reports/datasets",
 "/api/reports/csv/kpi_summary","/api/reports/excel","/api/reports/pdf","/api/reports/history","/api/methodology"]
bad = 0
for p in paths:
    r = httpx.get(base + p, timeout=120); ok = r.status_code == 200; bad += not ok; print(("OK  " if ok else "FAIL"), r.status_code, p)
sys.exit(1 if bad else 0)
