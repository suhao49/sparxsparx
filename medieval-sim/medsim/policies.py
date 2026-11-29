"""Heuristic code policies.

They drive every household not selected for a model this turn, act as the
fallback when a model response is invalid, and are the baseline that model
agents must beat.
"""
from __future__ import annotations

from .rng import stream
from .world import World


def _first(opts, action):
    return next((o for o in opts if o["action"] == action), None)


def peasant_policy(w: World, h, opts: list[dict]) -> str:
    r = stream(w.seed, w.t, "policy", h.id)
    hd = w.head(h)
    bold = hd.boldness if hd else 0.5
    food = w.months_of_food(h.id)
    g_lord = w.grievance_weight(h, ("lord", "crown"))
    u = h.unrest

    def pick(action):
        o = _first(opts, action)
        return o["id"] if o else None

    if u > 0.7 and bold > 0.6 and g_lord > 0.5 and (x := pick("RECRUIT")):
        return x
    if u > 0.45 and (x := pick("JOIN_RISING")) and r.random() < u:
        return x
    if u > 0.85 and food < 1 and (x := pick("FLEE")) and r.random() < 0.5:
        return x
    if food < 1.5:
        if (x := pick("BORROW")):
            return x
        if bold > 0.75 and (x := pick("STEAL")) and r.random() < 0.5:
            return x
        if bold > 0.45 and (x := pick("POACH")) and r.random() < 0.5:
            return x
    if u > 0.6 and bold > 0.5 and (x := pick("WITHHOLD_RENT")) and r.random() < 0.5:
        return x
    if u > 0.55 and (x := pick("REFUSE_SERVICE")) and r.random() < 0.4:
        return x
    if (x := pick("PETITION")) and r.random() < 0.5:
        return x
    if food > 8 and (x := pick("LEND")) and r.random() < 0.6:
        return x
    if bold > 0.85 and (x := pick("POACH")) and r.random() < 0.15:
        return x
    return pick("WORK")


def reeve_policy(w: World, opts: list[dict]) -> str:
    m = w.manor
    if not m.reeve:
        return "R1"
    h = w.households[w.persons[m.reeve].household]
    if h.unrest > 0.5 or w.grievance_weight(h, ("lord",)) > 0.6:
        return "R2"
    return "R1"


def lord_policy(w: World, opts: list[dict]) -> list[str]:
    """A conventional, revenue-minded lord reading only his own sources."""
    m = w.manor
    rep = " ".join((m.reeve_report or {}).get("lines", []))
    alarmed = any(k in rep for k in ("angry", "close to open revolt"))
    recent_rising = any(e["type"] in ("RISING", "RECORDS_BURNED") for e in w.known_by(0, since=w.t - 4))
    chosen, groups = [], set()

    def take(o):
        if o and o["group"] not in groups and len(chosen) < 4:
            chosen.append(o["id"])
            groups.add(o["group"])

    if recent_rising:
        take(_first(opts, "APPEAL_TO_CROWN") or _first(opts, "CONCEDE"))
    elif alarmed:
        take(_first(opts, "CONCEDE") if m.rent_level > 1.0 else _first(opts, "APPEAL_TO_CROWN"))
    # petitions: rule for tenant when the court has no stake (half of the time, deterministically)
    ruled = 0
    for o in opts:
        if o["action"] == "RULE_CASE" and ruled < 2:
            verdict = "tenant" if (o["target"]["petition"] % 2 == 0) else "lord"
            if o["target"]["verdict"] == verdict:
                take(o)
                ruled += 1
    for o in opts:
        if o["action"] == "FINE" and o["target"]["amount"] == 6:
            take(o)
    arrears = sum(h.debt_lord for h in w.active_households())
    if not alarmed and not recent_rising and w.t % 12 == 8 and arrears < 60:
        for o in opts:
            if o["action"] == "SET_RENT" and abs(o["target"] - min(1.25, m.rent_level + 0.1)) < 0.051 \
                    and o["target"] > m.rent_level:
                take(o)
                break
    if not chosen:
        take(_first(opts, "NO_ACTION"))
    return chosen
