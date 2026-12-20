import pytest
from backend.app.services import treatment as t

def test_switch_matrix_has_empty_diagonal():
    m = t.switching()["matrix"]
    assert all(m.loc[b, b] == 0 for b in m.index if b in m.columns)

def test_persistence_bounds_and_denominator():
    p = t.persistence()
    assert ((p.persistence_pct >= 0) & (p.persistence_pct <= 100)).all()
    assert (p.persistent <= p.eligible).all()

def test_longer_permissible_gap_never_reduces_persistence():
    a, b = t.persistence(15).persistence_pct.sum(), t.persistence(90).persistence_pct.sum()
    assert b >= a

def test_invalid_gap_rejected():
    with pytest.raises(ValueError): t.episodes(-5)
