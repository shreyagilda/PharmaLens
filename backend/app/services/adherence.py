"""Adherence metrics. PDC counts UNIQUE covered days (overlaps shifted forward, never double counted)."""
from datetime import date, timedelta

def pdc(fills, period_start: date, period_end: date) -> float | None:
    """fills: iterable of (fill_date, days_supply). Overlapping supply carries forward to the next uncovered day.
    PDC = covered days in [period_start, period_end] / days in period. Returns None for an invalid/empty period."""
    if period_end < period_start: return None
    n_days = (period_end - period_start).days + 1
    covered, next_free = set(), None
    for d, ds in sorted((f for f in fills if f[1] and f[1] > 0), key=lambda x: x[0]):
        start = d if next_free is None else max(d, next_free)   # overlapping supply starts after prior supply ends
        end = start + timedelta(days=ds)                         # exclusive
        next_free = end
        day = max(start, period_start)
        while day < end and day <= period_end:
            covered.add(day); day += timedelta(days=1)
    return len(covered) / n_days

def mpr(fills, period_start: date, period_end: date) -> float | None:
    """MPR = total days' supply of fills dispensed in the period / days in period (can exceed 1; not capped)."""
    if period_end < period_start: return None
    n_days = (period_end - period_start).days + 1
    return sum(ds for d, ds in fills if ds and ds > 0 and period_start <= d <= period_end) / n_days
