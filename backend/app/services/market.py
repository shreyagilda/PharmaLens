"""Market intelligence from brand_market (whole-market view). Descriptive only: associations are not causal."""
from datetime import date
import pandas as pd
from .. import db
from .overview import validate_period, OWN_BRAND, DATA_START

def _months(start: date, end: date): return start.replace(day=1), end

def summary(start: date, end: date) -> dict:
    validate_period(start, end)
    ms, me = _months(start, end)
    cur = db.query("""SELECT b.brand, r.therapy_class, sum(units) units, sum(sales_usd) sales, sum(new_patient_starts) new_starts
        FROM brand_market b JOIN brand_reference r USING(brand) WHERE month BETWEEN ? AND ? GROUP BY 1,2""", [ms, me])
    tot_units, tot_sales = cur.units.sum(), cur.sales.sum()
    cur["unit_share_pct"] = (cur.units / tot_units * 100).round(1)
    cur["sales_share_pct"] = (cur.sales / tot_sales * 100).round(1)
    # YoY: same months one year earlier (only if inside the data window)
    py = (ms.replace(year=ms.year - 1), me.replace(year=me.year - 1))
    yoy = None
    if py[0] >= DATA_START:
        p = db.query("SELECT brand, sum(units) u FROM brand_market WHERE month BETWEEN ? AND ? GROUP BY 1", [py[0], py[1]]).set_index("brand").u
        yoy = {b: round((u / p[b] - 1) * 100, 1) for b, u in cur.set_index("brand").units.items() if b in p and p[b]}
    # MoM: last month in period vs previous month
    lm = pd.Timestamp(db.query("SELECT max(month)::DATE m FROM brand_market WHERE month <= ?", [me]).m[0]).date()
    mom = None
    if lm > DATA_START:
        m = db.query("""SELECT brand, sum(units) FILTER (WHERE month = ?) cur, sum(units) FILTER (WHERE month = ? - INTERVAL 1 MONTH) prev
                        FROM brand_market WHERE month IN (?, ? - INTERVAL 1 MONTH) GROUP BY 1""", [lm, lm, lm, lm]).set_index("brand")
        mom = {b: round((r.cur / r.prev - 1) * 100, 1) for b, r in m.iterrows() if r.prev}
    cur["yoy_unit_growth_pct"] = cur.brand.map(yoy) if yoy else None
    cur["mom_unit_growth_pct"] = cur.brand.map(mom) if mom else None
    cur = cur.sort_values("units", ascending=False)
    mix = cur.groupby("therapy_class").units.sum().reset_index(); mix["mix_pct"] = (mix.units / tot_units * 100).round(1)
    reg = db.query("""SELECT r.region_name region, sum(units) market_units, sum(units) FILTER (WHERE brand = ?) own_units
        FROM brand_market b JOIN regions r USING(region_id) WHERE month BETWEEN ? AND ? GROUP BY 1 ORDER BY 2 DESC""", [OWN_BRAND, ms, me])
    reg["own_share_pct"] = (reg.own_units / reg.market_units * 100).round(1)
    return {"period": {"start": str(start), "end": str(end)}, "own_brand": OWN_BRAND, "yoy_available": yoy is not None,
            "brands": cur.round(2).to_dict("records"), "product_mix": mix.to_dict("records"), "regional": reg.to_dict("records"),
            "insights": _insights(cur, reg, yoy),
            "definitions": {"unit_share_pct": "brand units / all-brand units in period", "yoy_unit_growth_pct": "period units / same months one year earlier - 1 (null if prior year outside data)",
                            "mom_unit_growth_pct": "last month in period vs preceding month"},
            "caveat": "Market data is a synthetic whole-market view; associations shown are descriptive and do not establish causation."}

def _insights(cur: pd.DataFrame, reg: pd.DataFrame, yoy):
    out, top = [], cur.iloc[0]
    out.append(f"{top.brand} holds the largest unit share ({top.unit_share_pct}%) of the five tracked brands in the period.")
    own = cur[cur.brand == OWN_BRAND]
    if len(own):
        o = own.iloc[0]; rank = int((cur.units > o.units).sum()) + 1
        out.append(f"{OWN_BRAND} ranks #{rank} by units with {o.unit_share_pct}% unit share and {o.sales_share_pct}% sales share.")
    if yoy:
        b, g = max(yoy.items(), key=lambda kv: kv[1]); w, h = min(yoy.items(), key=lambda kv: kv[1])
        out.append(f"Year-over-year, {b} grew fastest ({g:+.1f}%) while {w} grew slowest ({h:+.1f}%). These movements are observed associations; the data cannot attribute them to specific commercial activity.")
    return out

def share_trend_with_growth() -> list[dict]:
    df = db.query("SELECT month::DATE m, brand, sum(units) units, sum(sales_usd) sales, sum(new_patient_starts) new_starts FROM brand_market GROUP BY 1,2 ORDER BY 2,1")
    df["mom_pct"] = (df.groupby("brand").units.pct_change() * 100).round(1)
    df["yoy_pct"] = (df.groupby("brand").units.pct_change(12) * 100).round(1)
    df["share_pct"] = (df.units / df.groupby("m").units.transform("sum") * 100).round(2)
    df["m"] = df.m.astype(str)
    return df.astype(object).where(df.notna(), None).to_dict("records")
