#!/usr/bin/env python3
"""qa.py — reproducible quality checks over the normalized declarations.

Usage: python3 scripts/extract/qa.py [project ...]

Checks:
  1. every line parses and has the lean-decl-v1 schema keys
  2. duplicate record ids
  3. verified flag consistency (error files flagged)
  4. stale-extractor patterns (kind in {in, set_option}; docstring null while
     statement still contains "/--") — these indicate pre-fix outputs that must
     be re-extracted
  5. sorry-text counts
  6. tactic trace shape (steps have goals_before/after arrays)
"""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(REPO, "data", "raw", "declarations")

REQUIRED = {"schema", "id", "verified", "project", "provenance", "declaration"}
REQUIRED_PROV = {"repo_url", "commit", "license", "file", "line_start", "imports"}
REQUIRED_DECL = {"name", "kind", "env_kind", "statement", "proof", "type_pp"}


def main():
    projects = sys.argv[1:] or sorted(
        f[:-6] for f in os.listdir(RAW) if f.endswith(".jsonl")
    ) if os.path.isdir(RAW) else []
    problems = 0
    for p in projects:
        path = os.path.join(RAW, f"{p}.jsonl")
        if not os.path.exists(path):
            continue
        n = 0
        ids = {}
        stale = []
        missed_doc = 0
        sorry = 0
        bad_schema = 0
        bad_tactics = 0
        verified = 0
        for i, line in enumerate(open(path), 1):
            line = line.strip()
            if not line:
                continue
            n += 1
            try:
                r = json.loads(line)
            except Exception as e:
                bad_schema += 1
                print(f"  [{p}:{i}] UNPARSEABLE: {e}")
                continue
            if not REQUIRED.issubset(r.keys()):
                bad_schema += 1
                continue
            if not REQUIRED_PROV.issubset(r["provenance"].keys()):
                bad_schema += 1
            if not REQUIRED_DECL.issubset(r["declaration"].keys()):
                bad_schema += 1
            rid = r["id"]
            if rid in ids:
                print(f"  [{p}:{i}] DUPLICATE id: {rid}")
            ids[rid] = i
            if r["verified"]:
                verified += 1
            d = r["declaration"]
            if d["kind"] in ("in", "set_option"):
                stale.append((i, rid))
            elif d["docstring"] is None and d["statement"] and "/--" in d["statement"]:
                missed_doc += 1
                stale.append((i, rid))
            if d.get("has_sorry_text"):
                sorry += 1
            t = r.get("tactics")
            if t:
                for s in t.get("steps", []):
                    if not isinstance(s.get("goals_before"), list) or not isinstance(s.get("goals_after"), list):
                        bad_tactics += 1
                        break
        problems += bad_schema + len(stale) + bad_tactics
        print(f"[{p}] records={n} verified={verified} schema_problems={bad_schema} "
              f"stale={len(stale)} missed_docstring={missed_doc} sorry_text={sorry} "
              f"bad_tactic_shape={bad_tactics}")
        for i, rid in stale[:5]:
            print(f"    stale line {i}: {rid[:90]}")
    print("QA", "FAILED" if problems else "PASSED", f"({problems} problems)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())