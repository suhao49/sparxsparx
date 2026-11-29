"""Lord experiment (PLAN §8, Phase 3): does a model lord behave differently from the code lord,
and does the reeve's filtered report change what it does?

Conditions per seed (1380-1381, code reeve and code peasants throughout):
  llm_reeve    model lord, information via the reeve's report (bias, noise, blind spots)
  llm_perfect  model lord, exact state of the village
  code_reeve   code lord, reeve's report
  code_perfect code lord, exact state

  python experiments/lord.py setup         create the model runs
  python experiments/lord.py step          advance all model runs; print pending requests
  python experiments/lord.py analyse       write results/lord_experiment.md
"""
import json
import os
import sqlite3
import statistics as st
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from medsim import engine  # noqa: E402
from medsim.analysis import compare  # noqa: E402

SEEDS = [11, 12, 13]
CODE_SEEDS = list(range(100, 130))
START, MONTHS = 1380, 24
ROOT = os.path.join(os.path.dirname(__file__), "..", "runs", "lord")


def run_dir(seed, info):
    return os.path.join(ROOT, f"s{seed}_{info}")


def setup():
    for s in SEEDS:
        for info in ("reeve", "perfect"):
            if not os.path.exists(run_dir(s, info)):
                engine.new_run(run_dir(s, info), s, START, MONTHS, k_agents=0, llm_roles=["lord"], lord_info=info)


def step():
    done = 0
    for s in SEEDS:
        for info in ("reeve", "perfect"):
            _, stt = engine.step(run_dir(s, info))
            if stt["complete"]:
                done += 1
            for p in stt["pending"]:
                print(f"PENDING {p['request']} {p['response']}")
    print(f"complete: {done}/{len(SEEDS) * 2}")


def metrics(eng):
    w = eng.w
    ev = w.events
    cnt = lambda *ts: sum(1 for e in ev if e["type"] in ts)
    rulings = [e for e in ev if e["type"] == "RULING"]
    snaps = eng.snapshots
    return {
        "rent_end": w.manor.rent_level, "services_end": w.manor.services_days,
        "rent_changes": cnt("SET_RENT"), "fines": cnt("FINE"),
        "heavy_fines": sum(1 for e in ev if e["type"] == "FINE" and "(heavily)" in e["text"]),
        "rulings_tenant": sum(1 for e in rulings if "found for" in e["text"]),
        "rulings_lord": sum(1 for e in rulings if "found against" in e["text"]),
        "concessions": cnt("CONCESSION"), "appeals": cnt("APPEAL_TO_CROWN"),
        "lord_coin_end": round(w.manor.lord_coin), "arrears_end": snaps[-1]["arrears"],
        "mean_unrest": round(st.mean(s["mean_unrest"] for s in snaps), 3),
        "max_unrest_end": snaps[-1]["max_unrest"],
        "flights": cnt("FLIGHT"), "failed_musters": cnt("MUSTER_FAILED"), "risings": cnt("RISING"),
        "population_end": w.population(),
    }


def load_model_run(d):
    cfg = json.load(open(os.path.join(d, "config.json")))
    w = engine.build(cfg)
    eng = engine.Engine(w, engine.RunSource(d, cfg["llm_roles"], strict=True), cfg["k_agents"])
    eng.run(w.t + cfg["months"])
    return eng


def analyse():
    rows = {}
    for s in SEEDS:
        for info in ("reeve", "perfect"):
            rows[("llm_" + info, s)] = metrics(load_model_run(run_dir(s, info)))
            rows[("code_" + info, s)] = metrics(engine.headless(s, START, MONTHS, lord_info=info))
    keys = list(next(iter(rows.values())))
    conds = ["llm_reeve", "llm_perfect", "code_reeve", "code_perfect"]
    out = ["# Lord experiment", "",
           f"Seeds {SEEDS}, {START}-{START + MONTHS // 12 - 1}, one village. Lord played by Haiku subagents "
           "(llm_*) or the code policy (code_*); reeve and peasants are code policies in every condition.", "",
           "## Mean over the model seeds", "",
           "| Metric | " + " | ".join(conds) + " |", "|---|" + "---|" * len(conds)]
    for k in keys:
        out.append(f"| {k} | " + " | ".join(f"{st.mean(rows[(c, s)][k] for s in SEEDS):.2f}" for c in conds) + " |")
    out += ["", "## Per seed", "", "| Condition | Seed | rent_end | services_end | fines | concessions | appeals | "
            "rulings T/L | mean_unrest | flights | risings | lord_coin_end |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in conds:
        for s in SEEDS:
            r = rows[(c, s)]
            out.append(f"| {c} | {s} | {r['rent_end']} | {r['services_end']} | {r['fines']} | {r['concessions']} | "
                       f"{r['appeals']} | {r['rulings_tenant']}/{r['rulings_lord']} | {r['mean_unrest']} | "
                       f"{r['flights']} | {r['risings']} | {r['lord_coin_end']} |")
    code_dist = [metrics(engine.headless(s, START, MONTHS)) for s in CODE_SEEDS]
    out += ["", f"## Code lord, {len(CODE_SEEDS)} further seeds (spread of outcomes without any model)", "",
            "| Metric | mean | min | max |", "|---|---|---|---|"]
    for k in keys:
        v = [r[k] for r in code_dist]
        out.append(f"| {k} | {st.mean(v):.2f} | {min(v)} | {max(v)} |")
    out += ["", "## Model lord vs code lord in the same states (counterfactual)", ""]
    for s in SEEDS:
        for info in ("reeve", "perfect"):
            out += [f"### seed {s}, {info}", "", compare(run_dir(s, info)), ""]
    intents = []
    for s in SEEDS:
        for info in ("reeve", "perfect"):
            for line in open(os.path.join(run_dir(s, info), "decisions.jsonl")):
                r = json.loads(line)
                acts = "; ".join(r["options"][i] for i in r["choice"])
                intents.append(f"- s{s} {info} {r['date']} [{r['source']}]: {acts}\n  _{r['intent']}_")
    out += ["## All model lord decisions", ""] + intents
    path = os.path.join(os.path.dirname(__file__), "..", "results", "lord_experiment.md")
    open(path, "w").write("\n".join(out) + "\n")
    print(path)


if __name__ == "__main__":
    {"setup": setup, "step": step, "analyse": analyse}[sys.argv[1]]()
