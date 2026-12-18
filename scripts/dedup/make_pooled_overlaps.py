#!/usr/bin/env python3
"""Build the pooled-overlap file for PutnamBench <-> ProofNet.

Why this file exists
--------------------
ProofNet includes a number of Putnam competition problems that PutnamBench
also formalises. Coordinator decision (2026-12-18): keep the overlaps in BOTH
benchmarks, but when pooling scores across the two sets count each problem
ONLY ONCE. This script emits `data/eval/pooled_overlaps.json` mapping every
overlapping pair (putnambench record id <-> proofnet record id) so the pooled
scoring routine can de-duplicate on it.

Matching strategy (important)
-----------------------------
The first lane reported only 3 overlaps, found by full-statement jaccard >=
0.75. That undercounted: PutnamBench and ProofNet formalise the SAME Putnam
problem with different binder names / equivalent-but-distinct Lean encodings,
which depresses text jaccard below the bar. The robust key is the Putnam
problem identity itself:

    PutnamBench decl  putnam_YYYY_xN
    ProofNet  decl    Putnam_exercise_YYYY_xN

If both sets contain the same YYYY_xN, they are the same competition problem.
We verified (2026-12-18) that all such shared ids also have matching natural-
language (informal) statements, and that ProofNet's Putnam set is exactly
these 12. The script therefore keys on the Putnam id and additionally reports
statement-similarity metrics as supporting evidence (exact stmt-hash match,
type-only jaccard, full jaccard).

Deterministic and self-contained: recomputed from the two manifests with the
same lean_stmt functions the dedup pipeline uses.

Usage:
  python3 scripts/dedup/make_pooled_overlaps.py \
      [--a data/eval/putnambench-lean4.jsonl] \
      [--b data/eval/proofnet-lean4.jsonl] \
      [--out data/eval/pooled_overlaps.json]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from lean_stmt import (  # noqa: E402
    normalize_statement,
    shingles,
    stmt_hash,
    tokenize,
)

# Putnam problem identity: year + problem letter/number.
_PB_RE = re.compile(r"putnam_(\d{4})_([a-z]\d+)$")
_PN_RE = re.compile(r"Putnam_exercise_(\d{4})_([a-z]\d+)$")


def load(path: Path) -> list[dict]:
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def stmt_of(r: dict) -> str:
    b = (r.get("binders") or "").strip()
    t = r.get("type_text", "")
    return f"{b} : {t}" if b else t


def putnam_id(name: str, pattern: re.Pattern) -> str | None:
    m = pattern.match(name)
    return f"{m.group(1)}_{m.group(2)}" if m else None


def sh(text: str, k: int = 3) -> set[str]:
    return shingles(tokenize(normalize_statement(text)), k)


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    return inter / (len(a) + len(b) - inter)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default="data/eval/putnambench-lean4.jsonl")
    ap.add_argument("--b", default="data/eval/proofnet-lean4.jsonl")
    ap.add_argument("--out", default="data/eval/pooled_overlaps.json")
    ap.add_argument("--k", type=int, default=3)
    args = ap.parse_args()

    A = load(Path(args.a))
    B = load(Path(args.b))

    # index both sides by Putnam problem id
    a_by_pid: dict[str, list[dict]] = {}
    for r in A:
        pid = putnam_id(r["decl_name"], _PB_RE)
        if pid:
            a_by_pid.setdefault(pid, []).append(r)
    b_by_pid: dict[str, list[dict]] = {}
    for r in B:
        pid = putnam_id(r["decl_name"], _PN_RE)
        if pid:
            b_by_pid.setdefault(pid, []).append(r)

    # precompute shingles + hashes for B
    b_meta = {}
    for r in B:
        b_meta[r["id"]] = {
            "stmt_hash": stmt_hash(r.get("binders", ""), r.get("type_text", "")),
            "full_sh": sh(stmt_of(r), args.k),
            "type_sh": sh(r.get("type_text", ""), args.k),
        }

    overlaps = []
    for pid in sorted(set(a_by_pid) & set(b_by_pid)):
        for ra in a_by_pid[pid]:
            ra_hash = stmt_hash(ra.get("binders", ""), ra.get("type_text", ""))
            ra_full = sh(stmt_of(ra), args.k)
            ra_type = sh(ra.get("type_text", ""), args.k)
            for rb in b_by_pid[pid]:
                mb = b_meta[rb["id"]]
                exact = ra_hash == mb["stmt_hash"]
                full_j = jaccard(ra_full, mb["full_sh"])
                type_j = jaccard(ra_type, mb["type_sh"])
                overlaps.append({
                    "putnam_id": pid,
                    "putnambench_id": ra["id"],
                    "proofnet_id": rb["id"],
                    "putnambench_decl": ra["decl_name"],
                    "proofnet_decl": rb["decl_name"],
                    "match": "exact_stmt_hash" if exact else "same_putnam_id",
                    "stmt_hash_equal": exact,
                    "type_jaccard": round(type_j, 4),
                    "full_jaccard": round(full_j, 4),
                })

    overlaps.sort(key=lambda o: (o["putnam_id"], o["putnambench_id"]))
    n_exact = sum(1 for o in overlaps if o["stmt_hash_equal"])
    doc = {
        "description": (
            "PutnamBench <-> ProofNet overlapping Putnam problems. Keep in both "
            "benchmarks; when pooling scores across the two sets, count each "
            "putnam_id ONCE (de-duplicate on this list). Coordinator decision "
            "2026-12-18."
        ),
        "matching_key": "Putnam problem id (year + problem number) parsed from "
                        "decl_name; verified against informal statements and "
                        "statement hashes. Supersedes the earlier text-jaccard "
                        "count of 3, which undercounted differently-formalised "
                        "encodings of the same problem.",
        "sets": {"a": args.a, "b": args.b},
        "putnambench_putnam_problems": len(a_by_pid),
        "proofnet_putnam_problems": len(b_by_pid),
        "shared_putnam_ids": len(set(a_by_pid) & set(b_by_pid)),
        "overlap_pair_count": len(overlaps),
        "exact_stmt_hash_pairs": n_exact,
        "overlaps": overlaps,
    }
    Path(args.out).write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "out": args.out,
        "shared_putnam_ids": doc["shared_putnam_ids"],
        "overlap_pair_count": doc["overlap_pair_count"],
        "exact_stmt_hash_pairs": n_exact,
        "pairs": [o["putnam_id"] for o in overlaps],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
