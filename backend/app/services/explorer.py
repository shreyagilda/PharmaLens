"""Data Explorer: catalogue, profiling and a guarded read-only SQL editor."""
import re, time, duckdb
from .. import db
from database.data_dictionary import DICT

MAX_ROWS = 1000
FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|create|alter|attach|detach|copy|export|import|install|load|pragma|set|reset|call|"
                       r"read_csv\w*|read_parquet|read_json\w*|read_text|read_blob|glob|parquet_scan|csv_scan|json_scan|"
                       r"sniff_csv|duckdb_\w+|pg_\w+|checkpoint|vacuum|truncate|begin|commit|rollback|use|execute|prepare)\b", re.I)

class UnsafeQuery(ValueError): pass

def validate_sql(sql: str) -> str:
    if not sql or not sql.strip(): raise UnsafeQuery("Query is empty.")
    if len(sql) > 5000: raise UnsafeQuery("Query too long (max 5,000 characters).")
    stripped = re.sub(r"--[^\n]*|/\*.*?\*/", " ", sql, flags=re.S)
    stripped = re.sub(r"'(?:[^']|'')*'", "''", stripped)          # ignore keywords inside string literals
    body = stripped.strip().rstrip(";").strip()
    if ";" in body: raise UnsafeQuery("Only a single statement is allowed.")
    if not re.match(r"(?is)^(select|with)\b", body): raise UnsafeQuery("Only SELECT / WITH queries are allowed.")
    m = FORBIDDEN.search(body)
    if m: raise UnsafeQuery(f"Keyword or function not permitted in read-only mode: {m.group(0)}")
    return sql.strip().rstrip(";")

def run_query(sql: str) -> dict:
    sql = validate_sql(sql)
    cur = db.connect().cursor(); cur.execute((db.SQL_DIR / "clean_prescriptions.sql").read_text())
    t0 = time.perf_counter()
    try:
        cur.execute(sql)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchmany(MAX_ROWS + 1)
    except duckdb.Error as e:
        return {"status": "error", "error": str(e).splitlines()[0], "duration_ms": round((time.perf_counter() - t0) * 1000, 1)}
    truncated = len(rows) > MAX_ROWS
    rows = [[None if v is None else (v if isinstance(v, (int, float, str, bool)) else str(v)) for v in r] for r in rows[:MAX_ROWS]]
    return {"status": "success", "columns": cols, "rows": rows, "row_count": len(rows), "truncated": truncated,
            "duration_ms": round((time.perf_counter() - t0) * 1000, 1)}

EXAMPLES = [
 {"name": "Treated patients by brand", "sql": "SELECT brand, count(DISTINCT patient_id) AS patients FROM rx_clean GROUP BY brand ORDER BY patients DESC"},
 {"name": "Monthly new fills by channel", "sql": "SELECT date_trunc('month', fill_date) AS month, dispensing_channel, count(*) AS fills FROM rx_clean GROUP BY 1,2 ORDER BY 1,2"},
 {"name": "Diagnosed vs treated by region", "sql": "SELECT r.region_name, count(DISTINCT d.patient_id) AS diagnosed, count(DISTINCT x.patient_id) AS treated FROM (SELECT DISTINCT patient_id, region_id FROM patients) p JOIN regions r USING(region_id) JOIN diagnoses d ON d.patient_id=p.patient_id AND d.is_primary_indication LEFT JOIN rx_clean x ON x.patient_id=p.patient_id GROUP BY 1 ORDER BY 2 DESC"},
 {"name": "PSP-enrolled vs not: fills per patient", "sql": "SELECT (e.patient_id IS NOT NULL) AS in_psp, count(*)*1.0/count(DISTINCT x.patient_id) AS fills_per_patient FROM rx_clean x LEFT JOIN (SELECT DISTINCT patient_id FROM psp_enrolment) e USING(patient_id) GROUP BY 1"},
]

def catalogue():
    out = []
    for t, (desc, cols) in DICT.items():
        n = int(db.query(f"SELECT count(*) FROM {t}").iloc[0, 0])
        types = db.query("SELECT column_name, data_type FROM information_schema.columns WHERE table_name = ? ORDER BY ordinal_position", [t])
        out.append({"table": t, "description": desc, "records": n, "columns": [{"name": r.column_name, "type": r.data_type, "description": cols.get(r.column_name, "")} for r in types.itertuples()]})
    return out

def preview(table: str, limit: int = 20):
    if table not in DICT: raise ValueError(f"Unknown table: {table}")
    if not 1 <= limit <= 200: raise ValueError("limit must be between 1 and 200")
    df = db.query(f"SELECT * FROM {table} LIMIT {int(limit)}")   # table validated against allow-list above
    return {"table": table, "columns": list(df.columns), "rows": df.astype(object).where(df.notna(), None).astype(str).replace("None", None).values.tolist()}

def profile_missing(table: str):
    if table not in DICT: raise ValueError(f"Unknown table: {table}")
    cols = [r.column_name for r in db.query("SELECT column_name FROM information_schema.columns WHERE table_name = ?", [table]).itertuples()]
    sql = "SELECT count(*) AS total, " + ", ".join(f'count(*) FILTER (WHERE "{c}" IS NULL) AS "{c}"' for c in cols) + f" FROM {table}"
    r = db.query(sql).iloc[0]
    total = int(r.total)
    return [{"column": c, "missing": int(r[c]), "missing_pct": round(int(r[c]) / total * 100, 2) if total else 0.0} for c in cols]
