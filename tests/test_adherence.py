from datetime import date
from backend.app.services.adherence import pdc, mpr

S, E = date(2024, 1, 1), date(2024, 1, 31)  # 31-day period

def test_pdc_simple_full_coverage():
    assert pdc([(date(2024,1,1), 31)], S, E) == 1.0

def test_pdc_no_double_counting_of_overlap():
    # two 30-day fills 10 days apart: unique coverage = 10 + 30 = 40 days in total but period is only 31 days
    v = pdc([(date(2024,1,1), 30), (date(2024,1,11), 30)], S, E)
    assert v == 1.0                      # overlapping supply is carried forward, never exceeds 1
    assert mpr([(date(2024,1,1), 30), (date(2024,1,11), 30)], S, E) > 1.0   # MPR can exceed 1

def test_pdc_gap():
    assert round(pdc([(date(2024,1,1), 10)], S, E), 4) == round(10/31, 4)

def test_pdc_carry_forward_extends_coverage_into_later_days():
    # fill A covers Jan1-10; fill B (dispensed Jan 5, 10d) is shifted to Jan 11-20 => 20 unique days
    assert round(pdc([(date(2024,1,1),10),(date(2024,1,5),10)], S, E)*31) == 20

def test_edge_cases():
    assert pdc([], S, E) == 0.0
    assert pdc([(S, 0)], S, E) == 0.0
    assert pdc([(S, 5)], E, S) is None
