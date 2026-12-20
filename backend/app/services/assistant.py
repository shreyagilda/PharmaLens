"""Local analytics assistant: keyword intent detection -> approved, parameter-free calculation templates.
No LLM, no external API. If the question is not recognised the assistant says so instead of guessing."""
from collections import deque
from datetime import date, datetime, timezone
import pandas as pd
from .. import db
from . import overview, treatment, data_quality, adherence

HISTORY: deque = deque(maxlen=50)   # in-memory by design (database is read-only); cleared on restart

INTENTS = [  # (intent id, required keyword groups: every group must have >=1 match, example)
 ("initiations", [["initiat", "start", "new patient"], ["quarter", "last", "recent"]], "How many patients initiated treatment last quarter?"),
 ("persistence", [["persist", "stay on", "retention"]], "Which therapy has better persistence?"),
 ("regional_growth", [["region", "geograph"], ["growth", "grow", "increase"]], "Which region has the highest patient growth?"),
 ("market_share", [["market share", "share"]], "What is the current brand market share?"),
 ("data_quality", [["data quality", "limitation", "quality", "caveat"]], "Explain the data-quality limitations."),
 ("pdc_mpr", [["pdc", "mpr", "adherence"]], "Compare PDC and MPR."),
]

def detect_intent(q: str):
    ql = q.lower(); best, score = None, 0
    for iid, groups, _ in INTENTS:
        if all(any(k in ql for k in g) for g in groups):
            s = sum(sum(k in ql for k in g) for g in groups) + len(groups)
            if s > score: best, score = iid, s
    if best == "persistence" and ("pdc" in ql or "mpr" in ql): best = "pdc_mpr"
    return best

def _resp(intent, q, answer, rows, period, definition, num, den, source, caveats):
    return {"question": q, "intent": intent, "supported": True, "answer": answer, "results": rows, "reporting_period": period,
            "metric_definition": definition, "numerator": num, "denominator": den, "source_datasets": source, "caveats": caveats}

def _initiations(q):
    s, e = date(2024, 10, 1), date(2024, 12, 31); ps, pe = date(2024, 7, 1), date(2024, 9, 30)
    n, pn = overview.initiations(s, e), overview.initiations(ps, pe)
    ch = f" ({(n - pn) / pn * 100:+.1f}% vs Q3 2024: {pn:,})" if pn else ""
    return _resp("initiations", q, f"{n:,} patients initiated treatment in Q4 2024{ch}.", [{"period": "Q4 2024", "initiations": n}, {"period": "Q3 2024", "initiations": pn}],
        "Q4 2024 (2024-10-01 to 2024-12-31); 'last quarter' = last full quarter in the data", "Patients whose first-ever recorded fill in the window falls in the period, excluding patients whose initiation pre-dates 2023.",
        n, "n/a (count)", ["prescriptions (rx_clean view)", "treatment_events"], ["Excludes prevalent patients who started before 2023-01-01.", "Invalid, duplicate and unmapped prescription rows are excluded (see data quality)."])

def _persistence(q):
    p = treatment.persistence(overview.GAP, 6).sort_values("persistence_pct", ascending=False)
    top, bot = p.iloc[0], p.iloc[-1]
    return _resp("persistence", q, f"{top.brand} has the highest 6-month persistence ({top.persistence_pct}%, {int(top.persistent)}/{int(top.eligible)}); {bot.brand} the lowest ({bot.persistence_pct}%).",
        p.to_dict("records"), "Line-1 episodes starting 2023-01-01 to ~2024-07 (need >=6 months follow-up)", "Share of first-line episodes of a brand lasting >= 6 months with a 45-day permissible gap.",
        int(p.persistent.sum()), int(p.eligible.sum()), ["prescriptions (rx_clean view)"],
        ["Descriptive comparison; patient mix differs by brand so differences are not proof one therapy performs better.", "Small denominators widen uncertainty.", "Result depends on the 45-day permissible gap."])

def _regional_growth(q):
    a = {r["region"]: r for r in overview.regional(date(2023, 1, 1), date(2023, 12, 31))}; b = overview.regional(date(2024, 1, 1), date(2024, 12, 31))
    rows = [{"region": r["region"], "treated_2023": a[r["region"]]["treated"], "treated_2024": r["treated"], "growth_pct": round((r["treated"] - a[r["region"]]["treated"]) / a[r["region"]]["treated"] * 100, 1)}
            for r in b if r["region"] in a and a[r["region"]]["treated"] >= 30]
    rows.sort(key=lambda r: -r["growth_pct"]); t = rows[0]
    return _resp("regional_growth", q, f"{t['region']} had the highest growth in treated patients: {t['treated_2023']:,} in 2023 to {t['treated_2024']:,} in 2024 ({t['growth_pct']:+.1f}%).",
        rows, "Calendar 2024 vs calendar 2023", "Distinct patients with >=1 valid fill in the year, by patient region.", t["treated_2024"], t["treated_2023"], ["prescriptions", "patients", "regions"],
        ["Regions with fewer than 30 treated patients in 2023 excluded.", "Patients with missing region are not shown.", "Growth reflects the synthetic panel ramp-up as well as real change."])

def _market_share(q):
    df = db.query("SELECT brand, sum(units) units FROM brand_market WHERE month BETWEEN DATE '2024-10-01' AND DATE '2024-12-01' GROUP BY 1")
    tot = int(df.units.sum()); df["share_pct"] = (df.units / tot * 100).round(1); df = df.sort_values("units", ascending=False)
    t = df.iloc[0]
    return _resp("market_share", q, f"In Q4 2024 {t.brand} led with {t.share_pct}% unit share; " + ", ".join(f"{r.brand} {r.share_pct}%" for r in df.iloc[1:].itertuples()) + ".",
        df.to_dict("records"), "Q4 2024 (latest quarter in the data)", "Brand units / total units of the five tracked brands.", int(t.units), tot, ["brand_market"],
        ["Share of tracked brands only, not the entire therapeutic market.", "Unit share and sales share can differ because of price."])

def _data_quality(q):
    d = data_quality.run_checks(); f = [c for c in d["checks"] if c["status"] == "failed"]
    worst = sorted(f, key=lambda c: ["Critical", "High", "Medium", "Low"].index(c["severity"]))[:5]
    return _resp("data_quality", q, f"{d['failed']} of {d['total_checks']} automated checks failed. Most serious: " + "; ".join(f"{c['name']} ({c['affected_records']:,} records)" for c in worst) + ".",
        [{"id": c["id"], "check": c["name"], "severity": c["severity"], "affected": c["affected_records"], "remediation": c["remediation"]} for c in f],
        "Full dataset, 2023-01-01 to 2024-12-31", "Count of checks with affected_records > 0.", d["failed"], d["total_checks"], ["all tables"],
        ["Problem records are flagged, not deleted; analysis views exclude invalid rows.", "Data is synthetic with deliberately injected defects."])

def _pdc_mpr(q):
    rx = db.query("SELECT patient_id, fill_date, days_supply FROM rx_clean WHERE fill_date >= DATE '2024-01-01' ORDER BY 1,2")
    end = date(2024, 12, 31); rows = []
    for pid, g in rx.groupby("patient_id"):
        fills = [(pd.Timestamp(d).date(), int(s)) for d, s in zip(g.fill_date, g.days_supply)]
        start = fills[0][0]
        if (end - start).days < 90 or len(fills) < 2: continue
        rows.append((adherence.pdc(fills, start, end), adherence.mpr(fills, start, end)))
    df = pd.DataFrame(rows, columns=["pdc", "mpr"]); n = len(df); ge80 = int((df.pdc >= .8).sum()); over = int((df.mpr > 1).sum())
    return _resp("pdc_mpr", q, f"Across {n:,} patients, mean PDC is {df.pdc.mean():.2f} and mean MPR is {df.mpr.mean():.2f}. {ge80:,} ({ge80/n*100:.1f}%) have PDC >= 0.80; {over:,} patients have MPR > 1 because overlapping supply inflates MPR.",
        [{"metric": "PDC", "mean": round(df.pdc.mean(), 3), "median": round(df.pdc.median(), 3)}, {"metric": "MPR", "mean": round(df.mpr.mean(), 3), "median": round(df.mpr.median(), 3)}],
        "Per patient from first 2024 fill to 2024-12-31 (>=90 days follow-up, >=2 fills)", "PDC = unique covered days / days in period (overlaps carried forward, max 1). MPR = total days' supply dispensed / days in period (can exceed 1).",
        ge80, n, ["prescriptions (rx_clean view)"], ["Both measures assume dispensed = taken.", "Patients with <90 days follow-up or a single fill are excluded.", "MPR treats early refills as extra supply; PDC does not."])

HANDLERS = {"initiations": _initiations, "persistence": _persistence, "regional_growth": _regional_growth, "market_share": _market_share, "data_quality": _data_quality, "pdc_mpr": _pdc_mpr}

def ask(question: str) -> dict:
    q = question.strip(); intent = detect_intent(q)
    if intent is None:
        r = {"question": q, "intent": None, "supported": False, "answer": "I can't answer that with an approved calculation, so I won't guess. Try one of the supported questions.",
             "supported_questions": [e for _, _, e in INTENTS], "results": [], "caveats": []}
    else:
        r = HANDLERS[intent](q)
    HISTORY.appendleft({"asked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "question": q, "intent": intent, "answer": r["answer"]})
    return r
