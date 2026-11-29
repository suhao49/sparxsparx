import json
import os
import random

import pytest

from medsim import actions, engine, prompts, rules
from medsim.world import LORD


def fake_respond(pending, rnd, bad_every=0, counter=[0]):
    for p in pending:
        req = json.load(open(p["request"]))
        ids = [o["id"] for o in req["options"]]
        counter[0] += 1
        if bad_every and counter[0] % bad_every == 0:
            body = '{"choice": "Z99", "intent": "nonsense"}' if req["role"] != "lord" else "not json"
        elif req["role"] == "lord":
            body = json.dumps({"choices": [ids[-1]], "intent": "test"})  # NO_ACTION is always last
        else:
            body = json.dumps({"choice": rnd.choice(ids), "intent": "test"})
        open(p["response"], "w").write(body)


def drive(run_dir, rnd, bad_every=0):
    for _ in range(200):
        _, st = engine.step(run_dir)
        if st["complete"]:
            return st
        fake_respond(st["pending"], rnd, bad_every)
    raise AssertionError("did not complete")


def test_headless_determinism():
    a = engine.headless(5, 1378, 36)
    b = engine.headless(5, 1378, 36)
    assert engine.event_hash(a.w) == engine.event_hash(b.w)
    c = engine.headless(6, 1378, 36)
    assert engine.event_hash(a.w) != engine.event_hash(c.w)


def test_model_run_replays_identically(tmp_path):
    run = str(tmp_path / "run")
    engine.new_run(run, seed=3, start_year=1380, months=9, k_agents=2)
    st = drive(run, random.Random(1))
    cfg = json.load(open(os.path.join(run, "config.json")))
    w = engine.build(cfg)
    eng = engine.Engine(w, engine.RunSource(run, cfg["llm_roles"], strict=True), cfg["k_agents"])
    eng.run(w.t + cfg["months"])
    assert engine.event_hash(w) == st["event_hash"]
    # no responses directory needed for replay
    for f in os.listdir(os.path.join(run, "responses")):
        os.remove(os.path.join(run, "responses", f))
    _, st2 = engine.step(run)
    assert st2["complete"] and st2["event_hash"] == st["event_hash"]


def test_invalid_responses_fall_back_to_policy(tmp_path):
    run = str(tmp_path / "run")
    engine.new_run(run, seed=4, start_year=1380, months=6, k_agents=2)
    drive(run, random.Random(2), bad_every=2)
    recs = [json.loads(l) for l in open(os.path.join(run, "decisions.jsonl"))]
    fb = [r for r in recs if r["source"] == "fallback"]
    assert fb and all(r["error"] for r in fb)
    assert any(r["source"] == "llm" for r in recs)


def test_prompt_contains_only_known_events():
    eng = engine.headless(9, 1380, 18)
    w = eng.w
    for h in w.active_households()[:10]:
        known_texts = {e["text"] for e in w.known_by(h.id, since=w.t - 12)}
        for line in prompts.memory(w, h.id):
            assert line.split(") ", 1)[1] in known_texts
        unknown = [e for e in w.recent_events(12) if h.id not in w.knows[e["id"]]]
        p = prompts.peasant_prompt(w, h, actions.peasant_options(w, h))
        for e in unknown:
            if e["type"] in ("STOLE", "REEVE_REPORT", "APPEAL_TO_CROWN"):
                assert e["text"] not in p


def test_all_actions_resolve(monkeypatch):
    """Every actor picks random legal options: exercises all resolvers."""
    from medsim import policies
    r = random.Random(0)
    monkeypatch.setattr(policies, "peasant_policy", lambda w, h, opts: r.choice(opts)["id"])
    monkeypatch.setattr(policies, "reeve_policy", lambda w, opts: r.choice(opts)["id"])
    def lord(w, opts):
        ch, groups = [], set()
        for o in r.sample(opts, len(opts)):
            if o["group"] not in groups and o["action"] != "NO_ACTION" and len(ch) < 4:
                ch.append(o["id"]); groups.add(o["group"])
        return ch or [opts[-1]["id"]]
    monkeypatch.setattr(policies, "lord_policy", lord)
    eng = engine.headless(11, 1379, 36)
    assert eng.w.population() > 0
    types = {e["type"] for e in eng.w.events}
    assert {"FINE", "PETITION", "RECRUIT"} <= types


def test_validate_lord_rejects_conflicts():
    eng = engine.headless(2, 1380, 3)
    opts = actions.lord_options(eng.w)
    rent = [o["id"] for o in opts if o["action"] == "SET_RENT"]
    assert actions.validate_lord(opts, rent[:2]) is None          # two rent levels
    assert actions.validate_lord(opts, ["L999"]) is None           # unknown id
    assert actions.validate_lord(opts, [rent[0]]) is not None
    assert actions.validate_lord(opts, [opts[-1]["id"], rent[0]]) is None  # NO_ACTION + other


def test_event_and_grievance_text_is_third_person():
    eng = engine.headless(11, 1379, 48, scenario="stress")
    w = eng.w
    for e in w.events:
        assert " you" not in e["text"].lower() and "your " not in e["text"].lower(), e["text"]
    for h in w.households.values():
        for g in h.grievances:
            assert "you" not in g["text"].lower(), g["text"]
