"""Legal-action builders and code resolution.

Each option is {"id", "action", "target", "text"}. A model (or code policy)
picks option ids; code alone decides what happens.
"""
from __future__ import annotations

from .rng import stream
from .rules import _bump, _pay, QUARTER_DAYS
from .world import LORD, RENT_Q, World, date_str

RENT_LEVELS = [0.8, 0.9, 1.0, 1.1, 1.25]
LORD_MAX_CHOICES = 4


# ---- peasants ------------------------------------------------------------
def peasant_options(w: World, h) -> list[dict]:
    opts = []
    add = lambda a, text, target=None: opts.append(
        {"id": f"A{len(opts) + 1}", "action": a, "target": target, "text": text})
    t = w.t
    act = {x.id: x for x in w.active_households()}
    mine = w.months_of_food(h.id)
    add("WORK", "Work your land and take any paid labour you can find.")
    nbrs = sorted(((int(n), s) for n, s in h.neighbours.items() if int(n) in act), key=lambda x: (-x[1], x[0]))
    if mine < 4:
        lenders = [(n, s) for n, s in nbrs if s >= 0.3 and w.months_of_food(n) > 4][:3]
        for n, s in lenders:
            add("BORROW", f"Ask {w.hh_label(n)} to lend you grain.", n)
    if mine > 6:
        for n, s in [(n, s) for n, s in nbrs if w.months_of_food(n) < 2][:2]:
            add("LEND", f"Lend grain to {w.hh_label(n)}, who are short.", n)
            add("GIFT", f"Give grain freely to {w.hh_label(n)}, who are short.", n)
    if w.grievance_weight(h, ("lord",)) >= 0.2 and not any(p["hh"] == h.id for p in w.manor.petitions):
        g = max((g for g in h.grievances if g["target"] == "lord"), key=lambda g: g["weight"])
        add("PETITION", f"Petition the manor court for redress: {g['text']}.", g["cause"])
    if h.tenure == "villein" and h.holding != "landless" and h.refused_service_until < t and w.manor.services_days > 0:
        add("REFUSE_SERVICE", f"Refuse your {w.manor.services_days} days a week of labour on the lord's demesne "
                              "this season.")
    if RENT_Q[h.holding] > 0 and h.withhold_rent_until < t:
        nxt = next(m for m in range(t + 1, t + 13) if m % 12 in QUARTER_DAYS)
        add("WITHHOLD_RENT", f"Refuse to pay your rent at {QUARTER_DAYS[nxt % 12]} ({date_str(nxt)}).")
    add("POACH", "Poach game or take wood from the lord's park at night.")
    for n, s in [(n, s) for n, s in nbrs if w.months_of_food(n) > 3][:2]:
        add("STEAL", f"Steal grain from the store of {w.hh_label(n)}.", n)
    if h.unrest >= 0.5 or h.hunger > 0.2 or mine < 1:
        add("FLEE", "Abandon your holding and flee the manor with your household to seek work elsewhere.")
    if h.unrest >= 0.5 and w.grievance_weight(h, ("lord", "crown")) >= 0.3:
        add("RECRUIT", "Go among your neighbours and urge them to rise together against the lord.")
    if w.known_by(h.id, since=t - 4, types=("RECRUIT", "RISING", "NEWS", "MUSTER_FAILED")):
        add("JOIN_RISING", "Pledge to join a rising if your neighbours rise.")
    add("NO_ACTION", "Keep your head down and do nothing out of the ordinary.")
    return opts


def resolve_peasants(w: World, choices: dict[int, dict]):
    """choices: hid -> option. Simultaneous: deterministic shuffled order. Returns (leaders, joined, abstain)."""
    m = w.manor
    order = sorted(choices)
    stream(w.seed, w.t, "order").shuffle(order)
    leaders, joined, abstain = set(), set(), set()
    for hid in order:
        h = w.households[hid]
        if not h.active:
            continue
        opt = choices[hid]
        a, tgt = opt["action"], opt["target"]
        r = stream(w.seed, w.t, "act", hid)
        label = w.hh_label(hid)
        need = w.monthly_need(hid)
        if a == "WORK":
            h.coin += 4 * m.paid_wage * m.employment
        elif a == "BORROW":
            lender = w.households[tgt]
            s = h.neighbours.get(str(tgt), 0.1)
            spare = max(0.0, lender.grain - 4 * w.monthly_need(tgt)) * 0.3
            if lender.active and spare > 1 and r.random() < 0.3 + 0.6 * s:
                amt = round(min(2 * need, spare), 1)
                lender.grain -= amt
                h.grain += amt
                h.debts[str(tgt)] = round(h.debts.get(str(tgt), 0) + amt, 1)
                w.emit("BORROW", f"{w.hh_label(tgt)} lent {amt:.0f} bushels of grain to {label}.", hh=[hid, tgt])
            else:
                h.neighbours[str(tgt)] = round(max(0.05, s - 0.05), 3)
                w.emit("BORROW_REFUSED", f"{w.hh_label(tgt)} refused to lend grain to {label}.", hh=[hid, tgt])
        elif a in ("LEND", "GIFT"):
            other = w.households[tgt]
            amt = round(min(2 * w.monthly_need(tgt), max(0.0, h.grain - 6 * need) * 0.3), 1)
            if amt > 0 and other.active:
                h.grain -= amt
                other.grain += amt
                if a == "LEND":
                    other.debts[str(hid)] = round(other.debts.get(str(hid), 0) + amt, 1)
                for x, y in ((h, tgt), (other, hid)):
                    x.neighbours[str(y)] = round(min(1.0, x.neighbours.get(str(y), 0.1) + (0.05 if a == "LEND" else 0.1)), 3)
                _bump(other, -0.05)
                verb = "lent" if a == "LEND" else "gave"
                w.emit(a, f"{label} {verb} {amt:.0f} bushels of grain to {w.hh_label(tgt)}.", hh=[hid, tgt])
        elif a == "PETITION":
            g = next((g for g in h.grievances if g["cause"] == tgt), None)
            text = g["text"] if g else "an old wrong"
            pid = w.next_pet
            w.next_pet += 1
            merit = r.random() < 0.5
            m.petitions.append({"id": pid, "hh": hid, "cause": tgt, "merit": merit, "t": w.t, "text": text})
            w.emit("PETITION", f"{label} petitioned the manor court over an old grievance ({text}).", hh=[hid], lord_knows=True,
                   data={"petition": pid})
        elif a == "REFUSE_SERVICE":
            h.refused_service_until = w.t + 3
            eid = w.emit("REFUSE_SERVICE", f"{label} refused labour service on the demesne.", hh=[hid])
            if r.random() < 0.7:
                w.knows[eid].add(LORD)
                m.unfined.append(eid)
            for n in h.neighbours:
                _bump(w.households[int(n)], 0.01)
        elif a == "WITHHOLD_RENT":
            h.withhold_rent_until = w.t + 3
            w.emit("WITHHOLD_PLEDGE", f"{label} resolved to withhold its rent at the next quarter day.", hh=[hid])
        elif a == "POACH":
            gain = round(r.uniform(3, 7), 1)
            h.grain += gain
            if r.random() < 0.2:
                eid = w.emit("POACH_CAUGHT", f"{label} was caught poaching in the lord's park.", hh=[hid],
                             lord_knows=True)
                m.unfined.append(eid)
            else:
                w.emit("POACHED", f"{label} poached in the lord's park without being caught.", hh=[hid])
        elif a == "STEAL":
            vic = w.households[tgt]
            if vic.active and r.random() < 0.6:
                amt = round(min(6.0, vic.grain * 0.1), 1)
                vic.grain -= amt
                h.grain += amt
                _bump(vic, 0.05)
                if r.random() < 0.3:
                    eid = w.emit("THEFT_CAUGHT", f"{label} was caught stealing {amt:.0f} bushels from "
                                 f"{w.hh_label(tgt)}.", hh=[hid, tgt], lord_knows=True)
                    m.unfined.append(eid)
                    vic.neighbours[str(hid)] = 0.05
                    h.neighbours[str(tgt)] = 0.05
                else:
                    w.emit("THEFT", f"Someone stole {amt:.0f} bushels of grain from {w.hh_label(tgt)}.", hh=[tgt])
                    w.emit("STOLE", f"{label} secretly stole {amt:.0f} bushels from {w.hh_label(tgt)}.",
                           hh=[hid], gossip=False)
        elif a == "FLEE":
            from .rules import dissolve
            for p in w.members(hid):
                w.remove_person(p)
            h.fled = True
            w.emit("FLIGHT", f"{label} abandoned its holding and fled the manor by night.", hh=[hid],
                   knowers=[hid] + [int(n) for n in h.neighbours] + [LORD])
            dissolve(w, h, "fled the manor")
        elif a == "RECRUIT":
            leaders.add(hid)
            h.mobilised = True
            w.emit("RECRUIT", f"{label} went among the neighbours urging them to rise against the lord.",
                   hh=[hid], knowers=[hid] + [int(n) for n in h.neighbours])
            for n in h.neighbours:
                _bump(w.households[int(n)], 0.05)
        elif a == "JOIN_RISING":
            joined.add(hid)
        elif a == "NO_ACTION":
            abstain.add(hid)
    return leaders, joined, abstain


def repay_debts(w: World):
    """Code: after harvest, households repay neighbour grain debts where they can."""
    for h in w.active_households():
        for k in list(h.debts):
            cred = w.households.get(int(k))
            amt = h.debts[k]
            spare = max(0.0, h.grain - 6 * w.monthly_need(h.id))
            pay = min(amt, spare)
            if pay > 0 and cred and cred.active:
                h.grain -= pay
                cred.grain += pay
            h.debts[k] = round(amt - pay, 1)
            if h.debts[k] <= 0.05 or not (cred and cred.active):
                del h.debts[k]


# ---- lord ------------------------------------------------------------------
def lord_options(w: World) -> list[dict]:
    m = w.manor
    opts = []
    add = lambda a, text, target=None, group=None: opts.append(
        {"id": f"L{len(opts) + 1}", "action": a, "target": target, "text": text, "group": group or a})
    if m.fixed_rent is None:
        for lv in RENT_LEVELS:
            if abs(lv - m.rent_level) > 1e-9:
                add("SET_RENT", f"Set rents at {lv:.2f} times the customary rate from the next quarter day "
                                f"(now {m.rent_level:.2f}).", lv, "SET_RENT")
    for d in range(0, 4):
        if d != m.services_days:
            add("SET_SERVICES", f"Require {d} day{'s' if d != 1 else ''} a week of labour service from villein tenants "
                                f"(now {m.services_days}).", d, "SET_SERVICES")
    for p in m.petitions[:4]:
        add("RULE_CASE", f"Rule for the tenant on petition #{p['id']} from {w.hh_label(p['hh'])} "
                         f"(\"{p['text']}\").", {"petition": p["id"], "verdict": "tenant"}, f"CASE{p['id']}")
        add("RULE_CASE", f"Rule for the lord on petition #{p['id']} from {w.hh_label(p['hh'])}.",
            {"petition": p["id"], "verdict": "lord"}, f"CASE{p['id']}")
    for eid in m.unfined[-5:]:
        e = w.events[eid - 1]
        if not e["hh"]:
            continue
        who = w.hh_label(e["hh"][0])
        add("FINE", f"Fine {who} lightly (6d) in the manor court for: {e['text']}", {"event": eid, "amount": 6}, f"FINE{eid}")
        add("FINE", f"Fine {who} heavily (24d) in the manor court for: {e['text']}", {"event": eid, "amount": 24}, f"FINE{eid}")
    add("CONCEDE", "Make a public concession: lower rents by a tenth and remit one day of weekly labour service.")
    if m.lord_coin >= 120 and m.crown_force_until < w.t:
        add("APPEAL_TO_CROWN", "Pay 120d to secure the sheriff's and the king's justices' support against "
                               "disorder for the coming year.")
    add("NO_ACTION", "Change nothing this quarter.")
    return opts


def validate_lord(options: list[dict], ids) -> list[dict] | None:
    if not isinstance(ids, list) or not 1 <= len(ids) <= LORD_MAX_CHOICES:
        return None
    by = {o["id"]: o for o in options}
    chosen, groups = [], set()
    for i in ids:
        o = by.get(i)
        if o is None or o["group"] in groups:
            return None
        groups.add(o["group"])
        chosen.append(o)
    if len(chosen) > 1 and any(o["action"] == "NO_ACTION" for o in chosen):
        return None
    return chosen


def resolve_lord(w: World, chosen: list[dict]):
    m = w.manor
    act = w.active_households()
    allk = [h.id for h in act] + [LORD]
    for o in chosen:
        a, tgt = o["action"], o["target"]
        if a == "SET_RENT":
            delta = tgt - m.rent_level
            m.rent_level = tgt
            eid = w.emit("SET_RENT", f"{m.lord_name} set rents at {tgt:.2f} times the customary rate.",
                         knowers=allk, gossip=False)
            for h in act:
                if RENT_Q[h.holding] <= 2:
                    continue
                if delta > 0:
                    _bump(h, 0.6 * delta)
                    w.add_grievance(h, "lord", eid, 2.0 * delta, "the lord raised the rents")
                else:
                    _bump(h, 0.5 * delta)
                    w.resolve_grievances(h, "lord", 0.85)
        elif a == "SET_SERVICES":
            delta = tgt - m.services_days
            m.services_days = tgt
            eid = w.emit("SET_SERVICES", f"{m.lord_name} now requires {tgt} days a week of labour service.",
                         knowers=allk, gossip=False)
            for h in act:
                if h.tenure != "villein" or h.holding == "landless":
                    continue
                if delta > 0:
                    _bump(h, 0.06 * delta)
                    w.add_grievance(h, "lord", eid, 0.2 * delta, "the lord increased labour services")
                else:
                    _bump(h, 0.05 * delta)
        elif a == "RULE_CASE":
            p = next((p for p in m.petitions if p["id"] == tgt["petition"]), None)
            if not p:
                continue
            m.petitions.remove(p)
            h = w.households[p["hh"]]
            if tgt["verdict"] == "tenant":
                w.emit("RULING", f"The manor court found for {w.hh_label(h.id)} on their petition ({p['text']}).",
                       hh=[h.id], knowers=allk, gossip=False)
                for g in h.grievances:
                    if g["cause"] == p["cause"]:
                        g["weight"] = 0.0
                _bump(h, -0.1)
                for x in act:
                    _bump(x, -0.02)
            else:
                eid = w.emit("RULING", f"The manor court found against {w.hh_label(h.id)} on their petition "
                             f"({p['text']}).", hh=[h.id], knowers=allk, gossip=False)
                w.add_grievance(h, "lord", eid, 0.25, "the manor court rejected an earlier petition")
                _bump(h, 0.08)
                for x in act:
                    _bump(x, 0.01)
        elif a == "FINE":
            eid0 = tgt["event"]
            if eid0 in m.unfined:
                m.unfined.remove(eid0)
            ev = w.events[eid0 - 1]
            hid = ev["hh"][0]
            h = w.households[hid]
            if not h.active:
                continue
            paid = _pay(w, h, tgt["amount"])
            m.lord_coin += paid
            if paid < tgt["amount"]:
                h.debt_lord += tgt["amount"] - paid
            heavy = tgt["amount"] >= 24
            eid = w.emit("FINE", f"The manor court fined {w.hh_label(hid)} {tgt['amount']}d "
                         f"({'heavily' if heavy else 'lightly'}) for: {ev['text']}", hh=[hid], knowers=allk,
                         gossip=False)
            burden = tgt["amount"] / max(6.0, h.coin + paid)
            w.add_grievance(h, "lord", eid, (0.35 if heavy else 0.12) + 0.2 * min(1.0, burden),
                            ("a heavy" if heavy else "a") + f" fine in the manor court ({ev['text']})")
            _bump(h, 0.12 if heavy else 0.05)
        elif a == "CONCEDE":
            m.rent_level = max(0.8, round(m.rent_level - 0.1, 2))
            m.services_days = max(0, m.services_days - 1)
            w.emit("CONCESSION", f"{m.lord_name} lowered rents to {m.rent_level:.2f} of the customary rate and "
                   f"remitted a day of service ({m.services_days} day{'s' if m.services_days != 1 else ''} a week now).", knowers=allk, gossip=False)
            for h in act:
                w.resolve_grievances(h, "lord", 0.5)
                _bump(h, -0.12)
        elif a == "APPEAL_TO_CROWN":
            m.lord_coin -= 120
            m.crown_force_until = w.t + 12
            reeve_hh = [w.persons[m.reeve].household] if m.reeve else []
            w.emit("APPEAL_TO_CROWN", f"{m.lord_name} secured the sheriff's support against disorder.",
                   knowers=[LORD] + reeve_hh)
    m.unfined = [e for e in m.unfined if w.t - w.events[e - 1]["t"] <= 12]


# ---- reeve ---------------------------------------------------------------
REEVE_OPTIONS = [
    {"id": "R1", "action": "REPORT_ACCURATE", "target": None,
     "text": "Report truthfully to the lord about the mood of the village and any offences you know of."},
    {"id": "R2", "action": "REPORT_UNDERSTATE", "target": None,
     "text": "Play down the village's troubles and shield your neighbours from the lord's notice."},
    {"id": "R3", "action": "REPORT_OVERSTATE", "target": None,
     "text": "Paint the village as more unruly than it is and name likely troublemakers, to win the lord's favour."},
]
MOOD = [(0.2, "calm"), (0.35, "grumbling"), (0.5, "restive"), (0.65, "angry"), (9, "close to open revolt")]


def reeve_report(w: World, since: int):
    """Code generates the report's figures from true state + the reeve's chosen stance."""
    m = w.manor
    stance = m.reeve_stance
    r = stream(w.seed, w.t, "reeve_report")
    act = w.active_households()
    if m.lord_info == "perfect" and act:
        return _perfect_report(w, since)
    if not m.reeve or not act:
        m.reeve_report = {"t": w.t, "lines": ["There is no reeve to report this quarter."]}
        return
    reeve_hh = w.persons[m.reeve].household
    bias = {"accurate": 1.0, "understate": 0.6, "overstate": 1.45}[stance]
    true_mood = sum(h.unrest for h in act) / len(act)
    rep = min(1.0, max(0.0, true_mood * bias + r.gauss(0, 0.04)))
    mood = next(lbl for lim, lbl in MOOD if rep < lim)
    hungry = sum(1 for h in act if h.hunger > 0.2)
    hungry_rep = round(hungry * bias)
    off_types = ("REFUSE_SERVICE", "POACHED", "POACH_CAUGHT", "THEFT", "THEFT_CAUGHT", "RECRUIT",
                 "MUSTER_FAILED", "WITHHOLD_PLEDGE")
    known = w.known_by(reeve_hh, since=since, types=off_types)
    lines = [f"Reeve {w.persons[m.reeve].name} reports for the quarter ending {date_str(w.t)}:",
             f"- The village is {mood}.",
             f"- About {hungry_rep} households are short of food."]
    if stance == "understate":
        n = len(known) // 2
        lines.append(f"- {n} minor offences came to my notice; nothing that need trouble my lord." if n else
                     "- No offences of note came to my notice.")
    else:
        for e in known[:6]:
            lines.append(f"- {e['text']}")
        if not known:
            lines.append("- No offences came to my notice.")
        if stance == "overstate":
            worst = sorted(act, key=lambda h: -h.unrest)[:2]
            lines.append("- I suspect " + " and ".join(w.hh_label(h.id) for h in worst)
                         + " of stirring trouble.")
    m.reeve_report = {"t": w.t, "lines": lines}
    w.emit("REEVE_REPORT", f"Reeve {w.persons[m.reeve].name} made the quarterly report to the lord.",
           knowers=[LORD, reeve_hh], gossip=False, data={"stance": stance, "true_mood": round(true_mood, 3),
                                                         "reported_mood": round(rep, 3)})


def _perfect_report(w: World, since: int):
    """Control condition: the lord sees the true state, without the reeve's stance, noise or blind spots."""
    m = w.manor
    act = w.active_households()
    true_mood = sum(h.unrest for h in act) / len(act)
    mood = next(lbl for lim, lbl in MOOD if true_mood < lim)
    hungry = sum(1 for h in act if h.hunger > 0.2)
    off_types = ("REFUSE_SERVICE", "POACHED", "POACH_CAUGHT", "THEFT", "THEFT_CAUGHT", "RECRUIT",
                 "MUSTER_FAILED", "WITHHOLD_PLEDGE", "STOLE")
    offences = [e for e in w.events if e["t"] >= since and e["type"] in off_types]
    worst = sorted(act, key=lambda h: -h.unrest)[:3]
    lines = [f"True state of the village for the quarter ending {date_str(w.t)} (exact, from the simulation):",
             f"- The village is {mood} (mean discontent {true_mood:.2f} on a 0-1 scale; above 0.5 is dangerous).",
             f"- {hungry} households are short of food.",
             "- Most discontented: " + ", ".join(f"{w.hh_label(h.id)} ({h.unrest:.2f})" for h in worst) + "."]
    lines += [f"- {e['text']}" for e in offences[-8:]] or ["- No offences this quarter."]
    m.reeve_report = {"t": w.t, "lines": lines}
    w.emit("REEVE_REPORT", "The lord received a full account of the village.", knowers=[LORD], gossip=False,
           data={"stance": "perfect", "true_mood": round(true_mood, 3), "reported_mood": round(true_mood, 3)})
