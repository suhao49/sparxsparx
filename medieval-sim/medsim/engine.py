"""Turn pipeline, decision sources and run persistence.

A run is fully determined by (config, decision log). `step` re-simulates
from the seed every time: logged decisions are reused, new model responses
are validated and appended to the log, and the run pauses at the first
decision that has neither. Replay never calls a model.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from dataclasses import asdict

from . import actions, policies, prompts, rules
from .rng import stream
from .world import World, date_str, generate

ROLES = ("lord", "reeve", "peasant")


class Pause(Exception):
    def __init__(self, requests):
        super().__init__(f"{len(requests)} decisions pending")
        self.requests = requests


# ---- decision sources -------------------------------------------------------
class PolicySource:
    """All decisions by code policy (headless / Monte Carlo)."""
    llm_roles: set = set()

    def get(self, item):
        return None

    def emit(self, items):
        raise RuntimeError("policy source never pauses")


class RunSource:
    """Decision log + response files for model-played roles."""

    def __init__(self, run_dir: str, llm_roles, strict: bool = False):
        self.dir = run_dir
        self.llm_roles = set(llm_roles)
        self.strict = strict
        self.log_path = os.path.join(run_dir, "decisions.jsonl")
        self.log = {}
        if os.path.exists(self.log_path):
            with open(self.log_path) as f:
                for line in f:
                    if line.strip():
                        rec = json.loads(line)
                        self.log[rec["key"]] = rec

    def _append(self, rec):
        self.log[rec["key"]] = rec
        with open(self.log_path, "a") as f:
            f.write(json.dumps(rec) + "\n")

    def get(self, item):
        key = item["key"]
        if key in self.log:
            return self.log[key]
        if self.strict:
            raise RuntimeError(f"replay: decision {key} missing from log; the simulation has diverged from "
                               f"the recorded run (code changed since it was produced?)")
        path = os.path.join(self.dir, "responses", key + ".json")
        if not os.path.exists(path):
            return None
        raw = open(path).read()
        chosen, intent, err = None, "", None
        try:
            txt = raw.strip()
            if txt.startswith("```"):
                txt = txt.strip("`").split("\n", 1)[1] if "\n" in txt else txt
            start, end = txt.find("{"), txt.rfind("}")
            resp = json.loads(txt[start:end + 1])
            intent = str(resp.get("intent", ""))[:400]
            chosen = item["validate"](resp)
            if chosen is None:
                err = "invalid choice"
        except Exception as e:  # malformed JSON
            err = f"parse error: {e}"
        source = "llm"
        if chosen is None:
            chosen = item["policy"]()
            source = "fallback"
        rec = {"key": key, "t": item["t"], "date": date_str(item["t"]), "role": item["role"],
               "actor": item["actor"], "source": source, "choice": chosen, "intent": intent,
               "error": err, "raw": raw[:2000],
               "meta": json.load(open(path[:-5] + ".meta.json")) if os.path.exists(path[:-5] + ".meta.json") else None,
               "options": {o["id"]: o["text"] for o in item["options"]}}
        self._append(rec)
        return rec

    def emit(self, items):
        os.makedirs(os.path.join(self.dir, "requests"), exist_ok=True)
        os.makedirs(os.path.join(self.dir, "responses"), exist_ok=True)
        out = []
        for it in items:
            req = {"key": it["key"], "role": it["role"], "date": date_str(it["t"]),
                   "prompt": it["prompt"](),
                   "options": [{"id": o["id"], "text": o["text"]} for o in it["options"]],
                   "response_path": os.path.abspath(os.path.join(self.dir, "responses", it["key"] + ".json"))}
            p = os.path.abspath(os.path.join(self.dir, "requests", it["key"] + ".json"))
            with open(p, "w") as f:
                json.dump(req, f, indent=1)
            out.append({"request": p, "response": req["response_path"], "role": it["role"]})
        raise Pause(out)


# ---- engine -----------------------------------------------------------------
class Engine:
    def __init__(self, world: World, source, k_agents: int = 3):
        self.w = world
        self.src = source
        self.k = k_agents
        self.snapshots = []
        self.decisions = []
        self.salience = []
        self.last_report_t = world.t

    def _decide(self, items):
        """Resolve a round of independent decisions; pause if any model decision is missing."""
        out, pending = {}, []
        for it in items:
            if it["role"] not in self.src.llm_roles:
                out[it["key"]] = {"choice": it["policy"](), "source": "policy"}
                continue
            rec = self.src.get(it)
            if rec is None:
                pending.append(it)
            else:
                out[it["key"]] = rec
        if pending:
            self.src.emit(pending)
        for it in items:
            rec = out[it["key"]]
            d = {"key": it["key"], "t": it["t"], "role": it["role"], "actor": it["actor"],
                 "source": rec["source"], "choice": rec["choice"], "intent": rec.get("intent", ""),
                 "options": {o["id"]: o["action"] for o in it["options"]}}
            if rec["source"] != "policy":  # counterfactual: what the code policy would have chosen (pure function)
                d["policy_choice"] = it["policy"]()
            self.decisions.append(d)
        return out

    def select_agents(self):
        w = self.w
        r = stream(w.seed, w.t, "salience")
        reeve_hh = w.persons[w.manor.reeve].household if w.manor.reeve else None
        interesting = {"FINE", "RULING", "THEFT", "THEFT_CAUGHT", "POACH_CAUGHT", "BORROW_REFUSED", "HUNGER",
                       "RECRUIT", "RISING", "COMMISSION", "TAX_COMMISSION", "DEATH", "HERIOT"}
        recent = [e for e in w.recent_events(3) if e["type"] in interesting]
        scored = []
        for h in w.active_households():
            if h.id == reeve_hh:
                continue
            inv = any(h.id in e["hh"] for e in recent)
            s = (h.unrest + 0.5 * min(2.0, w.grievance_weight(h)) + 0.4 * h.hunger + (0.5 if inv else 0)
                 + 0.3 * r.random() - (0.6 if w.t - h.last_selected <= 3 else 0))
            scored.append((round(s, 4), h.id))
        scored.sort(key=lambda x: (-x[0], x[1]))
        chosen = [hid for _, hid in scored[:self.k]]
        for s, hid in scored:
            self.salience.append({"t": w.t, "hh": hid, "score": s, "selected": hid in chosen})
        for hid in chosen:
            w.households[hid].last_selected = w.t
        return chosen

    def decision_turn(self):
        w, m = self.w, self.w.manor
        t = w.t
        # Round 1: lord decides on the previous period's reeve report.
        lopts = actions.lord_options(w)
        litem = {"key": f"t{t}_lord", "t": t, "role": "lord", "actor": 0, "options": lopts,
                 "prompt": lambda: prompts.lord_prompt(w, lopts),
                 "policy": lambda: policies.lord_policy(w, lopts),
                 "validate": lambda resp: (lambda c: [o["id"] for o in c] if c else None)(
                     actions.validate_lord(lopts, resp.get("choices")))}
        res = self._decide([litem])[litem["key"]]
        actions.resolve_lord(w, [o for o in lopts if o["id"] in res["choice"]])
        # Round 2: reeve stance + all households (selected ones by model) decide simultaneously.
        selected = set(self.select_agents()) if "peasant" in self.src.llm_roles else set()
        items, opt_map = [], {}
        if m.reeve:
            ropts = actions.REEVE_OPTIONS
            items.append({"key": f"t{t}_reeve", "t": t, "role": "reeve", "actor": m.reeve, "options": ropts,
                          "prompt": lambda: prompts.reeve_prompt(w, ropts),
                          "policy": lambda: policies.reeve_policy(w, ropts),
                          "validate": lambda resp: resp.get("choice") if resp.get("choice") in ("R1", "R2", "R3") else None})
        for h in w.active_households():
            opts = actions.peasant_options(w, h)
            opt_map[h.id] = opts
            ids = {o["id"] for o in opts}
            items.append({"key": f"t{t}_hh{h.id}", "t": t, "role": "peasant" if h.id in selected else "background",
                          "actor": h.id, "options": opts,
                          "prompt": (lambda h=h, opts=opts: prompts.peasant_prompt(w, h, opts)),
                          "policy": (lambda h=h, opts=opts: policies.peasant_policy(w, h, opts)),
                          "validate": (lambda resp, ids=ids: resp.get("choice") if resp.get("choice") in ids else None)})
        res = self._decide(items)
        if m.reeve:
            rc = res[f"t{t}_reeve"]["choice"]
            m.reeve_stance = {"R1": "accurate", "R2": "understate", "R3": "overstate"}[rc]
        choices = {}
        for hid, opts in opt_map.items():
            cid = res[f"t{t}_hh{hid}"]["choice"]
            choices[hid] = next(o for o in opts if o["id"] == cid)
        leaders, joined, abstain = actions.resolve_peasants(w, choices)
        # model-played households that did not choose to rise are not swept up by the cascade
        abstain |= {hid for hid in selected if hid in choices and choices[hid]["action"] not in ("RECRUIT", "JOIN_RISING")}
        rules.resolve_mobilisation(w, leaders, joined, abstain)
        actions.reeve_report(w, since=self.last_report_t)
        self.last_report_t = t

    def month(self):
        w = self.w
        rules.monthly_mechanics(w)
        if w.t % 12 == 7:
            actions.repay_debts(w)
        if rules.is_decision_turn(w):
            self.decision_turn()
        rules.end_of_month(w)
        self.snapshot()
        w.manor.t += 1

    def snapshot(self):
        w = self.w
        act = w.active_households()
        m = w.manor
        self.snapshots.append({
            "t": w.t, "date": date_str(w.t), "population": w.population(), "households": len(act),
            "mean_unrest": round(sum(h.unrest for h in act) / max(1, len(act)), 4),
            "max_unrest": round(max((h.unrest for h in act), default=0), 4),
            "hungry": sum(1 for h in act if h.hunger > 0.2),
            "rent_level": m.rent_level, "services": m.services_days, "price": m.price,
            "wage": round(m.paid_wage, 3), "employment": round(m.employment, 3),
            "lord_coin": round(m.lord_coin, 1), "risings": m.risings,
            "arrears": round(sum(h.debt_lord for h in act), 1),
            "grain": round(sum(h.grain for h in act), 1)})

    def run(self, t_end: int):
        while self.w.t < t_end:
            self.month()


def event_hash(w: World) -> str:
    return hashlib.sha256(json.dumps(w.events, sort_keys=True).encode()).hexdigest()


# ---- run directories -------------------------------------------------------
def new_run(run_dir, seed, start_year, months, k_agents=3, llm_roles=ROLES, scenario="historical",
            fixed_rent=None, lord_info="reeve"):
    os.makedirs(run_dir, exist_ok=True)
    cfg = {"seed": seed, "start_year": start_year, "months": months, "k_agents": k_agents,
           "llm_roles": list(llm_roles), "scenario": scenario, "fixed_rent": fixed_rent,
           "lord_info": lord_info, "code_version": _git_head()}
    with open(os.path.join(run_dir, "config.json"), "w") as f:
        json.dump(cfg, f, indent=1)
    return cfg


def _git_head():
    import subprocess
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                              cwd=os.path.dirname(__file__), timeout=5).stdout.strip() or None
    except Exception:
        return None


def build(cfg) -> World:
    w = generate(cfg["seed"], cfg["start_year"])
    w.manor.scenario = cfg.get("scenario", "historical")
    w.manor.lord_info = cfg.get("lord_info", "reeve")
    if cfg.get("fixed_rent") is not None:
        w.manor.fixed_rent = cfg["fixed_rent"]
        w.manor.rent_level = cfg["fixed_rent"]
    return w


def step(run_dir, strict=False):
    cfg = json.load(open(os.path.join(run_dir, "config.json")))
    w = build(cfg)
    src = RunSource(run_dir, cfg["llm_roles"], strict=strict)
    eng = Engine(w, src, cfg["k_agents"])
    t_end = w.t + cfg["months"]
    status = {"complete": False, "pending": []}
    try:
        eng.run(t_end)
        status["complete"] = True
        status["event_hash"] = event_hash(w)
    except Pause as p:
        status["pending"] = p.requests
        status["paused_at"] = date_str(w.t)
    write_db(run_dir, eng)
    with open(os.path.join(run_dir, "status.json"), "w") as f:
        json.dump(status, f, indent=1)
    return eng, status


def write_db(run_dir, eng):
    path = os.path.join(run_dir, "sim.sqlite")
    if os.path.exists(path):
        os.remove(path)
    con = sqlite3.connect(path)
    w = eng.w
    con.execute("CREATE TABLE events (id INTEGER PRIMARY KEY, t INT, date TEXT, type TEXT, text TEXT, hh TEXT, data TEXT, knowers TEXT)")
    con.executemany("INSERT INTO events VALUES (?,?,?,?,?,?,?,?)",
                    [(e["id"], e["t"], date_str(e["t"]), e["type"], e["text"], json.dumps(e["hh"]),
                      json.dumps(e["data"]), json.dumps(sorted(w.knows[e["id"]]))) for e in w.events])
    con.execute("CREATE TABLE decisions (key TEXT, t INT, role TEXT, actor INT, source TEXT, choice TEXT, "
                "intent TEXT, policy_choice TEXT, actions TEXT)")
    con.executemany("INSERT INTO decisions VALUES (?,?,?,?,?,?,?,?,?)",
                    [(d["key"], d["t"], d["role"], d["actor"], d["source"], json.dumps(d["choice"]), d["intent"],
                      json.dumps(d.get("policy_choice")), json.dumps(d["options"])) for d in eng.decisions])
    con.execute("CREATE TABLE salience (t INT, hh INT, score REAL, selected INT)")
    con.executemany("INSERT INTO salience VALUES (?,?,?,?)",
                    [(s["t"], s["hh"], s["score"], int(s["selected"])) for s in eng.salience])
    if eng.snapshots:
        cols = list(eng.snapshots[0])
        con.execute(f"CREATE TABLE snapshots ({', '.join(cols)})")
        con.executemany(f"INSERT INTO snapshots VALUES ({','.join('?' * len(cols))})",
                        [tuple(s[c] for c in cols) for s in eng.snapshots])
    con.execute("CREATE TABLE persons (id INT, name TEXT, sex TEXT, born INT, died INT, alive INT, household INT)")
    con.executemany("INSERT INTO persons VALUES (?,?,?,?,?,?,?)",
                    [(p.id, p.name, p.sex, p.born, p.died, int(p.alive), p.household) for p in w.persons.values()])
    con.execute("CREATE TABLE state (json TEXT)")
    con.execute("INSERT INTO state VALUES (?)", (json.dumps({
        "manor": asdict(w.manor), "households": {k: asdict(v) for k, v in w.households.items()}}),))
    con.commit()
    con.close()


def headless(seed, start_year, months, scenario="historical", fixed_rent=None, lord_info="reeve"):
    cfg = {"seed": seed, "start_year": start_year, "months": months, "scenario": scenario,
           "fixed_rent": fixed_rent, "lord_info": lord_info}
    w = build(cfg)
    eng = Engine(w, PolicySource())
    eng.run(w.t + months)
    return eng
