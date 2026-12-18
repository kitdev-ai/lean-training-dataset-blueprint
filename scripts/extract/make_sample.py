#!/usr/bin/env python3
"""make_sample.py — build the committed 200-record sample from data/raw.

Selection (deterministic):
  1. only verified records (file re-elaborated with 0 errors under Lean v4.36.0)
  2. prefer the two small internal projects in full (they are the mission-critical
     physics targets), then fill with Physlib records that have docstrings and
     tactic traces, in stable (file, line) order
  3. exactly N=200 records, written to data/samples/declarations_sample_200.jsonl

Records are self-contained (tactic steps inline when present).

Usage: python3 make_sample.py [N]
"""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(REPO, "data", "raw", "declarations")
SAMPLES = os.path.join(REPO, "data", "samples")

PRIORITY = ["lean-physics-lib", "maxwell-lean", "physlib"]

# The committed sample must stay small; full (untruncated) records live in
# data/raw/declarations/*.jsonl (gitignored). Slimming for the sample only:
MAX_STEPS = 8        # tactic steps kept per record
MAX_GOALS = 4        # goals kept per side per step
MAX_FIELD = 400      # chars for goal type/pp strings
MAX_CONTEXT = 12     # hypotheses kept per goal


def slim_record(r):
    import copy
    r = copy.deepcopy(r)
    t = r.get("tactics")
    if not t:
        return r
    steps = t.get("steps") or []
    total = t.get("count", len(steps))
    t["count_total"] = total
    t["count"] = min(len(steps), MAX_STEPS)
    t["truncated"] = len(steps) > MAX_STEPS
    slim_steps = []
    for s in steps[:MAX_STEPS]:
        s = dict(s)
        for side in ("goals_before", "goals_after"):
            goals = s.get(side) or []
            s[side] = [slim_goal(g) for g in goals[:MAX_GOALS]]
            if len(goals) > MAX_GOALS:
                s[side + "_total"] = len(goals)
        slim_steps.append(s)
    t["steps"] = slim_steps
    return r


def slim_goal(g):
    g = dict(g)
    for k in ("type", "pp"):
        v = g.get(k)
        if isinstance(v, str) and len(v) > MAX_FIELD:
            g[k] = v[:MAX_FIELD] + " …[truncated]"
    ctx = g.get("context") or []
    if len(ctx) > MAX_CONTEXT:
        g["context_total"] = len(ctx)
        g["context"] = ctx[:MAX_CONTEXT]
    for c in g.get("context") or []:
        for k in ("type", "value?"):
            v = c.get(k)
            if isinstance(v, str) and len(v) > 200:
                c[k] = v[:200] + " …[truncated]"
    return g


def load_records():
    recs = []
    for p in PRIORITY:
        path = os.path.join(RAW, f"{p}.jsonl")
        if not os.path.exists(path):
            continue
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    recs.append(json.loads(line))
    return recs


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    recs = load_records()
    verified = [r for r in recs if r.get("verified")]

    def score(r):
        d = r["declaration"]
        s = 0
        if d.get("docstring"):
            s += 2
        if r.get("tactics", {}).get("count", 0) > 0:
            s += 3
        if d.get("kind") in ("theorem", "lemma"):
            s += 1
        return s

    def key(r):
        return (-score(r), r["provenance"]["file"] or "", r["provenance"]["line_start"] or 0,
                r["declaration"].get("name") or "")

    # Stratified selection: cap the two small internal projects so that Physlib
    # (the main physics corpus) is represented, then fill with the best physlib
    # records (docstrings + tactic traces preferred). Deterministic.
    quotas = {"lean-physics-lib": 40, "maxwell-lean": 60}
    sample = []
    remaining = n
    for p in PRIORITY:
        pool = sorted((r for r in verified if r["project"] == p), key=key)
        take = min(len(pool), quotas.get(p, remaining))
        sample.extend(pool[:take])
        remaining -= take
    if remaining > 0:
        # small pools smaller than their quota — fill from whatever is left
        chosen = {r["id"] for r in sample}
        rest = sorted((r for r in verified if r["id"] not in chosen), key=key)
        sample.extend(rest[:remaining])
    if len(sample) < n:
        print(f"WARNING: only {len(sample)} verified records available (< {n})")
    sample.sort(key=lambda r: (PRIORITY.index(r["project"]) if r["project"] in PRIORITY else 99,
                               r["provenance"]["file"] or "", r["provenance"]["line_start"] or 0))

    os.makedirs(SAMPLES, exist_ok=True)
    out = os.path.join(SAMPLES, f"declarations_sample_{len(sample)}.jsonl")
    with open(out, "w") as f:
        for r in sample:
            f.write(json.dumps(slim_record(r), ensure_ascii=False) + "\n")

    # stats
    by_proj = {}
    by_kind = {}
    tac = 0
    doc = 0
    for r in sample:
        by_proj[r["project"]] = by_proj.get(r["project"], 0) + 1
        k = r["declaration"]["kind"]
        by_kind[k] = by_kind.get(k, 0) + 1
        if r.get("tactics"):
            tac += 1
        if r["declaration"].get("docstring"):
            doc += 1
    size = os.path.getsize(out)
    print(f"wrote {out}")
    print(f"records={len(sample)} size={size/1024:.0f}KiB by_project={json.dumps(by_proj, sort_keys=True)}")
    print(f"by_kind={json.dumps(by_kind, sort_keys=True)} with_tactics={tac} with_docstring={doc}")


if __name__ == "__main__":
    main()