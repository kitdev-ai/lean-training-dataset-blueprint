#!/usr/bin/env python3
"""Decontaminate training candidates against all evaluation manifests.

A training record is QUARANTINED (removed from the clean output) when:

  R1 missing_provenance — any required provenance field is missing/empty.
     Required: source_repo, source_commit, source_file, decl_name, license.
     Fail-closed: no provenance, no dataset entry.
  R2 exact_stmt_hash    — normalised binders + statement type hashes equal to
     an eval record (stmt_sha256). Binders are part of the key: distinct
     theorems sharing only a conclusion (e.g. `a = b`) do NOT collide.
  R3 squash_stmt_hash   — equal after whitespace removal
     (stmt_sha256_squash); formatting-only variants of an eval statement.
     Always out of the clean set.
  R4 near_duplicate     — exact-shingle jaccard >= --near-threshold (0.75) or
     containment >= --containment-threshold (0.90, only when the smaller
     shingle set has >= --containment-min-shingles (8) shingles) against an
     eval record. Quarantined for human review.
  R5 import_isolation   — (optional, --check-imports) the record's source file
     transitively imports a held-out physics eval file (uses
     data/eval/physics_split.json).
  R6 hash_mismatch      — record's stored hashes disagree with recomputed
     ones (corruption or hand-editing).

Inputs must be JSONL. Training records need at least `type_text` (or a
`statement` field we can parse a declaration out of) plus `provenance`.

Usage:
  python3 scripts/dedup/decontaminate.py \
      --train data/samples/sft_candidates_physlib.jsonl \
      --eval data/eval/miniF2F-test.jsonl data/eval/miniF2F-valid.jsonl \
             data/eval/putnam_bench.jsonl data/eval/proofnet-lean4.jsonl \
             data/eval/physics-eval.jsonl \
      --out-clean data/samples/sft_candidates_clean.jsonl \
      --out-quarantine data/samples/quarantine.jsonl \
      --out-report data/samples/decontam_report.json \
      [--check-imports] [--near-threshold 0.75] [--containment-threshold 0.9]
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from lean_stmt import (  # noqa: E402
    containment,
    extract_decls,
    imports_of,
    jaccard,
    normalize_statement,
    shingles,
    stmt_hash,
    stmt_hash_squash,
    tokenize,
    transitive_imports,
    type_hash,
    type_hash_squash,
)

REQUIRED_PROVENANCE = ["source_repo", "source_commit", "source_file", "decl_name", "license"]


def load_jsonl(path: Path) -> list[dict]:
    out = []
    with open(path, encoding="utf-8") as f:
        for ln, line in enumerate(f, 1):
            line = line.strip()
            if line:
                r = json.loads(line)
                r["_src"] = f"{path}:{ln}"
                out.append(r)
    return out


def get_stmt(r: dict) -> tuple[str, str] | None:
    """(binders, type_text) for hashing: prefer explicit fields; else try to
    parse a declaration out of `statement`/`full_statement`.

    NOTE: hashing must include binders (hypotheses). Type-only hashing
    collided distinct theorems sharing a conclusion (e.g. `a = b`), see
    docs/eval_dedup.md.
    """
    if r.get("type_text"):
        return r.get("binders", ""), r["type_text"]
    for field in ("statement", "full_statement", "formal_statement"):
        s = r.get(field)
        if isinstance(s, str) and s.strip():
            decls = extract_decls(s)
            if decls and decls[0].parsed:
                return decls[0].binders, decls[0].type_text
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", required=True, nargs="+", help="training candidate JSONL files")
    ap.add_argument("--eval", required=True, nargs="+", help="eval manifest JSONL files")
    ap.add_argument("--out-clean", required=True)
    ap.add_argument("--out-quarantine", required=True)
    ap.add_argument("--out-report", required=True)
    ap.add_argument("--near-threshold", type=float, default=0.75)
    ap.add_argument("--containment-threshold", type=float, default=0.90)
    ap.add_argument("--containment-min-shingles", type=int, default=8,
                    help="containment rule only fires when the smaller shingle "
                         "set has at least this many shingles (tiny fragments "
                         "contained in big statements are review-only)")
    ap.add_argument("--num-perm", type=int, default=128)
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--check-imports", action="store_true",
                    help="also enforce physics eval import isolation via physics_split.json")
    ap.add_argument("--physics-split", default="data/eval/physics_split.json")
    ap.add_argument("--physlib-root", default="../physlib")
    ap.add_argument("--maxwell-root", default="../maxwell-lean")
    args = ap.parse_args()

    # ---- load eval side ----------------------------------------------------
    eval_recs: list[dict] = []
    for p in args.eval:
        eval_recs.extend(load_jsonl(Path(p)))
    eval_exact: dict[str, list[dict]] = {}
    eval_squash: dict[str, list[dict]] = {}
    for r in eval_recs:
        st = get_stmt(r)
        if st is None:
            continue
        b, tt = st
        eval_exact.setdefault(stmt_hash(b, tt), []).append(r)
        eval_squash.setdefault(stmt_hash_squash(b, tt), []).append(r)
    for r in eval_recs:
        st = get_stmt(r)
        stmt_text = f"{st[0]} : {st[1]}" if st and st[0].strip() else (st[1] if st else "")
        toks = tokenize(normalize_statement(stmt_text))
        r["_shingles"] = shingles(toks, args.k)
    print(f"eval side: {len(eval_recs)} records from {len(args.eval)} manifests", file=sys.stderr)

    # ---- import isolation (optional) ---------------------------------------
    eval_phys_files: set[str] = set()
    pkg_roots = {
        "Physlib": [args.physlib_root],
        "MaxwellLean": [args.maxwell_root],
    }
    if args.check_imports:
        split = json.loads(Path(args.physics_split).read_text(encoding="utf-8"))
        eval_phys_files = {e["file"] for e in split["eval_files"]}

    def module_of(file_rel: str, pkg: str) -> str | None:
        # file_rel like "Physlib/Relativity/Tensors/Basic.lean" or
        # "MaxwellLean/Gauge.lean"
        parts = file_rel.removesuffix(".lean").split("/")
        if not parts:
            return None
        return ".".join(parts)

    # ---- process training side ---------------------------------------------
    clean, quarantine = [], []
    reason_counts: Counter = Counter()
    near_pairs_reported = 0

    for tp in args.train:
        for r in load_jsonl(Path(tp)):
            reasons = []
            prov = r.get("provenance") or {}
            missing = [k for k in REQUIRED_PROVENANCE if not prov.get(k)]
            if missing:
                reasons.append(f"R1 missing_provenance: {missing}")

            st = get_stmt(r)
            if st is None:
                reasons.append("R6 no_parseable_statement")
            else:
                b, tt = st
                h_exact = stmt_hash(b, tt)
                h_squash = stmt_hash_squash(b, tt)
                stored = r.get("hashes") or {}
                if stored.get("stmt_sha256") and stored["stmt_sha256"] != h_exact:
                    reasons.append("R6 hash_mismatch(stmt_sha256)")
                if stored.get("type_sha256") and stored["type_sha256"] != type_hash(tt):
                    reasons.append("R6 hash_mismatch(type_sha256)")
                if h_exact in eval_exact:
                    hits = eval_exact[h_exact]
                    reasons.append(
                        "R2 exact_stmt_hash: " + ", ".join(
                            x.get("id", "?") for x in hits[:3]
                        )
                    )
                elif h_squash in eval_squash:
                    hits = eval_squash[h_squash]
                    reasons.append(
                        "R3 squash_stmt_hash: " + ", ".join(
                            x.get("id", "?") for x in hits[:3]
                        )
                    )
                else:
                    stmt_text = f"{b} : {tt}" if b.strip() else tt
                    sh = shingles(tokenize(normalize_statement(stmt_text)), args.k)
                    if sh:
                        best = None
                        for e in eval_recs:
                            esh = e.get("_shingles")
                            if not esh or not (sh & esh):
                                continue
                            inter = len(sh & esh)
                            jac = inter / (len(sh) + len(esh) - inter)
                            cont = inter / min(len(sh), len(esh))
                            cont_fires = (
                                cont >= args.containment_threshold
                                and min(len(sh), len(esh)) >= args.containment_min_shingles
                            )
                            if jac >= args.near_threshold or cont_fires:
                                cand = (max(jac, cont), jac, cont, e)
                                if best is None or cand[0] > best[0]:
                                    best = cand
                        if best is not None:
                            _, jac, cont, e = best
                            reasons.append(
                                f"R4 near_duplicate(jaccard={jac:.3f}, "
                                f"containment={cont:.3f}): " + e.get("id", "?")
                            )

            if args.check_imports and not reasons:
                sf = (r.get("provenance") or {}).get("source_file", "")
                if sf in eval_phys_files:
                    reasons.append("R5 import_isolation: file is itself held out")
                else:
                    pkg = "Physlib" if sf.startswith("Physlib/") else (
                        "MaxwellLean" if sf.startswith("MaxwellLean/") else None)
                    if pkg:
                        mod = module_of(sf, pkg)
                        if mod:
                            import os
                            root = args.physlib_root if pkg == "Physlib" else args.maxwell_root
                            # transitive imports within the same package only
                            transit = transitive_imports(mod, {pkg: [root]})
                            bad = transit & {
                                module_of(f, pkg) for f in eval_phys_files
                                if f.startswith(pkg + "/")
                            }
                            if bad:
                                reasons.append(
                                    "R5 import_isolation: imports eval files "
                                    + ", ".join(sorted(bad)[:3])
                                )

            if reasons:
                r["_quarantine_reasons"] = reasons
                quarantine.append(r)
                for reason in reasons:
                    reason_counts[reason.split(":")[0]] += 1
            else:
                clean.append(r)

    # ---- write outputs ------------------------------------------------------
    def strip_private(recs, keep_reasons=False):
        out = []
        for r in recs:
            r = dict(r)
            reasons = r.pop("_quarantine_reasons", None)
            for k in [k for k in r if k.startswith("_")]:
                del r[k]
            if reasons is not None and keep_reasons:
                r["quarantine_reasons"] = reasons
            out.append(r)
        return out

    Path(args.out_clean).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out_clean, "w", encoding="utf-8") as f:
        for r in strip_private(clean):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(args.out_quarantine, "w", encoding="utf-8") as f:
        for r in strip_private(quarantine, keep_reasons=True):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # ---- within-train duplicates (report-only; redundancy, not leakage) ----
    # Two nearly identical training records are wasteful, not contaminating;
    # SFT packaging should collapse them. Reported here so the number is real.
    train_by_stmt: dict[str, list[dict]] = {}
    for r in clean:
        st = get_stmt(r)
        if st is None:
            continue
        train_by_stmt.setdefault(stmt_hash(*st), []).append(r)
    within_train_exact = [
        [x.get("id", "?") for x in rs]
        for rs in train_by_stmt.values() if len(rs) > 1
    ]
    within_train_near = []
    clean_list = list(clean)
    for i in range(len(clean_list)):
        ri = clean_list[i]
        sti = get_stmt(ri)
        if sti is None:
            continue
        shi = shingles(tokenize(normalize_statement(
            f"{sti[0]} : {sti[1]}" if sti[0].strip() else sti[1])), args.k)
        if not shi:
            continue
        for j in range(i + 1, len(clean_list)):
            rj = clean_list[j]
            stj = get_stmt(rj)
            if stj is None:
                continue
            shj = shingles(tokenize(normalize_statement(
                f"{stj[0]} : {stj[1]}" if stj[0].strip() else stj[1])), args.k)
            if not shj or not (shi & shj):
                continue
            inter = len(shi & shj)
            jac = inter / (len(shi) + len(shj) - inter)
            if jac >= args.near_threshold:
                within_train_near.append({
                    "a": ri.get("id"), "b": rj.get("id"),
                    "jaccard": round(jac, 4),
                })

    report = {
        "train_inputs": args.train,
        "eval_inputs": args.eval,
        "eval_records": len(eval_recs),
        "train_records": len(clean) + len(quarantine),
        "clean": len(clean),
        "quarantined": len(quarantine),
        "reason_counts": dict(reason_counts),
        "within_train_exact_duplicate_groups": within_train_exact,
        "within_train_near_duplicate_pairs": within_train_near,
        "thresholds": {
            "near_jaccard": args.near_threshold,
            "containment": args.containment_threshold,
            "containment_min_shingles": args.containment_min_shingles,
            "shingle_k": args.k,
        },
        "check_imports": args.check_imports,
    }
    Path(args.out_report).write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, indent=2, ensure_ascii=False), file=sys.stderr)
    for r in quarantine:
        print(f"QUARANTINE {r.get('id', '?')}: {r['_quarantine_reasons']}", file=sys.stderr)


if __name__ == "__main__":
    main()
