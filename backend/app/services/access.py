"""Market access research workspace backed by a separate SQLite evidence store.
Seed records are illustrative synthetic examples, never real product pricing or policy claims.
"""
import sqlite3, os, re, uuid
from pathlib import Path
from datetime import date, datetime, timezone
from typing import Optional

DB = Path(os.getenv("PHARMALENS_ACCESS_DB", Path(__file__).resolve().parents[3] / "data" / "access_research.sqlite3"))
DB.parent.mkdir(parents=True, exist_ok=True)

def conn():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c

def init_db():
    with conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS research_sources(
          id TEXT PRIMARY KEY, title TEXT NOT NULL, publisher TEXT NOT NULL, url TEXT,
          publication_date TEXT, accessed_date TEXT NOT NULL, source_type TEXT NOT NULL DEFAULT 'demo',
          verification_status TEXT NOT NULL DEFAULT 'unverified', notes TEXT
        );
        CREATE TABLE IF NOT EXISTS pricing_observations(
          id TEXT PRIMARY KEY, product TEXT NOT NULL, manufacturer TEXT, country TEXT NOT NULL,
          currency TEXT NOT NULL, price REAL NOT NULL CHECK(price>=0), price_type TEXT NOT NULL,
          unit_basis TEXT NOT NULL, effective_date TEXT, source_id TEXT REFERENCES research_sources(id),
          data_status TEXT NOT NULL DEFAULT 'synthetic_demo'
        );
        CREATE TABLE IF NOT EXISTS reimbursement_evidence(
          id TEXT PRIMARY KEY, product TEXT NOT NULL, country TEXT NOT NULL, status TEXT NOT NULL,
          restriction TEXT, effective_date TEXT, source_id TEXT REFERENCES research_sources(id),
          data_status TEXT NOT NULL DEFAULT 'synthetic_demo'
        );
        CREATE TABLE IF NOT EXISTS payer_policies(
          id TEXT PRIMARY KEY, country TEXT NOT NULL, payer_type TEXT NOT NULL, policy_name TEXT NOT NULL,
          policy_summary TEXT NOT NULL, effective_date TEXT, source_id TEXT REFERENCES research_sources(id),
          data_status TEXT NOT NULL DEFAULT 'synthetic_demo'
        );
        CREATE TABLE IF NOT EXISTS extracted_findings(
          id TEXT PRIMARY KEY, filename TEXT NOT NULL, page_number INTEGER, finding_type TEXT NOT NULL,
          finding_text TEXT NOT NULL, evidence_text TEXT NOT NULL, review_status TEXT NOT NULL DEFAULT 'pending',
          reviewer_note TEXT, created_at TEXT NOT NULL
        );
        """)
        if c.execute("SELECT count(*) FROM research_sources").fetchone()[0] == 0:
            # Clearly labelled fictional rows to demonstrate the workflow.
            samples=[
              ("DEMO-SRC-001","Illustrative market access briefing: fictional oncology product","PharmaLens Demo Library",None,"2025-01-15","synthetic"),
              ("DEMO-SRC-002","Illustrative payer policy comparison: fictional product","PharmaLens Demo Library",None,"2025-02-01","synthetic")
            ]
            for sid,title,pub,url,pubdate,typ in samples:
                c.execute("INSERT INTO research_sources VALUES(?,?,?,?,?,?,?,?,?)",(sid,title,pub,url,pubdate,date.today().isoformat(),typ,"unverified","Synthetic training record; not a real-world policy source."))
            c.execute("INSERT INTO pricing_observations VALUES(?,?,?,?,?,?,?,?,?,?,?)",("DEMO-PRICE-001","Oncora-D (fictional)","Demo Therapeutics","United Kingdom","GBP",1200.0,"illustrative list price","per 28-day pack","2025-01-01","DEMO-SRC-001","synthetic_demo"))
            c.execute("INSERT INTO pricing_observations VALUES(?,?,?,?,?,?,?,?,?,?,?)",("DEMO-PRICE-002","Oncora-D (fictional)","Demo Therapeutics","Germany","EUR",1350.0,"illustrative list price","per 28-day pack","2025-01-01","DEMO-SRC-001","synthetic_demo"))
            c.execute("INSERT INTO reimbursement_evidence VALUES(?,?,?,?,?,?,?,?)",("DEMO-REIMB-001","Oncora-D (fictional)","United Kingdom","Illustrative restricted coverage","Specialist initiation; fictional example only","2025-01-01","DEMO-SRC-002","synthetic_demo"))
            c.execute("INSERT INTO reimbursement_evidence VALUES(?,?,?,?,?,?,?,?)",("DEMO-REIMB-002","Oncora-D (fictional)","Germany","Illustrative assessment pending","Fictional example only","2025-01-01","DEMO-SRC-002","synthetic_demo"))
            c.execute("INSERT INTO payer_policies VALUES(?,?,?,?,?,?,?,?)",("DEMO-PAYER-001","United Kingdom","Public","Illustrative specialist pathway","Synthetic example of a payer pathway; not a real policy.","2025-01-01","DEMO-SRC-002","synthetic_demo"))

def overview():
    init_db()
    with conn() as c:
        return {
          "counts": {t:c.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ["research_sources","pricing_observations","reimbursement_evidence","payer_policies","extracted_findings"]},
          "countries":[r[0] for r in c.execute("SELECT country FROM (SELECT country FROM pricing_observations UNION SELECT country FROM reimbursement_evidence UNION SELECT country FROM payer_policies) ORDER BY 1")],
          "disclaimer":"Seed records are fictional demonstrations. Replace with verified public evidence before drawing real-world conclusions."
        }

def list_pricing(country=None, product=None):
    init_db()
    q="""SELECT p.*, s.title source_title, s.url source_url, s.verification_status
         FROM pricing_observations p LEFT JOIN research_sources s ON s.id=p.source_id WHERE 1=1"""
    args=[]
    if country: q+=" AND p.country=?"; args.append(country)
    if product: q+=" AND p.product LIKE ?"; args.append("%"+product+"%")
    with conn() as c: return [dict(r) for r in c.execute(q+" ORDER BY country,product",args)]

def list_reimbursement(country=None, product=None):
    init_db(); q="""SELECT r.*,s.title source_title,s.url source_url,s.verification_status FROM reimbursement_evidence r LEFT JOIN research_sources s ON s.id=r.source_id WHERE 1=1"""; a=[]
    if country: q+=" AND r.country=?"; a.append(country)
    if product: q+=" AND r.product LIKE ?"; a.append("%"+product+"%")
    with conn() as c: return [dict(r) for r in c.execute(q+" ORDER BY country,product",a)]

def sources():
    init_db()
    with conn() as c: return [dict(r) for r in c.execute("SELECT * FROM research_sources ORDER BY accessed_date DESC")]

def add_source(title,publisher,url=None,publication_date=None,source_type="user_uploaded",notes=None):
    init_db(); sid="SRC-"+uuid.uuid4().hex[:10].upper()
    with conn() as c:
        c.execute("INSERT INTO research_sources VALUES(?,?,?,?,?,?,?,?,?)",(sid,title,publisher,url,publication_date,date.today().isoformat(),source_type,"unverified",notes))
    return {"id":sid,"status":"created"}

def parse_document(filename, content):
    """Extract page-level text; extraction is deterministic, not an LLM-generated claim."""
    try:
        from pypdf import PdfReader
        import io
        reader=PdfReader(io.BytesIO(content))
        pages=[(i+1,(p.extract_text() or "")) for i,p in enumerate(reader.pages)]
    except Exception as e:
        raise ValueError(f"Could not read PDF: {e}")
    findings=[]
    patterns=[
      ("pricing",r"(?i)(?:list price|price|cost|tariff)[^\n.]{0,180}"),
      ("reimbursement",r"(?i)(?:reimburs(?:ed|ement)|coverage|covered|not covered)[^\n.]{0,180}"),
      ("payer",r"(?i)(?:payer|insurance|health technology assessment|HTA)[^\n.]{0,180}")
    ]
    init_db()
    with conn() as c:
      for page,txt in pages:
        for typ,pat in patterns:
          for m in re.finditer(pat,txt):
            quote=" ".join(m.group(0).split())[:500]
            fid="FND-"+uuid.uuid4().hex[:10].upper()
            c.execute("INSERT INTO extracted_findings VALUES(?,?,?,?,?,?,?,?,?)",(fid,filename,page,typ,quote,quote,"pending",None,datetime.now(timezone.utc).isoformat()))
            findings.append({"id":fid,"filename":filename,"page_number":page,"finding_type":typ,"finding_text":quote,"evidence_text":quote,"review_status":"pending"})
    return findings

def findings():
    init_db()
    with conn() as c: return [dict(r) for r in c.execute("SELECT * FROM extracted_findings ORDER BY created_at DESC")]

def review_finding(fid,status,note=None):
    if status not in {"verified","rejected","needs_update"}: raise ValueError("status must be verified, rejected or needs_update")
    init_db()
    with conn() as c:
      cur=c.execute("UPDATE extracted_findings SET review_status=?,reviewer_note=? WHERE id=?",(status,note,fid))
      if not cur.rowcount: raise ValueError("Finding not found")
    return {"id":fid,"review_status":status}
