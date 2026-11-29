"""Compare model decisions with the counterfactual code-policy choice in the same state."""
import json
import os
import sqlite3
from collections import Counter


def compare(run: str) -> str:
    con = sqlite3.connect(os.path.join(run, "sim.sqlite"))
    rows = con.execute("SELECT role, choice, policy_choice, actions FROM decisions WHERE source != 'policy'").fetchall()
    out = ["| Role | Decisions | Same action as code policy |", "|---|---|---|"]
    dist = {}
    for role in ("lord", "reeve", "peasant"):
        rs = [r for r in rows if r[0] == role]
        if not rs:
            continue
        same = 0
        llm_c, pol_c = Counter(), Counter()
        for _, ch, pc, acts in rs:
            acts = json.loads(acts)
            ch, pc = json.loads(ch), json.loads(pc)
            a = sorted(acts[i] for i in (ch if isinstance(ch, list) else [ch]))
            b = sorted(acts[i] for i in (pc if isinstance(pc, list) else [pc]))
            same += a == b
            llm_c.update(a)
            pol_c.update(b)
        out.append(f"| {role} | {len(rs)} | {same} ({100 * same / len(rs):.0f}%) |")
        dist[role] = (llm_c, pol_c)
    for role, (l, p) in dist.items():
        out.append(f"\n**{role}: action counts, model vs code policy (same states)**\n")
        out.append("| Action | Model | Code policy |\n|---|---|---|")
        for a in sorted(set(l) | set(p)):
            out.append(f"| {a} | {l.get(a, 0)} | {p.get(a, 0)} |")
    return "\n".join(out)


if __name__ == "__main__":
    import sys
    print(compare(sys.argv[1]))
