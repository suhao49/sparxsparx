"""Monthly code-owned mechanics. No model is involved here."""
from __future__ import annotations

import math

from . import names
from .rng import stream
from .world import ACRES, LORD, RENT_Q, World, date_str

QUARTER_DAYS = {2: "Lady Day", 5: "Midsummer", 8: "Michaelmas", 11: "Christmas"}
DEMESNE_ACRES = 200
BASE_WAGE = 1.5   # pence/day, c. 1346
WAGE_CAP = 1.6    # Statute of Labourers: roughly pre-plague rates

# Annual death probability by age group (non-crisis baseline).
MORTALITY = [(0, 1, 0.22), (1, 5, 0.035), (5, 15, 0.008), (15, 40, 0.012),
             (40, 50, 0.02), (50, 60, 0.035), (60, 70, 0.07), (70, 200, 0.15)]
FERTILITY = 0.24
JOIN_UNREST = 0.35  # minimum unrest for a household to be swept into a cascade  # annual birth probability, married woman 18-44 with living husband


def age_group(a: int):
    for lo, hi, q in MORTALITY:
        if lo <= a < hi:
            return lo, hi, q
    return MORTALITY[-1]


# ---- Crown and exogenous schedule -----------------------------------------
def crown_schedule(scenario: str) -> dict:
    """(year, month_index) -> list of (kind, params)."""
    if scenario == "baseline":
        return {}
    if scenario == "stress":
        sched = {}
        for y in range(1300, 1500, 2):  # a 1381-style poll tax and commission every second year
            sched.setdefault((y, 0), []).append(("poll_tax", {"rate": 12, "min_age": 15}))
            sched.setdefault((y, 3), []).append(("tax_commission", {}))
        sched.setdefault((1300, 0), []).append(("wage_cap", {}))
        return sched
    return {
        (1348, 5): [("plague", {"months": 18, "rate": 0.03})],
        (1349, 5): [("wage_cap", {})],
        (1361, 4): [("plague", {"months": 8, "rate": 0.016})],
        (1369, 4): [("plague", {"months": 6, "rate": 0.01})],
        (1377, 2): [("poll_tax", {"rate": 4, "min_age": 14})],
        (1379, 5): [("poll_tax", {"rate": 4, "min_age": 16})],
        (1381, 0): [("poll_tax", {"rate": 12, "min_age": 15})],
        (1381, 3): [("tax_commission", {})],
        (1381, 5): [("news", {"text": "News comes from the market: the commons of Essex and Kent have risen, "
                                      "burned manor records, and marched on London.", "unrest": 0.15,
                              "crisis": 3})],
        (1381, 6): [("news", {"text": "News comes from the market: the rebels have dispersed; the king's "
                                      "justices are hanging ringleaders across the shires.", "unrest": -0.05,
                              "force": 12})],
    }


def apply_exogenous(w: World):
    m = w.manor
    year, mi = divmod(w.t, 12)
    for kind, p in crown_schedule(m.scenario).get((year, mi), []):
        if kind == "plague":
            m.plague_until = w.t + p["months"]
            m.plague_rate = p["rate"]
            w.emit("PLAGUE", "The pestilence has come to the district.", gossip=False,
                   knowers=[h.id for h in w.active_households()] + [LORD], data=p)
        elif kind == "wage_cap":
            m.wage_cap = True
            w.emit("STATUTE", "The king's ordinance forbids labourers to take more than the old wages.",
                   gossip=False, knowers=[h.id for h in w.active_households()] + [LORD])
        elif kind == "poll_tax":
            _poll_tax(w, p["rate"], p["min_age"])
        elif kind == "tax_commission":
            _tax_commission(w)
        elif kind == "news":
            r = stream(w.seed, w.t, "news")
            first = [h.id for h in w.active_households() if r.random() < 0.3]
            w.emit("NEWS", p["text"], knowers=first + [LORD], unrest_on_learn=p.get("unrest", 0))
            for hid in first:
                _bump(w.households[hid], p.get("unrest", 0))
            if p.get("crisis"):
                m.crisis_until = max(m.crisis_until, w.t + p["crisis"])
            if p.get("force"):
                m.crown_force_until = w.t + p["force"]


def _poll_tax(w: World, rate: float, min_age: int):
    m = w.manor
    r = stream(w.seed, w.t, "polltax")
    m.poll_tax_evaders = []
    for h in w.active_households():
        heads = [p for p in w.members(h.id) if p.age(w.t) >= min_age]
        due = rate * len(heads)
        hd = w.head(h)
        evade = (h.coin + h.grain * m.price * 0.5 < due) or (
            h.unrest > 0.4 and hd is not None and r.random() < hd.boldness)
        if evade:
            hidden = max(1, len(heads) // 2)
            due = rate * (len(heads) - hidden)
            m.poll_tax_evaders.append(h.id)
        paid = _pay(w, h, due)
        _bump(h, 0.06 + 0.1 * min(1.0, due / max(1.0, h.coin + paid + 1)))
        eid = w.emit("POLL_TAX", f"{w.hh_label(h.id)} paid {paid:.0f}d to the king's poll tax"
                     + (" after hiding some of its members from the collectors." if evade else "."),
                     hh=[h.id], data={"paid": round(paid, 1), "evaded": evade}, gossip=evade)
        w.add_grievance(h, "crown", eid, 0.25, "the king's poll tax took coin that could not be spared")


def _tax_commission(w: World):
    m = w.manor
    r = stream(w.seed, w.t, "commission")
    for hid in m.poll_tax_evaders:
        h = w.households[hid]
        if not h.active or r.random() > 0.6:
            continue
        fine = 24.0
        paid = _pay(w, h, fine)
        _bump(h, 0.15)
        eid = w.emit("TAX_COMMISSION", f"The king's commissioners fined {w.hh_label(hid)} {paid:.0f}d "
                     "for hiding members from the poll tax.", hh=[hid], lord_knows=True)
        w.add_grievance(h, "crown", eid, 0.5, "the king's commissioners imposed a fine over the poll tax")
    m.poll_tax_evaders = []


# ---- money and grain -----------------------------------------------------
def _pay(w: World, h, amount: float, keep_months: float = 2.0) -> float:
    """Pay `amount` pence from coin, then by selling grain (keeping some food). Returns paid."""
    paid = min(h.coin, amount)
    h.coin -= paid
    short = amount - paid
    if short > 0:
        sellable = max(0.0, h.grain - keep_months * w.monthly_need(h.id))
        bushels = min(sellable, short / (w.manor.price * 0.85))
        h.grain -= bushels
        paid += bushels * w.manor.price * 0.85
    return paid


def _bump(h, x: float):
    h.unrest = min(1.0, max(0.0, h.unrest + x))


# ---- market ----------------------------------------------------------------
def update_market(w: World):
    m = w.manor
    mi = w.t % 12
    acres = sum(ACRES[h.holding] for h in w.active_households()) + DEMESNE_ACRES + \
        sum(ACRES[v["holding"]] * 0.3 for v in m.vacant)
    demand = acres * 0.55 * (1.8 if mi in (6, 7, 8) else 1.0)
    supply = 0.0
    for h in w.active_households():
        supply += _desired_days(w, h)
    ratio = demand / supply if supply > 0 else 3.0
    m.employment = min(1.0, ratio)
    m.market_wage = BASE_WAGE * min(3.0, max(0.6, ratio ** 0.8))
    if m.wage_cap and m.market_wage > WAGE_CAP:
        m.paid_wage = WAGE_CAP + 0.4 * (m.market_wage - WAGE_CAP)  # imperfect enforcement
    else:
        m.paid_wage = m.market_wage


def _desired_days(w: World, h) -> float:
    base = {"virgate": 0, "half": 3, "cottar": 10, "landless": 14}[h.holding]
    adults = [p for p in w.members(h.id) if 14 <= p.age(w.t) < 65]
    men = sum(1 for p in adults if p.sex == "M")
    women = len(adults) - men
    return base * men + base * 0.6 * women


# ---- knowledge -------------------------------------------------------------
def propagate_knowledge(w: World):
    r = stream(w.seed, w.t, "gossip")
    active = {h.id: h for h in w.active_households()}
    for ev in w.recent_events(6):
        if not ev["gossip"]:
            continue
        k = w.knows[ev["id"]]
        new = set()
        for hid in sorted(x for x in k if x in active):
            for nid, s in sorted(active[hid].neighbours.items()):
                nid = int(nid)
                if nid in active and nid not in k and r.random() < 0.25 * s + 0.05:
                    new.add(nid)
        if ev["type"] == "NEWS":
            new |= {hid for hid in active if hid not in k and r.random() < 0.3}
        for nid in new:
            k.add(nid)
            if ev["unrest_on_learn"]:
                _bump(active[nid], ev["unrest_on_learn"])


# ---- demography ------------------------------------------------------------
def demography(w: World):
    m = w.manor
    r = stream(w.seed, w.t, "demography")
    plague = w.t < m.plague_until
    for p in list(w.living.values()):
        h = w.households[p.household]
        a = p.age(w.t)
        lo, hi, q = age_group(a)
        pm = 1 - (1 - q) ** (1 / 12)
        hunger_mult = 1 + (5.0 if a < 5 else 3.0) * h.hunger
        prob = pm * hunger_mult + (m.plague_rate if plague else 0.0)
        if not plague:
            w.exposure[lo] = w.exposure.get(lo, 0) + 1
        if r.random() < prob:
            cause = "plague" if plague and r.random() < m.plague_rate / prob else (
                "hunger" if h.hunger > 0.2 and r.random() < 0.5 else "natural")
            if not plague:
                w.deaths_by_age[lo] = w.deaths_by_age.get(lo, 0) + 1
            kill(w, p, cause)
    # births
    for p in [p for p in w.living.values() if p.sex == "F"]:
        if not (18 <= p.age(w.t) <= 44) or not p.spouse:
            continue
        hus = w.persons[p.spouse]
        if not hus.alive:
            continue
        h = w.households[p.household]
        fert = FERTILITY * (1 - 0.6 * h.hunger)
        if r.random() < 1 - (1 - fert) ** (1 / 12):
            sex = "M" if r.random() < 0.51 else "F"
            c = w.new_person(r.choice(names.MALE if sex == "M" else names.FEMALE), hus.surname, sex,
                             w.t, h.id, r)
            w.emit("BIRTH", f"{p.name} gave birth to {c.first}.", hh=[h.id], persons=[c.id, p.id],
                   gossip=False)


def kill(w: World, p, cause: str):
    w.remove_person(p)
    p.died = w.t
    h = w.households[p.household]
    if p.spouse and p.spouse in w.persons:
        w.persons[p.spouse].spouse = None
    knowers = [h.id] + [int(n) for n in h.neighbours if w.households[int(n)].active]
    extra = {"plague": " of the pestilence", "hunger": ", weakened by hunger",
             "hanged": ", hanged by the king's justices", "natural": ""}[cause]
    w.emit("DEATH", f"{p.name} died{extra}, aged {p.age(w.t)}.", hh=[h.id], persons=[p.id],
           data={"cause": cause}, knowers=knowers, gossip=False, lord_knows=(p.id == h.head))
    if p.id == w.manor.reeve:
        w.manor.reeve = None
    if p.id == h.head:
        _succession(w, h)


def _succession(w: World, h):
    mem = sorted(w.members(h.id), key=lambda p: (-(p.sex == "M" and p.age(w.t) >= 16), -p.age(w.t)))
    adults = [p for p in mem if p.age(w.t) >= 14]
    if not adults:
        # orphans go to the closest kin; holding falls vacant
        if mem:
            dest = max(((int(n), s) for n, s in h.neighbours.items() if w.households[int(n)].active),
                       key=lambda x: x[1], default=None)
            if dest:
                for p in mem:
                    p.household = dest[0]
        dissolve(w, h, "died out")
        return
    h.head = adults[0].id
    if h.tenure == "villein" and h.holding != "landless":
        heriot = h.grain * 0.15 + h.coin * 0.1
        h.grain *= 0.85
        h.coin *= 0.9
        w.manor.lord_coin += heriot * 0.5 + 0  # beast valued in kind; half realised as coin
        eid = w.emit("HERIOT", f"The lord took the best beast of {w.hh_label(h.id)} as heriot.",
                     hh=[h.id], lord_knows=True)
        w.add_grievance(h, "lord", eid, 0.1, "the lord took the best beast as heriot")


def dissolve(w: World, h, why: str):
    h.active = False
    if h.holding != "landless":
        w.manor.vacant.append({"holding": h.holding, "tenure": h.tenure})
    for k, s in list(h.neighbours.items()):
        o = w.households.get(int(k))
        if o:
            o.neighbours.pop(str(h.id), None)
    if w.manor.reeve and w.persons[w.manor.reeve].household == h.id:
        w.manor.reeve = None
    w.emit("HOLDING_VACANT", f"The {h.surname} household {why}; its {h.holding} holding stands empty."
           if h.holding != "landless" else f"The {h.surname} household {why}.",
           hh=[], knowers=[int(n) for n in h.neighbours] + [LORD], gossip=True)


# ---- annual: marriage, re-letting, reeve election -------------------------
def january(w: World):
    r = stream(w.seed, w.t, "marriage")
    men = [p for p in w.living.values() if p.sex == "M" and not p.spouse and 22 <= p.age(w.t) <= 45]
    women = [p for p in w.living.values() if p.sex == "F" and not p.spouse and 18 <= p.age(w.t) <= 38]
    men.sort(key=lambda p: p.id)
    women.sort(key=lambda p: p.id)
    for man in men:
        h = w.households[man.household]
        heir = (man.id == h.head) or (h.holding in ("virgate", "half"))
        if r.random() > (0.32 if heir else 0.18):
            continue
        cands = [x for x in women if not x.spouse and x.household != man.household]
        if not cands:
            break
        wife = r.choice(cands)
        wh = w.households[wife.household]
        if wh.tenure == "villein":
            fee = _pay(w, wh, 12)
            w.manor.lord_coin += fee
        old_hid = wife.household
        man.spouse, wife.spouse = wife.id, man.id
        wife.surname = man.surname
        target = h
        if man.id != h.head:
            hd = w.head(h)
            if w.manor.vacant or (hd and hd.spouse):  # set up a new household (on an empty holding if any)
                target = _new_household(w, man, h, r)
        wife.household = target.id
        man.household = target.id
        if wh.active and wh.head == wife.id:
            _succession(w, wh)
        w.emit("MARRIAGE", f"{man.name} married {wife.first}, formerly of {w.hh_label(old_hid)}"
               if old_hid in w.households else f"{man.name} married {wife.first}.",
               hh=[target.id, old_hid], persons=[man.id, wife.id], gossip=True)
    # re-let vacant holdings to landless households with an adult man
    m = w.manor
    landless = [h for h in w.active_households() if h.holding in ("landless", "cottar")]
    landless.sort(key=lambda h: (h.holding != "landless", -w.monthly_need(h.id), h.id))
    while m.vacant and landless:
        v = m.vacant.pop(0)
        h = landless.pop(0)
        old = h.holding
        h.holding = v["holding"]
        fine = _pay(w, h, 24 if v["holding"] in ("virgate", "half") else 8)
        m.lord_coin += fine
        w.emit("NEW_TENANT", f"{w.hh_label(h.id)} took up an empty {v['holding']} holding "
               f"(previously {old}), paying {fine:.0f}d entry fine.", hh=[h.id], lord_knows=True)
    # reeve election if vacant
    if m.reeve is None:
        c = [h for h in w.active_households() if h.tenure == "villein" and h.holding in ("virgate", "half")]
        if c:
            m.reeve = r.choice(c).head
            w.emit("REEVE_ELECTED", f"{w.persons[m.reeve].name} was chosen as reeve.",
                   knowers=[h.id for h in w.active_households()] + [LORD], gossip=False)


def _new_household(w: World, man, parent, r):
    from .world import Household
    v = w.manor.vacant.pop(0) if w.manor.vacant else {"holding": "landless", "tenure": parent.tenure}
    nh = Household(w.next_hid, man.surname, v["holding"], v["tenure"], grain=0.0, coin=0.0)
    w.next_hid += 1
    if v["holding"] != "landless":
        fine = _pay(w, parent, 12, keep_months=3)
        w.manor.lord_coin += fine
        w.emit("NEW_TENANT", f"{man.name} took up an empty {v['holding']} holding on his marriage, "
               f"paying {fine:.0f}d entry fine.", hh=[parent.id], lord_knows=True)
    w.households[nh.id] = nh
    nh.head = man.id
    gift = min(parent.grain * 0.15, 10.0)
    parent.grain -= gift
    nh.grain = gift
    nh.unrest = parent.unrest
    nh.neighbours[str(parent.id)] = 0.9
    parent.neighbours[str(nh.id)] = 0.9
    for k, s in list(parent.neighbours.items()):
        if k != str(nh.id) and r.random() < 0.5:
            nh.neighbours[k] = 0.3
            w.households[int(k)].neighbours[str(nh.id)] = 0.3
    return nh


# ---- monthly economy -------------------------------------------------------
def harvest(w: World):
    m = w.manor
    year = w.t // 12
    r = stream(w.seed, year, "harvest")
    m.yield_ratio = max(1.6, r.gauss(4.0, 0.75))
    expected = 4.0
    m.price = round(7.0 * (expected / m.yield_ratio) ** 1.1 * (1.0 + 0.0), 2)
    total_tithe = 0.0
    for h in w.active_households():
        acres = ACRES[h.holding]
        sown = acres * 2 / 3
        gross = sown * 2 * m.yield_ratio
        if h.tenure == "villein" and h.refused_service_until < w.t:
            gross *= 1 - 0.05 * m.services_days
        tithe = gross * 0.1
        seed_kept = sown * 2
        net = max(0.0, gross - tithe - seed_kept)
        h.grain += net
        total_tithe += tithe
        # sell surplus above 14 months
        surplus = h.grain - 14 * w.monthly_need(h.id)
        if surplus > 0:
            h.grain -= surplus
            h.coin += surplus * m.price * 0.85
    quality = "good" if m.yield_ratio >= 4.6 else ("poor" if m.yield_ratio < 3.2 else "middling")
    w.emit("HARVEST", f"The harvest was {quality} (about {m.yield_ratio:.1f} bushels reaped for each sown); "
           f"grain sells at {m.price:.1f}d a bushel.", gossip=False,
           knowers=[h.id for h in w.active_households()] + [LORD], data={"yield": round(m.yield_ratio, 2)})
    for h in w.active_households():
        if quality == "good":
            _bump(h, -0.1)
        elif quality == "poor":
            _bump(h, 0.08)


def consume_and_earn(w: World):
    m = w.manor
    for h in w.active_households():
        days = _desired_days(w, h) * m.employment
        h.coin += days * m.paid_wage
        need = w.monthly_need(h.id)
        if need <= 0:
            h.hunger = 0.0
            continue
        eat = min(h.grain, need)
        h.grain -= eat
        short = need - eat
        if short > 0:
            buy = min(short, h.coin / m.price)
            h.coin -= buy * m.price
            short -= buy
        h.hunger = round(short / need, 3)
        if h.hunger > 0.25:
            w.emit("HUNGER", f"{w.hh_label(h.id)} is going hungry.", hh=[h.id], gossip=True,
                   data={"hunger": h.hunger})


def quarter_day(w: World):
    m = w.manor
    for h in w.active_households():
        due = RENT_Q[h.holding] * m.rent_level
        if h.withhold_rent_until >= w.t:
            h.debt_lord += due
            eid = w.emit("RENT_WITHHELD", f"{w.hh_label(h.id)} refused to pay its {due:.0f}d rent at "
                         f"{QUARTER_DAYS[w.t % 12]}.", hh=[h.id], lord_knows=True)
            m.unfined.append(eid)
            h.withhold_rent_until = -1
            continue
        paid = _pay(w, h, due)
        m.lord_coin += paid
        if paid + 0.01 < due:
            h.debt_lord += due - paid
            h.bad_quarters += 1
            eid = w.emit("RENT_ARREARS", f"{w.hh_label(h.id)} could pay only {paid:.0f}d of its {due:.0f}d rent; "
                         f"arrears now {h.debt_lord:.0f}d.", hh=[h.id], lord_knows=True, gossip=False)
            if h.bad_quarters >= 2:
                m.unfined.append(eid)
        else:
            h.bad_quarters = 0
        cap = 8 * RENT_Q[h.holding] * m.rent_level
        if h.debt_lord > cap:
            h.debt_lord = cap
        burden = paid / max(1.0, h.coin + h.grain * m.price + paid)
        _bump(h, 0.15 * burden)


def update_unrest(w: World):
    m = w.manor
    mi = w.t % 12
    for h in w.active_households():
        u = 0.05 + (h.unrest - 0.05) * 0.9
        u += 0.25 * h.hunger
        if h.debt_lord > 0:
            u += 0.015
        if m.wage_cap and m.market_wage > WAGE_CAP and h.holding in ("cottar", "landless"):
            u += 0.02
        u += 0.015 * min(3.0, w.grievance_weight(h))
        if mi in (5, 11):  # Midsummer and Christmas festivities
            u -= 0.03
        h.unrest = round(min(1.0, max(0.0, u)), 4)
        for g in h.grievances:
            g["weight"] = round(g["weight"] * 0.97, 4)
        h.grievances = [g for g in h.grievances if g["weight"] >= 0.05][-12:]


def threshold(w: World, h) -> float:
    hd = w.head(h)
    b = hd.boldness if hd else 0.5
    g = min(2.0, w.grievance_weight(h, ("lord", "crown")))
    return min(0.95, max(0.05, 0.75 - 0.3 * b - 0.2 * g))


def cascade(w: World, leaders: set, joined: set, abstain: set):
    """Threshold cascade over the neighbour graph. Returns the mobilised set."""
    act = {h.id: h for h in w.active_households()}
    mob = set(leaders) | set(joined)
    if not leaders and not joined:
        return mob
    changed = True
    while changed:
        changed = False
        for hid, h in sorted(act.items()):
            if hid in mob or hid in abstain or h.unrest < JOIN_UNREST:
                continue
            tot = sum(s for n, s in h.neighbours.items() if int(n) in act)
            if tot <= 0:
                continue
            share = sum(s for n, s in h.neighbours.items() if int(n) in mob) / tot
            if share >= threshold(w, h):
                mob.add(hid)
                changed = True
    return mob


def resolve_mobilisation(w: World, leaders: set, joined: set, abstain: set):
    m = w.manor
    act = w.active_households()
    if not leaders and not joined:
        return
    mob = cascade(w, leaders, joined, abstain)
    r = stream(w.seed, w.t, "rising")
    need = max(5, math.ceil(0.25 * len(act)))
    names_l = ", ".join(w.hh_label(x) for x in sorted(leaders)) or "no clear leader"
    if len(mob) < need:
        culprits = sorted(leaders) or sorted(joined) or sorted(mob)
        n = len(mob)
        eid = w.emit("MUSTER_FAILED", f"An attempt to rouse the village (led by {names_l}) gathered only "
                     f"{n} household{'s' if n != 1 else ''} and came to nothing.",
                     hh=culprits + sorted(mob - set(culprits)))
        if r.random() < 0.5:
            w.knows[eid].add(LORD)
            m.unfined.append(eid)
        return
    m.risings += 1
    m.crisis_until = max(m.crisis_until, w.t + 3)
    frac = len(mob) / len(act)
    force = m.crown_force_until >= w.t
    p_burn = 0.25 + 0.4 * (frac - 0.25) / 0.75 + (0.15 if len(leaders) >= 2 else 0) - (0.35 if force else 0)
    allk = [h.id for h in act] + [LORD]
    w.emit("RISING", f"{len(mob)} of {len(act)} households rose against the lord, led by {names_l}.",
           hh=sorted(mob), knowers=allk, data={"mobilised": len(mob), "leaders": sorted(leaders)})
    if r.random() < p_burn:
        for h in act:
            h.debt_lord = 0.0
            h.bad_quarters = 0
        m.unfined = []
        m.lord_coin = max(0.0, m.lord_coin - 100)
        for hid in mob:
            w.resolve_grievances(w.households[hid], "lord", 0.5)
            _bump(w.households[hid], -0.2)
        w.emit("RECORDS_BURNED", "The rebels broke into the manor house and burned the court rolls and "
               "rentals; all record of arrears is lost.", knowers=allk)
        p_rep = 0.9 if force else 0.6
    else:
        for hid in mob:
            h = w.households[hid]
            _bump(h, -0.15)
        w.emit("DISPERSED", "The crowd was faced down at the manor gate and dispersed; the lord's men "
               "took note of the ringleaders.", knowers=allk)
        p_rep = 0.8 if force else 0.3
    if r.random() < p_rep:
        m.reprisal_at = w.t + r.randint(2, 5)
        m.reprisal_targets = sorted(mob)
        m.reprisal_leaders = sorted(leaders)
    for h in act:
        h.mobilised = False


def reprisal(w: World):
    m = w.manor
    if m.reprisal_at != w.t:
        return
    r = stream(w.seed, w.t, "reprisal")
    allk = [h.id for h in w.active_households()] + [LORD]
    eid = w.emit("COMMISSION", "A royal commission sat at the manor to punish the rising.", knowers=allk)
    for hid in m.reprisal_targets:
        h = w.households.get(hid)
        if not h or not h.active:
            continue
        fine = max(6.0, h.coin * 0.3)
        paid = _pay(w, h, fine)
        m.lord_coin += paid * 0.5
        _bump(h, -0.25)
        w.add_grievance(h, "crown", eid, 0.4, "the royal commission imposed a fine for the rising")
        if hid in m.reprisal_leaders and r.random() < 0.4:
            hd = w.head(h)
            if hd:
                for n in h.neighbours:
                    nb = w.households[int(n)]
                    w.add_grievance(nb, "lord", eid, 0.3 if h.neighbours[n] > 0.8 else 0.1,
                                    f"{hd.name} was hanged after the rising")
                w.add_grievance(h, "lord", eid, 0.8, f"{hd.name} was hanged after the rising")
                kill(w, hd, "hanged")
    m.reprisal_at = -1
    m.reprisal_targets, m.reprisal_leaders = [], []


def monthly_mechanics(w: World):
    """Steps 1-4 of the pipeline (calendar, exogenous, market, knowledge)."""
    mi = w.t % 12
    if mi == 0:
        january(w)
    apply_exogenous(w)
    if mi == 7:
        harvest(w)
    update_market(w)
    consume_and_earn(w)
    if mi in QUARTER_DAYS:
        quarter_day(w)
    propagate_knowledge(w)


def end_of_month(w: World):
    demography(w)
    reprisal(w)
    update_unrest(w)
    # flight of starving, desperate households is resolved in actions; dissolution of empty ones here
    for h in w.active_households():
        if not w.members(h.id):
            dissolve(w, h, "died out")


def is_decision_turn(w: World) -> bool:
    return (w.t % 12) in QUARTER_DAYS or w.t <= w.manor.crisis_until


def date(w: World) -> str:
    return date_str(w.t)
