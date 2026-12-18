#!/usr/bin/env python3
"""Duplicate detection over JSONL statement manifests.

Detects, for one or more input JSONL files (eval manifests or training
candidate files produced by other lanes):

  1. EXACT duplicates      — equal normalised statement type (type_sha256).
  2. SQUASH duplicates     — equal after removing all whitespace
                             (type_sha256_squash); catches formatting-only
                             variants of the same statement.
  3. NEAR duplicates       — MinHash signature similarity >= threshold
                             (default 0.75) OR exact-shingle containment >=
                             threshold (default 0.90, catches a statement
                             embedded verbatim inside a longer one).

All three levels are computed pairwise *within* each input and *across* all
pairs of inputs (so eval-vs-eval leakage, e.g. physics-eval vs PutnamBench,
is visible).

Records must carry at least: id, type_text, and (preferably) hashes.* and
provenance.*. Missing hashes are recomputed from type_text.

Usage:
  python3 scripts/dedup/dedup_report.py data/eval/*.jsonl [--out report.json]
      [--minhash-threshold 0.75] [--containment-threshold 0.9] [--top 20]
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from lean_stmt import (  # noqa: E402
    containment,
    jaccard,
    minhash_signature,
    minhash_similarity,
    shingles,
    stmt_hash,
    stmt_hash_squash,
    tokenize,
    type_hash,
    type_hash_squash,
    normalize_statement,
)


def stmt_of(r: dict) -> str:
    """Full statement text used for hashing/shingling: binders + type."""
    b = (r.get("binders") or "").strip()
    t = r.get("type_text", "")
    return f"{b} : {t}" if b else t


def load_records(path: Path) -> list[dict]:
    recs = []
    with open(path, encoding="utf-8") as f:
        for ln, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError as e:
                print(f"WARN: {path}:{ln}: bad JSON ({e}); skipped", file=sys.stderr)
                continue
            r["_src_file"] = str(path)
            r["_src_line"] = ln
            h = r.setdefault("hashes", {})
            if not h.get("type_sha256"):
                h["type_sha256"] = type_hash(r.get("type_text", ""))
            if not h.get("type_sha256_squash"):
                h["type_sha256_squash"] = type_hash_squash(r.get("type_text", ""))
            if not h.get("stmt_sha256"):
                h["stmt_sha256"] = stmt_hash(r.get("binders", ""), r.get("type_text", ""))
            if not h.get("stmt_sha256_squash"):
                h["stmt_sha256_squash"] = stmt_hash_squash(
                    r.get("binders", ""), r.get("type_text", "")
                )
            recs.append(r)
    return recs


def rid(r: dict) -> str:
    return r.get("id", f"{r.get('_src_file','?')}:{r.get('_src_line','?')}")


def brief(r: dict) -> dict:
    return {
        "id": rid(r),
        "eval_set": r.get("eval_set"),
        "decl_name": r.get("decl_name"),
        "source_file": r.get("source_file"),
        "type_head": normalize_statement(r.get("type_text", ""))[:160],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", default=None)
    ap.add_argument("--minhash-threshold", type=float, default=0.75)
    ap.add_argument("--containment-threshold", type=float, default=0.90)
    ap.add_argument("--num-perm", type=int, default=128)
    ap.add_argument("--k", type=int, default=3, help="shingle size")
    ap.add_argument("--top", type=int, default=20, help="max pairs printed per level")
    args = ap.parse_args()

    groups: dict[str, list[dict]] = {}
    for p in args.inputs:
        recs = load_records(Path(p))
        groups[p] = recs
        print(f"loaded {len(recs):5d} records from {p}", file=sys.stderr)

    all_recs = [r for recs in groups.values() for r in recs]

    # ---- precompute signatures -------------------------------------------
    # Near-duplicate shingles run over the FULL statement (binders + type):
    # hypotheses are part of the problem. Type-only comparison produced
    # false positives (docs/eval_dedup.md, putnam_2012_a2 vs eq_of_val_eq).
    for r in all_recs:
        stmt_text = stmt_of(r)
        toks = tokenize(normalize_statement(stmt_text))
        r["_shingles"] = shingles(toks, args.k)
        r["_sig"] = minhash_signature(r["_shingles"], args.num_perm)

    report: dict = {
        "inputs": {p: len(recs) for p, recs in groups.items()},
        "thresholds": {
            "minhash": args.minhash_threshold,
            "containment": args.containment_threshold,
            "shingle_k": args.k,
            "num_perm": args.num_perm,
        },
        "exact_duplicates": [],
        "squash_duplicates": [],
        "same_type_only_review": [],
        "near_duplicates": [],
        "summary": {},
    }

    # ---- exact + squash grouping on stmt (binders+type) --------------------
    by_stmt: dict[str, list[dict]] = defaultdict(list)
    by_stmt_squash: dict[str, list[dict]] = defaultdict(list)
    by_type: dict[str, list[dict]] = defaultdict(list)
    for r in all_recs:
        h = r.get("hashes", {})
        stmt = stmt_of(r)
        sh = h.get("stmt_sha256") or stmt_hash(r.get("binders", ""), r.get("type_text", ""))
        r["_stmt_hash"] = sh
        ss = h.get("stmt_sha256_squash") or stmt_hash_squash(
            r.get("binders", ""), r.get("type_text", "")
        )
        r["_stmt_hash_squash"] = ss
        by_stmt[sh].append(r)
        by_stmt_squash[ss].append(r)
        by_type[h.get("type_sha256") or type_hash(stmt)].append(r)

    n_exact_groups = n_squash_groups = n_type_only = 0
    for h, rs in by_stmt.items():
        if len(rs) > 1:
            n_exact_groups += 1
            report["exact_duplicates"].append(
                {"stmt_sha256": h, "records": [brief(r) for r in rs]}
            )
    for h, rs in by_stmt_squash.items():
        if len(rs) > 1 and len({r["_stmt_hash"] for r in rs}) > 1:
            n_squash_groups += 1
            report["squash_duplicates"].append(
                {"stmt_sha256_squash": h, "records": [brief(r) for r in rs]}
            )
    # same conclusion (type) but different hypotheses: review signal only
    for h, rs in by_type.items():
        if len(rs) > 1 and len({r["_stmt_hash"] for r in rs}) > 1:
            n_type_only += 1
            report["same_type_only_review"].append(
                {"type_sha256": h, "records": [brief(r) for r in rs]}
            )

    # ---- near duplicates (exact shingle sets; corpora here are small) -----
    # Pairwise over all records is O(n^2); with ~2.3k eval records that is
    # ~2.6M comparisons. Prefilter: pairs sharing no k-shingle have jaccard,
    # containment AND (in expectation) minhash all at 0, so a single set
    # intersection decides them. MinHash is only computed when exact jaccard
    # is already >= 0.30 (MinHash estimates jaccard; a pair that far below
    # the threshold cannot plausibly score >= threshold on 128 permutations).
    # For much larger corpora, block by MinHash LSH bands first (documented
    # in docs/eval_dedup.md).
    near = []
    n = len(all_recs)
    for i in range(n):
        ri = all_recs[i]
        shi = ri["_shingles"]
        if not shi:
            continue
        for j in range(i + 1, n):
            rj = all_recs[j]
            shj = rj["_shingles"]
            if not shj:
                continue
            inter = len(shi & shj)
            if inter == 0:
                continue
            jac = inter / (len(shi) + len(shj) - inter)
            cont = inter / min(len(shi), len(shj))
            mh = (
                minhash_similarity(ri["_sig"], rj["_sig"])
                if jac >= 0.30
                else 0.0
            )
            if jac >= args.minhash_threshold or cont >= args.containment_threshold or mh >= args.minhash_threshold:
                near.append({
                    "a": brief(ri),
                    "b": brief(rj),
                    "jaccard": round(jac, 4),
                    "containment": round(cont, 4),
                    "minhash": round(mh, 4),
                })
    near.sort(key=lambda x: -max(x["jaccard"], x["containment"], x["minhash"]))
    report["near_duplicates"] = near
    report["near_duplicates_truncated"] = max(0, len(near) - args.top)

    report["summary"] = {
        "total_records": len(all_recs),
        "exact_duplicate_groups": n_exact_groups,
        "records_in_exact_groups": sum(
            len(g["records"]) for g in report["exact_duplicates"]
        ),
        "squash_duplicate_groups": n_squash_groups,
        "records_in_squash_groups": sum(
            len(g["records"]) for g in report["squash_duplicates"]
        ),
        "same_type_only_groups_review": n_type_only,
        "near_duplicate_pairs": len(near),
    }

    out = json.dumps(report, indent=2, ensure_ascii=False)
    if args.out:
        Path(args.out).write_text(out + "\n", encoding="utf-8")
        print(f"wrote {args.out}", file=sys.stderr)
    else:
        print(out)

    # human summary
    s = report["summary"]
    print(
        f"\nSUMMARY: {s['total_records']} records | "
        f"exact dup groups: {s['exact_duplicate_groups']} "
        f"({s['records_in_exact_groups']} records) | "
        f"squash dup groups: {s['squash_duplicate_groups']} | "
        f"same-type-only review groups: {s['same_type_only_groups_review']} | "
        f"near dup pairs: {s['near_duplicate_pairs']}",
        file=sys.stderr,
    )
    for g in report["exact_duplicates"][: args.top]:
        print("EXACT:", [r["id"] for r in g["records"]], file=sys.stderr)
    for g in report["squash_duplicates"][: args.top]:
        print("SQUASH:", [r["id"] for r in g["records"]], file=sys.stderr)
    for p in near[: args.top]:
        print(
            f"NEAR jac={p['jaccard']} cont={p['containment']} mh={p['minhash']}: "
            f"{p['a']['id']}  <->  {p['b']['id']}",
            file=sys.stderr,
        )


if __name__ == "__main__":
    main()
