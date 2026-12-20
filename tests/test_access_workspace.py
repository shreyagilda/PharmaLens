from backend.app.services import access


def test_access_workspace_seed_and_review(tmp_path, monkeypatch):
    monkeypatch.setattr(access, "DB", tmp_path / "access.sqlite3")
    summary = access.overview()
    assert summary["counts"]["pricing_observations"] >= 1
    assert all(r["data_status"] == "synthetic_demo" for r in access.list_pricing())
    assert access.list_reimbursement()[0]["status"]


def test_review_rejects_invalid_status(tmp_path, monkeypatch):
    monkeypatch.setattr(access, "DB", tmp_path / "access.sqlite3")
    access.overview()
    try:
        access.review_finding("missing", "approved")
        assert False, "expected validation error"
    except ValueError as exc:
        assert "status must be" in str(exc)
