"""Treatment persistence, switching and lines of therapy from rx_clean."""
import pandas as pd
from .. import db

def episodes(permissible_gap: int = 45) -> pd.DataFrame:
    """Build continuous treatment episodes per patient+brand. A new episode starts when the gap between
    the end of supply and the next fill exceeds `permissible_gap` days. Discontinuation date = end of last supply
    (+0 days); an episode is censored (still active) if end of supply + gap reaches the window end (2024-12-31)."""
    if permissible_gap < 0 or permissible_gap > 365: raise ValueError("permissible_gap must be between 0 and 365 days")
    df = db.query("SELECT patient_id, brand, fill_date, days_supply FROM rx_clean ORDER BY patient_id, fill_date")
    if df.empty: return pd.DataFrame()
    df["fill_date"] = pd.to_datetime(df.fill_date)
    df["supply_end"] = df.fill_date + pd.to_timedelta(df.days_supply, "D")
    # running max end per patient handles overlap/stockpiling before gap evaluation
    df["prev_end"] = df.groupby("patient_id").supply_end.transform(lambda s: s.cummax().shift())
    df["prev_brand"] = df.groupby("patient_id").brand.shift()
    gap = (df.fill_date - df.prev_end).dt.days
    df["new_ep"] = df.prev_end.isna() | (gap > permissible_gap) | (df.brand != df.prev_brand)
    df["ep"] = df.groupby("patient_id").new_ep.cumsum()
    ep = df.groupby(["patient_id", "ep"]).agg(brand=("brand", "first"), start=("fill_date", "min"), end=("supply_end", "max"), fills=("fill_date", "size")).reset_index()
    ep["line"] = ep.groupby("patient_id").cumcount() + 1
    window_end = pd.Timestamp("2024-12-31")
    ep["discontinued"] = ep.end + pd.Timedelta(days=permissible_gap) < window_end
    ep["duration_days"] = (ep.end - ep.start).dt.days
    return ep

def persistence(permissible_gap: int = 45, months: int = 6) -> pd.DataFrame:
    """Share of line-1 episodes persistent at `months` months (30.4375 d/mo). Denominator = line-1 episodes whose start
    allows >= `months` of follow-up (start <= window end - months); numerator = those whose duration >= months."""
    ep = episodes(permissible_gap)
    horizon = int(months * 30.4375)
    el = ep[(ep.line == 1) & (ep.start <= pd.Timestamp("2024-12-31") - pd.Timedelta(days=horizon))].copy()
    el["persistent"] = el.duration_days >= horizon
    out = el.groupby("brand").agg(eligible=("persistent", "size"), persistent=("persistent", "sum")).reset_index()
    out["persistence_pct"] = (out.persistent / out.eligible * 100).round(1)
    return out

def switching(permissible_gap: int = 45) -> dict:
    """Transition matrix: from-brand (rows) -> to-brand (columns) over consecutive episodes of the same patient.
    Switching % denominator = episodes of the from-brand that have a documented successor OR have been discontinued
    (i.e. all non-censored episodes); active/censored episodes are excluded."""
    ep = episodes(permissible_gap).sort_values(["patient_id", "line"])
    ep["to_brand"] = ep.groupby("patient_id").brand.shift(-1)
    closed = ep[ep.discontinued | ep.to_brand.notna()]
    sw = closed[closed.to_brand.notna() & (closed.to_brand != closed.brand)]   # same-brand restarts after a gap are re-initiations, not switches
    matrix = pd.crosstab(sw.brand, sw.to_brand)
    denom = closed.groupby("brand").size()
    pct = (matrix.div(denom.reindex(matrix.index), axis=0) * 100).round(1)
    return {"matrix": matrix, "pct": pct, "denominator": denom}

def lines_of_therapy(permissible_gap: int = 45) -> pd.DataFrame:
    ep = episodes(permissible_gap)
    ep["line_bucket"] = ep.line.clip(upper=3).map({1: "1L", 2: "2L", 3: "3L+"})
    return pd.crosstab(ep.line_bucket, ep.brand)

def episode_stats(permissible_gap: int = 45) -> list[dict]:
    """Duration and discontinuation by brand (all episodes). Discontinuation % denominator = all episodes of that brand;
    active/censored episodes count as not discontinued."""
    ep = episodes(permissible_gap)
    g = ep.groupby("brand").agg(episodes=("patient_id", "size"), discontinued=("discontinued", "sum"), median_duration_days=("duration_days", "median"), mean_duration_days=("duration_days", "mean")).reset_index()
    g["discontinuation_pct"] = (g.discontinued / g.episodes * 100).round(1)
    g[["median_duration_days", "mean_duration_days"]] = g[["median_duration_days", "mean_duration_days"]].round(0)
    return g.to_dict("records")

def adherence_by_brand() -> list[dict]:
    """Mean PDC/MPR per brand for 2024 (patient-brand level, first 2024 fill to 2024-12-31, >=90 days follow-up and >=2 fills)."""
    from datetime import date
    from . import adherence as ad
    rx = db.query("SELECT patient_id, brand, fill_date, days_supply FROM rx_clean WHERE fill_date >= DATE '2024-01-01' ORDER BY 1,2,3")
    end, rows = date(2024, 12, 31), []
    for (pid, brand), g in rx.groupby(["patient_id", "brand"]):
        fills = [(pd.Timestamp(d).date(), int(s)) for d, s in zip(g.fill_date, g.days_supply)]
        if len(fills) < 2 or (end - fills[0][0]).days < 90: continue
        rows.append((brand, ad.pdc(fills, fills[0][0], end), ad.mpr(fills, fills[0][0], end)))
    df = pd.DataFrame(rows, columns=["brand", "pdc", "mpr"])
    out = df.groupby("brand").agg(patients=("pdc", "size"), mean_pdc=("pdc", "mean"), mean_mpr=("mpr", "mean"), pct_pdc_ge_80=("pdc", lambda s: (s >= .8).mean() * 100)).round(3).reset_index()
    return out.to_dict("records")
