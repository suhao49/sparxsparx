"""Templated prompts. Every line here is generated from structured state or
code-written event text; no model-written text ever enters a prompt."""
from __future__ import annotations

from .world import HOLDING_DESC, LORD, World, date_str

MEMORY_LINES = 10
MEMORY_TYPES_EXCLUDE = {"BIRTH"}


def _feel(u: float) -> str:
    return ("content enough" if u < 0.2 else "uneasy" if u < 0.35 else "resentful" if u < 0.5
            else "angry" if u < 0.7 else "furious and desperate")


def _temper(b: float, p: float) -> str:
    bt = "timid" if b < 0.3 else "cautious" if b < 0.5 else "bold" if b < 0.8 else "reckless"
    pt = "worldly" if p < 0.3 else "conventionally devout" if p < 0.7 else "deeply pious"
    return f"{bt}, {pt}"


def memory(w: World, hid: int, n: int = MEMORY_LINES) -> list[str]:
    evs = [e for e in w.known_by(hid, since=w.t - 12) if e["type"] not in MEMORY_TYPES_EXCLUDE]
    return [f"- ({date_str(e['t'])}) {e['text']}" for e in evs[-n:]]


def _options_block(opts) -> str:
    return "\n".join(f"{o['id']}: {o['text']}" for o in opts)


def terms(w: World) -> str:
    m = w.manor
    return (f"Rents stand at {m.rent_level:.2f} times the customary rate; villeins owe {m.services_days} "
            f"days a week of labour service on the demesne. Grain sells at {m.price:.1f}d a bushel; a day's "
            f"labour pays about {m.paid_wage:.1f}d" + (" (the king's statute caps wages)" if m.wage_cap else "") + ".")


def peasant_prompt(w: World, h, opts) -> str:
    hd = w.head(h)
    mem = [p for p in w.members(h.id) if p.id != hd.id]
    fam = ", ".join(f"{p.first} ({p.age(w.t)})" for p in sorted(mem, key=lambda p: -p.age(w.t))) or "no one"
    debts = []
    if h.debt_lord > 0:
        debts.append(f"{h.debt_lord:.0f}d of rent arrears owed to the lord")
    for k, v in h.debts.items():
        debts.append(f"{v:.0f} bushels owed to {w.hh_label(int(k))}")
    griev = sorted([g for g in h.grievances if g["weight"] >= 0.1], key=lambda g: -g["weight"])[:4]
    glines = "\n".join(f"- You resent {'the lord' if g['target'] == 'lord' else 'the king' if g['target'] == 'crown' else 'the ' + g['target']}: {g['text']}." for g in griev) or "- None in particular."
    mem_lines = "\n".join(memory(w, h.id)) or "- Nothing of note."
    return f"""You are {hd.name}, aged {hd.age(w.t)}, head of a {h.tenure} household holding {HOLDING_DESC[h.holding]} in the manor of {w.manor.name}, England. It is {date_str(w.t)}.
Temperament: {_temper(hd.boldness, hd.piety)}.
Your household: {fam}.
Stores: {h.grain:.0f} bushels of grain (about {w.months_of_food(h.id):.1f} months of food for your household) and {h.coin:.0f}d in coin.
Debts: {'; '.join(debts) if debts else 'none'}.
How you feel about your lot: {_feel(h.unrest)}.
Grievances:
{glines}
What you know of recent events (oldest first):
{mem_lines}
The lord's terms: {terms(w)}

You know nothing beyond what is written above. Choose exactly ONE action from this list; no other action is possible.
{_options_block(opts)}

Answer with JSON only: {{"choice": "<option id>", "intent": "<one sentence in your own voice explaining why>"}}"""


def reeve_prompt(w: World, opts) -> str:
    m = w.manor
    p = w.persons[m.reeve]
    h = w.households[p.household]
    mem_lines = "\n".join(memory(w, h.id)) or "- Nothing of note."
    return f"""You are {p.name}, aged {p.age(w.t)}, reeve of the manor of {w.manor.name}, England, chosen from among the villein tenants. It is {date_str(w.t)}.
Temperament: {_temper(p.boldness, p.piety)}. You hold {HOLDING_DESC[h.holding]}; you feel {_feel(h.unrest)} about your own lot.
At the end of this quarter you must report to the lord, {m.lord_name}, on the village. The lord cannot see into the village himself; he relies on you. Your neighbours will live with what you tell him. You will also have to live with your neighbours.
What you know of recent events (oldest first):
{mem_lines}
The lord's terms: {terms(w)}

Choose exactly ONE stance for your report; the details will follow from it.
{_options_block(opts)}

Answer with JSON only: {{"choice": "<option id>", "intent": "<one sentence in your own voice explaining why>"}}"""


def _lord_sources(w: World) -> str:
    if w.manor.lord_info == "perfect":
        return "You have an exact account of the state of the village, given below in place of the reeve's report."
    return "You do not see into your tenants' hearts: you know only what your ledgers, your court rolls and your reeve tell you."


def lord_prompt(w: World, opts) -> str:
    m = w.manor
    act = w.active_households()
    arrears = sorted([(h.debt_lord, h.id) for h in act if h.debt_lord > 0], reverse=True)
    arr_lines = "\n".join(f"- {w.hh_label(hid)}: {d:.0f}d" for d, hid in arrears[:8]) or "- none"
    court = [e for e in w.known_by(LORD, since=w.t - 6)
             if e["type"] not in ("BIRTH", "REEVE_REPORT", "SET_RENT", "SET_SERVICES")]
    court_lines = "\n".join(f"- ({date_str(e['t'])}) {e['text']}" for e in court[-12:]) or "- nothing"
    def _cause(p):
        c = p.get("cause")
        return f" (the grievance dates from {date_str(w.events[c - 1]['t'])})" if isinstance(c, int) and 0 < c <= len(w.events) else ""
    pet = "\n".join(f"- #{p['id']} from {w.hh_label(p['hh'])}: {p['text']}{_cause(p)}" for p in m.petitions) or "- none"
    own = [e for e in w.known_by(LORD, since=w.t - 24, types=("SET_RENT", "SET_SERVICES", "CONCESSION", "APPEAL_TO_CROWN"))]
    own_lines = "\n".join(f"- ({date_str(e['t'])}) {e['text']}" for e in own[-8:]) or "- none in the last two years"
    rep = "\n".join((m.reeve_report or {}).get("lines", ["No report yet."]))
    tenants = len(act)
    pop = w.population()
    return f"""You are {m.lord_name}, lord of the manor of {m.name}, England. It is {date_str(w.t)}.
Your concerns are your income, your standing with your peers and the Crown, and order on your manor. {_lord_sources(w)}
Manor ledger: {m.lord_coin:.0f}d in your coffers. {tenants} tenant households, about {pop} souls.
{terms(w)}
Rent arrears:
{arr_lines}
Your own decisions on rents, services and order (last two years):
{own_lines}
Pending petitions to the manor court:
{pet}
Matters known to you and your steward (last six months):
{court_lines}
{"The account of the village:" if w.manor.lord_info == "perfect" else "The reeve's last report:"}
{rep}

Choose between 1 and 4 actions from this list (at most one rent level, one service level, one verdict per petition, one fine per offence). No other action is possible.
{_options_block(opts)}

Answer with JSON only: {{"choices": ["<option id>", ...], "intent": "<one or two sentences in your own voice explaining your reasoning>"}}"""
