import duckdb, threading
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
import os
DB_PATH = Path(os.getenv("PHARMALENS_DB", ROOT / "data" / "pharmalens.duckdb"))
SQL_DIR = ROOT / "sql"
_lock = threading.Lock()
_con = None

def connect(path=None):
    """Return a process-wide read-only connection with the analysis-ready view loaded."""
    global _con
    with _lock:
        if _con is None or path is not None:
            _con = duckdb.connect(str(path or DB_PATH), read_only=True, config={"enable_external_access": False})  # no file/network access from SQL
            _con.execute((SQL_DIR / "clean_prescriptions.sql").read_text())
        return _con

def query(sql, params=None):
    cur = connect().cursor()                                   # cursors are separate connections: temp views are per-connection
    cur.execute((SQL_DIR / "clean_prescriptions.sql").read_text())
    return cur.execute(sql, params or []).fetchdf()

def sql_file(name): return (SQL_DIR / name).read_text()
