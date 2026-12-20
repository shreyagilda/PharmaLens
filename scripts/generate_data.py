"""Reproducible synthetic data generator for PharmaLens (fixed seed). All entities are fictional."""
import numpy as np, pandas as pd
from pathlib import Path

SEED = 42
OUT = Path(__file__).resolve().parents[1] / "data" / "synthetic"
WIN_START, WIN_END = pd.Timestamp("2023-01-01"), pd.Timestamp("2024-12-31")
N_PATIENTS = 10_000

BRANDS = {  # brand: (company, therapy_class, mean persistence days, share weight line1, price per 30d USD)
    "Zentara":  ("Aurelis Pharma (sponsor)", "IL-Alpha inhibitor", 330, 0.30, 3100),
    "Corvexa":  ("Novarex Labs", "IL-Alpha inhibitor", 270, 0.26, 3300),
    "Lumiril":  ("Helvia Therapeutics", "JAK-class oral", 210, 0.18, 2400),
    "Aveltra":  ("Medora Biosciences", "TNF-class biologic", 290, 0.16, 2800),
    "Nodaxin":  ("Kestrel Health", "TNF-class biologic", 190, 0.10, 1900),
}
REGIONS = ["Northeast","Mid-Atlantic","Southeast","Great Lakes","Upper Midwest","South Central",
           "Mountain","Southwest","Pacific Northwest","Pacific South"]
DISEASES = {"Chronic Immune Arthritis": ["M05.7","M06.9"], "Moderate-Severe Plaque Psoriasis": ["L40.0","L40.5"]}
COMORB = {"Hypertension":"I10","Type 2 Diabetes":"E11.9","Depression":"F32.9","Obesity":"E66.9","Hyperlipidaemia":"E78.5"}

def main():
    rng = np.random.default_rng(SEED)
    OUT.mkdir(parents=True, exist_ok=True)

    # regions / sdoh
    regions = pd.DataFrame({"region_id": range(1, len(REGIONS)+1), "region_name": REGIONS,
        "population_m": np.round(rng.uniform(4, 28, len(REGIONS)), 1)})
    sdoh = pd.DataFrame({"region_id": regions.region_id,
        "median_income_usd": rng.integers(52000, 96000, len(REGIONS)),
        "pct_uninsured": np.round(rng.uniform(3, 14, len(REGIONS)), 1),
        "deprivation_index": np.round(rng.uniform(0.1, 0.9, len(REGIONS)), 2),
        "urbanicity": rng.choice(["Urban","Suburban","Rural"], len(REGIONS), p=[.4,.4,.2])})
    rw = regions.population_m / regions.population_m.sum()

    # patients
    pid = [f"PT{100000+i}" for i in range(N_PATIENTS)]
    patients = pd.DataFrame({"patient_id": pid,
        "birth_year": np.clip(rng.normal(1968, 14, N_PATIENTS).astype(int), 1935, 2006),
        "gender": rng.choice(["F","M"], N_PATIENTS, p=[.58,.42]),
        "region_id": rng.choice(regions.region_id, N_PATIENTS, p=rw)})
    patients["registration_date"] = pd.Timestamp("2018-01-01") + pd.to_timedelta(rng.integers(0, 365*6, N_PATIENTS), "D")

    # diagnoses: 1 primary indication (all patients) + comorbidities (avg ~1)
    dnames = list(DISEASES)
    prim = rng.choice(dnames, N_PATIENTS, p=[.6,.4])
    dx_date = pd.Timestamp("2019-01-01") + pd.to_timedelta(rng.integers(0, 365*6-1, N_PATIENTS), "D")
    rows = []
    n = 0
    for i in range(N_PATIENTS):
        n += 1
        rows.append((f"DX{n:06d}", pid[i], rng.choice(DISEASES[prim[i]]), prim[i], dx_date[i], True))
        for _ in range(rng.poisson(1.0)):
            c = rng.choice(list(COMORB)); n += 1
            rows.append((f"DX{n:06d}", pid[i], COMORB[c], c, dx_date[i] + pd.Timedelta(days=int(rng.integers(-400, 800))), False))
    diagnoses = pd.DataFrame(rows, columns=["diagnosis_id","patient_id","icd_code","disease","diagnosis_date","is_primary_indication"])
    extra = N_PATIENTS * 2 - len(diagnoses)
    while extra > 0:  # top up to ~20,000
        i = int(rng.integers(0, N_PATIENTS)); c = rng.choice(list(COMORB)); n += 1
        diagnoses.loc[len(diagnoses)] = (f"DX{n:06d}", pid[i], COMORB[c], c, dx_date[i] + pd.Timedelta(days=int(rng.integers(0, 900))), False); extra -= 1
    diagnoses = diagnoses.head(20_000).copy()
    diagnoses["diagnosis_date"] = pd.to_datetime(diagnoses.diagnosis_date).clip(upper=WIN_END)   # realistic: no diagnosis after the window

    # treatment episodes
    brands = list(BRANDS); bw = np.array([BRANDS[b][3] for b in brands])
    treated = rng.random(N_PATIENTS) < 0.55
    sev_boost = pd.Series(prim).map({"Chronic Immune Arthritis":1.0,"Moderate-Severe Plaque Psoriasis":0.9}).values
    treated &= rng.random(N_PATIENTS) < sev_boost + 0.1
    prevalent = rng.random(N_PATIENTS) < 0.22
    episodes, rx, events, dx_fix = [], [], [], {}
    rxn = evn = 0
    for i in np.where(treated)[0]:
        if prevalent[i]:
            start = pd.Timestamp("2021-06-01") + pd.Timedelta(days=int(rng.integers(0, 570)))
            if dx_date[i] > start - pd.Timedelta(days=14):   # prevalent patients must be diagnosed before they start treatment
                dx_fix[pid[i]] = start - pd.Timedelta(days=int(rng.integers(14, 800)))
        else:
            start = WIN_START + pd.Timedelta(days=int(rng.integers(0, 731)))
            start = max(start, dx_date[i] + pd.Timedelta(days=14))
        if start > WIN_END: continue
        line, cur, used = 1, start, set()
        while cur <= WIN_END and line <= 4:
            p = bw.copy()
            for u in used: p[brands.index(u)] = 0
            if line > 1: p = p * np.where(np.arange(len(brands)) == 2, 1.4, 1.0)
            b = rng.choice(brands, p=p/p.sum()); used.add(b)
            dur = int(rng.exponential(BRANDS[b][2] * 0.55)) + 45
            if cur < WIN_START: dur += int((WIN_START - cur).days)
            end = cur + pd.Timedelta(days=dur)
            events.append((cur, pid[i], b, "initiation" if line == 1 else "switch_start", line))
            # fills
            d, per = cur, 0
            while d <= min(end, WIN_END):
                ds = int(rng.choice([28,30,84,90], p=[.2,.4,.2,.2]))
                if d >= WIN_START and d <= WIN_END:
                    rxn += 1
                    qty = ds if BRANDS[b][1] == "JAK-class oral" else max(1, ds // 28 * 2)  # tablets vs. injectables per fill
                    rx.append((f"RX{rxn:06d}", pid[i], b, d, ds, qty,
                               rng.choice(["Specialty","Retail","Mail Order"], p=[.62,.2,.18])))
                gap = int(rng.exponential(9)) if rng.random() < .35 else 0
                d = d + pd.Timedelta(days=ds + gap - (int(rng.integers(0,4)) if rng.random()<.2 else 0))
            ended = end <= WIN_END
            episodes.append((pid[i], line, b, cur, end if ended else pd.NaT))
            if not ended: break
            if rng.random() < 0.32 and line < 4:
                events.append((end, pid[i], b, "switch_stop", line))
                cur = end + pd.Timedelta(days=int(rng.integers(0, 30))); line += 1
            else:
                events.append((end, pid[i], b, "discontinuation", line)); break
    m = diagnoses.is_primary_indication & diagnoses.patient_id.isin(dx_fix)
    diagnoses.loc[m, "diagnosis_date"] = diagnoses.loc[m, "patient_id"].map(dx_fix)
    ep = pd.DataFrame(episodes, columns=["patient_id","line","brand","start","end"])
    prescriptions = pd.DataFrame(rx, columns=["rx_id","patient_id","brand","fill_date","days_supply","quantity","dispensing_channel"])
    # dose adjustment events add realism / volume
    ev = pd.DataFrame(events, columns=["event_date","patient_id","brand","event_type","line_of_therapy"])
    nd = max(0, 20_000 - len(ev))
    if nd:
        s = prescriptions.sample(min(nd, len(prescriptions)), random_state=SEED)
        ev = pd.concat([ev, pd.DataFrame({"event_date": s.fill_date.values, "patient_id": s.patient_id.values, "brand": s.brand.values,
              "event_type": "dose_adjustment", "line_of_therapy": 1})])
    ev = ev.sort_values("event_date").reset_index(drop=True)
    ev.insert(0, "event_id", [f"EV{k+1:06d}" for k in range(len(ev))])
    treatment_events = ev[["event_id","patient_id","brand","event_type","event_date","line_of_therapy"]].copy()

    # medical claims (50,000)
    nc = 50_000
    cp = rng.choice(pid, nc)
    claims = pd.DataFrame({"claim_id": [f"CL{k+1:06d}" for k in range(nc)], "patient_id": cp,
        "claim_date": WIN_START + pd.to_timedelta(rng.integers(0, 730, nc), "D"),
        "procedure_code": rng.choice(["99213","99214","96413","J1745","20610","36415","80053"], nc),
        "provider_type": rng.choice(["Rheumatology","Dermatology","Primary Care","Infusion Centre","Lab"], nc, p=[.28,.2,.3,.1,.12]),
        "paid_amount_usd": np.round(rng.gamma(2.2, 140, nc), 2)})

    # specialty pharmacy (15,000) from specialty-channel fills
    spc = prescriptions[prescriptions.dispensing_channel == "Specialty"]
    sp = spc.sample(min(15_000, len(spc)), random_state=SEED)
    ref = sp.fill_date - pd.to_timedelta(rng.integers(2, 21, len(sp)), "D")
    specialty_pharmacy = pd.DataFrame({"sp_record_id": [f"SP{k+1:06d}" for k in range(len(sp))], "patient_id": sp.patient_id.values,
        "rx_id": sp.rx_id.values, "sp_name": rng.choice(["MedBridge SP","CarePath Specialty","Aster Rx","Northgate SP"], len(sp)),
        "referral_date": ref.values, "dispense_date": sp.fill_date.values,
        "status": rng.choice(["Dispensed","Dispensed","Dispensed","Abandoned","On Hold"], len(sp), p=[.8,.0,.0,.1,.1])})
    specialty_pharmacy.loc[specialty_pharmacy.status != "Dispensed", "dispense_date"] = pd.NaT

    # PSP (3,000) - treated patients
    tp = prescriptions.patient_id.drop_duplicates().sample(3_000, random_state=SEED)
    first = prescriptions.groupby("patient_id").fill_date.min().reindex(tp)
    psp = pd.DataFrame({"psp_id": [f"PS{k+1:05d}" for k in range(3000)], "patient_id": tp.values,
        "enrolment_date": (first - pd.to_timedelta(rng.integers(-30, 60, 3000), "D")).values,
        "program_type": rng.choice(["Co-pay Assistance","Nurse Support","Adherence Coaching","Prior-Auth Support"], 3000),
        "status": rng.choice(["Active","Completed","Withdrawn"], 3000, p=[.5,.35,.15])})

    # brand market (24 months x brands x regions); whole-market view, independent of patient sample
    months = pd.date_range("2023-01-01", periods=24, freq="MS")
    mrows = []
    base = {"Zentara": 900, "Corvexa": 1000, "Lumiril": 700, "Aveltra": 650, "Nodaxin": 450}
    growth = {"Zentara": .016, "Corvexa": .006, "Lumiril": .012, "Aveltra": -.002, "Nodaxin": -.012}
    for bi, b in enumerate(brands):
        for t, m in enumerate(months):
            for r, rid in enumerate(regions.region_id):
                u = base[b] * rw.iloc[r] * 10 * (1 + growth[b]) ** t * (1 + .04*np.sin(2*np.pi*(m.month)/12 + bi)) * rng.normal(1, .04)
                new = u * rng.uniform(.10, .16)
                mrows.append((m.date(), b, BRANDS[b][0], int(rid), int(u), round(u * BRANDS[b][4] / 30 * 28 * rng.normal(1, .01), 2), int(new)))
    brand_market = pd.DataFrame(mrows, columns=["month","brand","company","region_id","units","sales_usd","new_patient_starts"])
    brand_ref = pd.DataFrame([(b, v[0], v[1], v[4]) for b, v in BRANDS.items()], columns=["brand","company","therapy_class","list_price_30d_usd"])

    # ---- controlled data-quality issues (documented, never silently removed) ----
    patients.loc[rng.choice(N_PATIENTS, 150, replace=False), "gender"] = None
    patients.loc[rng.choice(N_PATIENTS, 60, replace=False), "region_id"] = None
    diagnoses.loc[rng.choice(len(diagnoses), 120, replace=False), "icd_code"] = None
    dup = prescriptions.sample(180, random_state=1).copy()
    dup["rx_id"] = [f"RX{900000+k}" for k in range(len(dup))]
    prescriptions = pd.concat([prescriptions, dup], ignore_index=True)
    prescriptions.loc[prescriptions.sample(40, random_state=2).index, "fill_date"] = pd.Timestamp("2031-06-15")   # future/invalid
    prescriptions.loc[prescriptions.sample(25, random_state=3).index, "quantity"] = -1                             # impossible
    prescriptions.loc[prescriptions.sample(25, random_state=4).index, "days_supply"] = 0
    prescriptions.loc[prescriptions.sample(60, random_state=5).index, "brand"] = "UNK-77"                          # unmapped
    prescriptions.loc[prescriptions.sample(15, random_state=6).index, "patient_id"] = "PT999999"                   # orphan FK
    treatment_events.loc[treatment_events.sample(30, random_state=7).index, "brand"] = "UNK-77"
    claims.loc[claims.sample(20, random_state=8).index, "paid_amount_usd"] = -50.0
    # inconsistent timeline: fills before diagnosis for a few patients
    bad = diagnoses[diagnoses.is_primary_indication].sample(35, random_state=9)
    diagnoses.loc[diagnoses.diagnosis_id.isin(bad.diagnosis_id), "diagnosis_date"] = pd.Timestamp("2025-06-01")
    patients = pd.concat([patients, patients.sample(25, random_state=10)], ignore_index=True)  # duplicate patient rows (same id)

    tables = dict(patients=patients, diagnoses=diagnoses, medical_claims=claims, prescriptions=prescriptions,
        treatment_events=treatment_events, specialty_pharmacy=specialty_pharmacy, psp_enrolment=psp,
        regions=regions, sdoh=sdoh, brand_market=brand_market, brand_reference=brand_ref)
    for k, df in tables.items():
        df.to_csv(OUT / f"{k}.csv", index=False)
        print(f"{k:18s} {len(df):>7,}")

if __name__ == "__main__":
    main()
