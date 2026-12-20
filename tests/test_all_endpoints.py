import re, pytest
from pathlib import Path
from fastapi.testclient import TestClient
from backend.app.main import app

c = TestClient(app)
# single source of truth: the paths used by scripts/smoke_test.py
PATHS = re.findall(r'"(/api/[^"]+)"', (Path(__file__).resolve().parents[1] / "scripts" / "smoke_test.py").read_text())

@pytest.mark.parametrize("path", PATHS)
def test_every_get_endpoint_returns_200(path):
    r = c.get(path); assert r.status_code == 200, r.text[:200]
