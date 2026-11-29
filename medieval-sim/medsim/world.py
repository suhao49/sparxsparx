"""World state: persons, households, manor, events and knowledge.

Units: grain in bushels, money in pence (d), time in absolute months
(t = year * 12 + month_index, month_index 0 = January).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from . import names
from .rng import stream

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]

# Acres per holding type; customary rent per quarter (pence) at rent_level 1.0.
ACRES = {"virgate": 30, "half": 15, "cottar": 3, "landless": 0}
RENT_Q = {"virgate": 30, "half": 15, "cottar": 6, "landless": 2}
HOLDING_DESC = {
    "virgate": "a full virgate (about 30 acres)",
    "half": "a half-virgate (about 15 acres)",
    "cottar": "a cottage and about 3 acres",
    "landless": "a cottage with no land",
}
LORD = 0  # knower id for the lord's household / manor court


def date_str(t: int) -> str:
    return f"{MONTHS[t % 12]} {t // 12}"


@dataclass
class Person:
    id: int
    first: str
    surname: str
    sex: str
    born: int
    household: int
    alive: bool = True
    died: Optional[int] = None
    spouse: Optional[int] = None
    boldness: float = 0.5
    piety: float = 0.5

    @property
    def name(self) -> str:
        return f"{self.first} {self.surname}"

    def age(self, t: int) -> int:
        return (t - self.born) // 12


@dataclass
class Household:
    id: int
    surname: str
    holding: str
    tenure: str
    grain: float
    coin: float
    head: Optional[int] = None
    unrest: float = 0.1
    grievances: list = field(default_factory=list)  # {"target","cause","weight","text"}
    debt_lord: float = 0.0
    debts: dict = field(default_factory=dict)  # str(creditor hid) -> bushels owed
    neighbours: dict = field(default_factory=dict)  # str(hid) -> strength 0..1
    active: bool = True
    fled: bool = False
    hunger: float = 0.0
    refused_service_until: int = -1
    withhold_rent_until: int = -1
    mobilised: bool = False
    last_selected: int = -99
    bad_quarters: int = 0


@dataclass
class Manor:
    name: str
    lord_name: str
    seed: int
    start: int
    t: int
    rent_level: float = 1.0
    services_days: int = 2
    wage_cap: bool = False
    price: float = 7.0
    market_wage: float = 1.5
    paid_wage: float = 1.5
    employment: float = 1.0
    yield_ratio: float = 4.0
    lord_coin: float = 600.0
    crown_force_until: int = -1
    crisis_until: int = -1
    reeve: Optional[int] = None
    reeve_report: Optional[dict] = None
    reeve_stance: str = "accurate"
    petitions: list = field(default_factory=list)  # {"id","hh","cause","merit","t","text"}
    unfined: list = field(default_factory=list)  # event ids of offences known to lord, not yet fined
    vacant: list = field(default_factory=list)  # [{"holding","tenure"}]
    reprisal_at: int = -1
    reprisal_targets: list = field(default_factory=list)
    reprisal_leaders: list = field(default_factory=list)
    poll_tax_evaders: list = field(default_factory=list)
    fixed_rent: Optional[float] = None
    scenario: str = "historical"
    lord_info: str = "reeve"  # "reeve": lord learns via the reeve's report; "perfect": true figures
    risings: int = 0
    plague_until: int = -1
    plague_rate: float = 0.0


class World:
    def __init__(self, manor: Manor):
        self.manor = manor
        self.persons: dict[int, Person] = {}
        self.living: dict[int, Person] = {}  # insertion-ordered index of living persons
        self.households: dict[int, Household] = {}
        self.events: list[dict] = []
        self.knows: dict[int, set] = {}
        self.next_pid = 1
        self.next_hid = 1
        self.next_pet = 1
        self.exposure: dict = {}   # age group -> person-months (non-plague)
        self.deaths_by_age: dict = {}  # age group -> deaths (non-plague)

    # ---- helpers -------------------------------------------------------
    @property
    def seed(self) -> int:
        return self.manor.seed

    @property
    def t(self) -> int:
        return self.manor.t

    def members(self, hid: int) -> list[Person]:
        return [p for p in self.living.values() if p.household == hid]

    def active_households(self) -> list[Household]:
        return [h for h in sorted(self.households.values(), key=lambda h: h.id) if h.active]

    def population(self) -> int:
        return len(self.living)

    def head(self, h: Household) -> Optional[Person]:
        return self.persons.get(h.head) if h.head else None

    def hh_label(self, hid: int) -> str:
        if hid == LORD:
            return f"the lord, {self.manor.lord_name}"
        h = self.households[hid]
        hd = self.head(h)
        return f"{hd.name}'s household" if hd else f"the {h.surname} household"

    def monthly_need(self, hid: int) -> float:
        need = 0.0
        for p in self.members(hid):
            a = p.age(self.t)
            need += 1.0 if a >= 14 else (0.7 if a >= 5 else 0.4)
        return need

    def months_of_food(self, hid: int) -> float:
        need = self.monthly_need(hid)
        return self.households[hid].grain / need if need > 0 else 99.0

    def grievance_weight(self, h: Household, targets=("lord", "crown", "reeve", "church")) -> float:
        return sum(g["weight"] for g in h.grievances if g["target"] in targets)

    def add_grievance(self, h: Household, target: str, cause: int, weight: float, text: str):
        h.grievances.append({"target": target, "cause": cause, "weight": round(weight, 4), "text": text})

    def remove_person(self, p: Person):
        p.alive = False
        self.living.pop(p.id, None)

    def resolve_grievances(self, h: Household, target: str, factor: float):
        for g in h.grievances:
            if g["target"] == target:
                g["weight"] *= factor

    def new_person(self, first, surname, sex, born, hid, rng) -> Person:
        p = Person(self.next_pid, first, surname, sex, born, hid,
                   boldness=round(rng.random(), 3), piety=round(rng.random(), 3))
        self.persons[p.id] = p
        self.living[p.id] = p
        self.next_pid += 1
        return p

    # ---- events and knowledge -------------------------------------------
    def emit(self, etype: str, text: str, hh=(), persons=(), data=None,
             knowers=None, gossip=True, lord_knows=False, unrest_on_learn=0.0) -> int:
        eid = len(self.events) + 1
        ev = {"id": eid, "t": self.t, "type": etype, "text": text,
              "hh": list(hh), "persons": list(persons), "data": data or {},
              "gossip": gossip, "unrest_on_learn": unrest_on_learn}
        self.events.append(ev)
        k = set(hh) if knowers is None else set(knowers)
        if lord_knows:
            k.add(LORD)
        self.knows[eid] = k
        return eid

    def known_by(self, hid: int, since: int = -10**9, types=None) -> list[dict]:
        out = []
        for ev in reversed(self.events):  # events are chronological
            if ev["t"] < since:
                break
            if types and ev["type"] not in types:
                continue
            if hid in self.knows.get(ev["id"], ()):
                out.append(ev)
        out.reverse()
        return out

    def recent_events(self, months: int) -> list[dict]:
        out = []
        for ev in reversed(self.events):
            if self.t - ev["t"] > months:
                break
            out.append(ev)
        out.reverse()
        return out


# ---- generation ----------------------------------------------------------
PRE_PLAGUE_MIX = {"virgate": 8, "half": 12, "cottar": 14, "landless": 10}
POST_PLAGUE_MIX = {"virgate": 9, "half": 11, "cottar": 9, "landless": 3}


def generate(seed: int, start_year: int, mix: Optional[dict] = None) -> World:
    t0 = start_year * 12
    manor = Manor(names.MANOR_NAME, names.LORD_NAME, seed, t0, t0)
    if start_year >= 1351:
        manor.wage_cap = True
    w = World(manor)
    rng = stream(seed, "generate")
    mix = mix or (PRE_PLAGUE_MIX if start_year < 1349 else POST_PLAGUE_MIX)
    surnames = list(names.SURNAMES)
    rng.shuffle(surnames)
    kinds = [k for k, n in mix.items() for _ in range(n)]
    rng.shuffle(kinds)
    for i, kind in enumerate(kinds):
        surname = surnames[i % len(surnames)]
        tenure = "villein" if rng.random() < (0.75 if kind in ("virgate", "half") else 0.6) else "free"
        h = Household(w.next_hid, surname, kind, tenure, grain=0.0, coin=0.0)
        w.households[h.id] = h
        w.next_hid += 1
        _populate(w, h, rng)
        need = w.monthly_need(h.id)
        stores = {"virgate": 9, "half": 7, "cottar": 2.5, "landless": 1.5}[kind]
        h.grain = round(need * stores * rng.uniform(0.8, 1.3), 1)
        h.coin = round({"virgate": 120, "half": 60, "cottar": 20, "landless": 8}[kind]
                       * rng.uniform(0.5, 1.5), 1)
        h.unrest = round(rng.uniform(0.05, 0.2), 3)
    _link(w, rng)
    # reeve: a villein virgater or half-virgater head
    cands = [h for h in w.active_households() if h.tenure == "villein" and h.holding in ("virgate", "half")]
    if cands:
        manor.reeve = rng.choice(cands).head
    return w


def _populate(w: World, h: Household, rng):
    t0 = w.t
    if rng.random() < 0.12:  # widow-headed
        head = w.new_person(rng.choice(names.FEMALE), h.surname, "F",
                            t0 - rng.randint(30, 60) * 12 - rng.randint(0, 11), h.id, rng)
        h.head = head.id
        wife_age = head.age(t0)
    else:
        age = rng.randint(24, 58)
        head = w.new_person(rng.choice(names.MALE), h.surname, "M",
                            t0 - age * 12 - rng.randint(0, 11), h.id, rng)
        h.head = head.id
        wife_age = max(18, age - rng.randint(0, 8))
        wife = w.new_person(rng.choice(names.FEMALE), h.surname, "F",
                            t0 - wife_age * 12 - rng.randint(0, 11), h.id, rng)
        head.spouse, wife.spouse = wife.id, head.id
    # children born between wife age 20 and min(44, now)
    for a in range(20, min(45, wife_age + 1)):
        if rng.random() < 0.22:
            child_age = wife_age - a
            if child_age > 20:
                continue
            if rng.random() < (0.45 if child_age > 5 else 0.25):
                continue  # died young or left home
            sex = rng.choice("MF")
            w.new_person(rng.choice(names.MALE if sex == "M" else names.FEMALE), h.surname, sex,
                         t0 - child_age * 12 - rng.randint(0, 11), h.id, rng)
    if rng.random() < 0.15:
        sex = rng.choice("MF")
        w.new_person(rng.choice(names.MALE if sex == "M" else names.FEMALE), h.surname, sex,
                     t0 - rng.randint(60, 72) * 12, h.id, rng)


def _link(w: World, rng):
    hs = w.active_households()
    n = len(hs)
    for i, h in enumerate(hs):  # households along a street
        for off, s in ((1, 0.6), (2, 0.35)):
            for j in (i - off, i + off):
                if 0 <= j < n:
                    h.neighbours[str(hs[j].id)] = max(h.neighbours.get(str(hs[j].id), 0), s)
    for h in hs:  # kin ties
        for _ in range(rng.randint(0, 2)):
            o = rng.choice(hs)
            if o.id != h.id:
                h.neighbours[str(o.id)] = 0.85
                o.neighbours[str(h.id)] = 0.85
