"""Build data/pharmalens.duckdb from schema.sql and the synthetic CSVs."""
import duckdb
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
ORDER = ["regions","sdoh","brand_reference","patients","diagnoses","medical_claims","prescriptions","treatment_events","specialty_pharmacy","psp_enrolment","brand_market"]

def build(db_path=ROOT/"data"/"pharmalens.duckdb", csv_dir=ROOT/"data"/"synthetic"):
    db_path = Path(db_path); db_path.unlink(missing_ok=True)
    con = duckdb.connect(str(db_path))
    con.execute((ROOT/"database"/"schema.sql").read_text())
    for t in ORDER:
        con.execute(f"INSERT INTO {t} SELECT * FROM read_csv_auto('{Path(csv_dir)/f'{t}.csv'}', header=true)")
    counts = {t: con.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ORDER}
    con.close(); return counts

if __name__ == "__main__":
    for t, n in build().items(): print(f"{t:18s}{n:>8,}")
