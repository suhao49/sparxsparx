"""Narration requests, the automated narration checker, and run reports."""
from __future__ import annotations

import json
import os
import re
import sqlite3
from collections import Counter

from . import names

SKIP = {"BIRTH", "REEVE_REPORT", "STOLE", "BORROW_REFUSED", "POACHED", "WITHHOLD_PLEDGE"}
CLAIMS = {  # keyword in narration -> event types that must exist that year
    r"\brose\b|\brising\b|\buprising\b|\brevolt": {"RISING"},
    r"\bburn(ed|t|ing)\b": {"RECORDS_BURNED"},
    r"\bhang(ed|ing)\b": {"COMMISSION", "NEWS"},
    r"\bfled\b|\bflight\b": {"FLIGHT"},
    r"\bplague\b|\bpestilence\b": {"PLAGUE"},
}


def _db(run):
    return sqlite3.connect(os.path.join(run, "sim.sqlite"))


def write_request(run: str, year: int) -> str:
    con = _db(run)
    rows = con.execute("SELECT date, type, text FROM events WHERE t >= ? AND t < ? ORDER BY id",
                       (year * 12, year * 12 + 12)).fetchall()
    lines = [f"- ({d}) {txt}" for d, typ, txt in rows if typ not in SKIP]
    snaps = con.execute("SELECT date, population, households, rent_level, services FROM snapshots "
                        "WHERE t >= ? AND t < ? ORDER BY t", (year * 12, year * 12 + 12)).fetchall()
    head = f"Population went from {snaps[0][1]} to {snaps[-1][1]} souls in {snaps[-1][2]} households." if snaps else ""
    prompt = f"""You are the chronicler of the manor of {names.MANOR_NAME}, England. Write the chronicle for the year {year} in 250-400 words of plain prose, in the voice of a contemporary village chronicler.
Use ONLY the facts listed below. Do not invent people, events, numbers, or causes that are not listed. You may mention people only by the names given. You may leave out minor items.
{head}
Facts for {year} (in order):
""" + "\n".join(lines)
    os.makedirs(os.path.join(run, "requests"), exist_ok=True)
    os.makedirs(os.path.join(run, "narration"), exist_ok=True)
    resp = os.path.abspath(os.path.join(run, "narration", f"chronicle_{year}.md"))
    req = os.path.abspath(os.path.join(run, "requests", f"narration_{year}.json"))
    json.dump({"key": f"narration_{year}", "role": "narrator", "prompt": prompt, "response_path": resp},
              open(req, "w"), indent=1)
    return f"{req} -> {resp}"


def check(run: str, year: int) -> dict:
    con = _db(run)
    text = open(os.path.join(run, "narration", f"chronicle_{year}.md")).read()
    persons = con.execute("SELECT name, born, died FROM persons").fetchall()
    by_name = {}
    for nm, born, died in persons:
        by_name.setdefault(nm, []).append((born, died))
    first = set(names.MALE) | set(names.FEMALE)
    sur = sorted(names.SURNAMES, key=len, reverse=True)
    pat = re.compile(r"\b(" + "|".join(sorted(first)) + r")\s+(" + "|".join(re.escape(s) for s in sur) + r")\b")
    issues, mentioned = [], set()
    y0, y1 = year * 12, year * 12 + 12
    for m in pat.finditer(text):
        nm = f"{m.group(1)} {m.group(2)}"
        mentioned.add(nm)
    for nm in sorted(mentioned):
        recs = by_name.get(nm)
        if not recs:
            issues.append(f"unknown person: {nm}")
        elif not any(b < y1 and (d is None or d >= y0) for b, d in recs):
            issues.append(f"person not alive in {year}: {nm}")
    for sir in set(re.findall(r"\bSir\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?", text)):
        if not names.LORD_NAME.startswith(sir):
            issues.append(f"unknown knight: {sir}")
    types = {r[0] for r in con.execute("SELECT DISTINCT type FROM events WHERE t >= ? AND t < ?", (y0, y1))}
    facts = " ".join(r[0] for r in con.execute("SELECT text FROM events WHERE t >= ? AND t < ?", (y0, y1)))
    for rx, need in CLAIMS.items():
        # a keyword is supported if a matching event exists or the word occurs in that year's facts (e.g. news)
        if re.search(rx, text, re.I) and not (types & need) and not re.search(rx, facts, re.I):
            issues.append(f"claim without supporting event: /{rx}/ (needs one of {sorted(need)})")
    return {"year": year, "words": len(text.split()), "names_mentioned": sorted(mentioned),
            "issues": issues, "ok": not issues}


def report(run: str) -> str:
    recs = [json.loads(l) for l in open(os.path.join(run, "decisions.jsonl")) if l.strip()] \
        if os.path.exists(os.path.join(run, "decisions.jsonl")) else []
    con = _db(run)
    out = []
    c = Counter((r["role"], r["source"]) for r in recs)
    out.append("## Model decisions by role and source")
    for (role, src), n in sorted(c.items()):
        out.append(f"- {role}: {src} = {n}")
    out.append("\n## Model decisions")
    for r in recs:
        ch = r["choice"] if isinstance(r["choice"], list) else [r["choice"]]
        acts = "; ".join(r["options"].get(i, i) for i in ch)
        flag = f" [FALLBACK: {r['error']}]" if r["source"] == "fallback" else ""
        out.append(f"- {r['date']} {r['role']} {r['actor']}: {acts}{flag}\n  intent: {r['intent']}")
    s0 = con.execute("SELECT * FROM snapshots ORDER BY t LIMIT 1").fetchone()
    s1 = con.execute("SELECT * FROM snapshots ORDER BY t DESC LIMIT 1").fetchone()
    cols = [d[0] for d in con.execute("SELECT * FROM snapshots LIMIT 1").description]
    out.append("\n## Outcome (first vs last month)")
    for i, col in enumerate(cols):
        out.append(f"- {col}: {s0[i]} -> {s1[i]}")
    ev = con.execute("SELECT type, COUNT(*) FROM events GROUP BY type ORDER BY 2 DESC").fetchall()
    out.append("\n## Event counts\n" + ", ".join(f"{t}={n}" for t, n in ev))
    return "\n".join(out)
