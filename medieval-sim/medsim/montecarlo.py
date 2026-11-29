"""Phase 1 checks: headless Monte Carlo with code policies only."""
from __future__ import annotations

import math
import statistics as st

from .engine import event_hash, headless
from .rules import MORTALITY

RESIST = {"REFUSE_SERVICE", "RENT_WITHHELD", "POACHED", "POACH_CAUGHT", "THEFT", "THEFT_CAUGHT",
          "FLIGHT", "PETITION", "RECRUIT", "MUSTER_FAILED", "RISING"}
SHOCK_YEARS = set(range(1348, 1352)) | {1361, 1362, 1369, 1370}


def life_expectancy(eng) -> float:
    """Period e0 from simulated non-plague exposure and deaths (abridged life table)."""
    w = eng.w
    l, e0 = 1.0, 0.0
    for lo, hi, _ in MORTALITY:
        n = (hi - lo) if hi < 200 else 15
        expo = w.exposure.get(lo, 0) / 12
        d = w.deaths_by_age.get(lo, 0)
        mx = d / expo if expo > 0 else 0
        qx = 1 - math.exp(-mx * n)
        lx_next = l * (1 - qx)
        e0 += n * (l + lx_next) / 2 if hi < 200 else l / mx if mx > 0 else 0
        l = lx_next
    return e0


def pop_trend(eng) -> float:
    """Log-linear population growth, %/yr, over January snapshots outside shock years."""
    pts = [(s["t"] / 12, s["population"]) for s in eng.snapshots
           if s["t"] % 12 == 0 and int(s["t"] // 12) not in SHOCK_YEARS and s["population"] > 0]
    if len(pts) < 5:
        return float("nan")
    xs, ys = [p[0] for p in pts], [math.log(p[1]) for p in pts]
    mx, my = st.mean(xs), st.mean(ys)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return 100 * (math.exp(slope) - 1)


def summarise(engs, years):
    e0 = [life_expectancy(e) for e in engs]
    tr = [pop_trend(e) for e in engs]
    ext = sum(1 for e in engs if e.w.population() < 20) / len(engs)
    ris = [e.w.manor.risings for e in engs]
    unrest = [st.mean(s["mean_unrest"] for s in e.snapshots) for e in engs]
    resist = [sum(1 for ev in e.w.events if ev["type"] in RESIST) / years for e in engs]
    fled = [sum(1 for ev in e.w.events if ev["type"] == "FLIGHT") for e in engs]
    pop_end = [e.w.population() for e in engs]
    return {
        "runs": len(engs),
        "e0_mean": round(st.mean(e0), 1), "e0_min": round(min(e0), 1), "e0_max": round(max(e0), 1),
        "trend_mean_pct": round(st.mean(tr), 2), "trend_min": round(min(tr), 2), "trend_max": round(max(tr), 2),
        "extinction_rate": ext,
        "risings_per_50y": round(st.mean(ris) * 50 / years, 2),
        "mean_unrest": round(st.mean(unrest), 3),
        "resistance_events_per_year": round(st.mean(resist), 2),
        "flights_per_run": round(st.mean(fled), 2),
        "pop_end_mean": round(st.mean(pop_end), 1),
    }


def phase1(runs=30, years=60, start=1340):
    months = years * 12
    out = {}
    for name, kw in {
        "historical": dict(scenario="historical"),
        "baseline": dict(scenario="baseline"),
        "stress": dict(scenario="stress"),
        "baseline_rent1": dict(scenario="baseline", fixed_rent=1.0),
        "baseline_rent2": dict(scenario="baseline", fixed_rent=2.0),
    }.items():
        engs = [headless(s, start, months, **kw) for s in range(runs)]
        out[name] = summarise(engs, years)
    a = headless(123, start, 120)
    b = headless(123, start, 120)
    out["determinism"] = {"identical": event_hash(a.w) == event_hash(b.w), "hash": event_hash(a.w)[:16]}
    return out
