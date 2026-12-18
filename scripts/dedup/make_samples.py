#!/usr/bin/env python3
"""Generate small, real training-candidate sample records from Physlib and
MaxwellLean training-candidate files (import-isolated per
data/eval/physics_split.json).

Selection rule (mechanical, deterministic, documented in docs/eval_dedup.md):
  - For each of 8 physics domains (ClassicalMechanics, Cosmology,
    Electromagnetism, Optics, QuantumMechanics, Relativity,
    StatisticalMechanics, Thermodynamics): take the lexicographically first
    train-candidate file with >= 3 parsed declarations; take its first 2
    parsed declarations that have a proof.
  - MaxwellLean: lexicographically first train-candidate file with >= 3
    parsed declarations; take its first declaration with a proof.

Verification (AGENTS.md: every proof in a dataset sample must have been
compiled with Lean):
  - Each distinct source file is typechecked in place with
    `lake env lean <file>` inside its checkout (one Lean process at a time,
    per the RAM rule). A file that exits 0 proves every declaration in it —
    including the extracted proof text — compiles with the checkout's
    toolchain (leanprover/lean4:v4.36.0) against the prebuilt Mathlib/Physlib.
  - A byte-level fidelity check re-normalises the source span and compares it
    with the stored statement, so the record cannot drift from the source.
  - Results are logged to data/samples/verification_log.json. Records whose
    file failed the check get provenance.verified=false and must not enter
    the SFT pool.

Outputs:
  data/samples/sft_candidates_physlib.jsonl  (statement + proof)
  data/samples/rl_candidates_physlib.jsonl   (statement only, proof=null)

Usage:
  python3 scripts/dedup/make_samples.py [--skip-lean]
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from lean_stmt import (  # noqa: E402
    decl_hash,
    extract_decl_spans,
    normalize_statement,
    stmt_hash,
    stmt_hash_squash,
    strip_comments_with_map,
    type_hash,
    type_hash_squash,
)

TODAY = date.today().isoformat()
DOMAINS = [
    "ClassicalMechanics",
    "Cosmology",
    "Electromagnetism",
    "Optics",
    "QuantumMechanics",
    "Relativity",
    "StatisticalMechanics",
    "Thermodynamics",
]
PHYSLIB_ROOT = Path("../physlib")
MAXWELL_ROOT = Path("../maxwell-lean")
PHYSLIB_REPO = "https://github.com/leanprover-community/physlib"
MAXWELL_REPO = "https://github.com/kitdev-ai/maxwell-1865-lean"
ELAN = Path("../maxwell-lean/.elan/bin")
LEAN_TIMEOUT_S = 600


def git_head(repo: Path) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()


def read_toolchain(repo: Path) -> str:
    return (repo / "lean-toolchain").read_text().strip()


def parsed_decls_with_proofs(src: str):
    import re as _re

    return [
        (d, proof, end)
        for d, proof, end in extract_decl_spans(src)
        if d.parsed and proof is not None
        # skip `instance x : C T where field := ...` syntax: the where-clause
        # is proof syntax our lexical extractor cannot split (same rule as
        # extract_eval.py)
        and not _re.search(r"\bwhere\b", d.type_text)
    ]


def select_files(split: dict) -> list[dict]:
    """Apply the mechanical selection rule; return list of
    {file, pkg, root, declswanted}."""
    candidates = {
        (c["pkg"], c["file"]) for c in split["train_candidate_files"]
    }
    picks: list[dict] = []
    for domain in DOMAINS:
        prefix = f"Physlib/{domain}/"
        files = sorted(f for pkg, f in candidates if pkg == "Physlib" and f.startswith(prefix))
        for f in files:
            path = PHYSLIB_ROOT / f
            if not path.exists():
                continue
            src = path.read_text(encoding="utf-8")
            dp = parsed_decls_with_proofs(src)
            if len(dp) >= 3:
                picks.append({"file": f, "pkg": "Physlib", "root": PHYSLIB_ROOT,
                              "take": 2})
                break
    # MaxwellLean
    mw_files = sorted(f for pkg, f in candidates if pkg == "MaxwellLean")
    for f in mw_files:
        path = MAXWELL_ROOT / f
        if not path.exists():
            continue
        src = path.read_text(encoding="utf-8")
        if len(parsed_decls_with_proofs(src)) >= 3:
            picks.append({"file": f, "pkg": "MaxwellLean", "root": MAXWELL_ROOT,
                          "take": 1})
            break
    return picks


def lake_check(root: Path, rel: str) -> dict:
    """Typecheck one file in place. One process at a time (RAM rule)."""
    import os

    env = dict(os.environ)
    env["ELAN_HOME"] = str(ELAN.parent)
    env["PATH"] = f"{ELAN}:{env.get('PATH', '')}"
    t0 = time.time()
    try:
        proc = subprocess.run(
            ["lake", "env", "lean", rel],
            cwd=str(root), env=env, capture_output=True, text=True,
            timeout=LEAN_TIMEOUT_S,
        )
        dt = time.time() - t0
        return {
            "file": rel,
            "checkout": str(root),
            "exit_code": proc.returncode,
            "seconds": round(dt, 2),
            "stderr_head": proc.stderr.strip().splitlines()[:5],
            "toolchain": (root / "lean-toolchain").read_text().strip(),
        }
    except subprocess.TimeoutExpired:
        return {
            "file": rel,
            "checkout": str(root),
            "exit_code": None,
            "seconds": round(time.time() - t0, 2),
            "stderr_head": [f"TIMEOUT after {LEAN_TIMEOUT_S}s"],
            "toolchain": (root / "lean-toolchain").read_text().strip(),
        }


def make_record(*, split: str, task: str, decl, proof: str | None,
                proof_end: int | None, clean: str,
                provenance_base: dict, fidelity: dict):
    d = decl
    if proof is not None and proof_end is not None:
        statement = f"{d.full_text} := {proof}"
    else:
        statement = d.full_text
    # fidelity: the normalised source span must equal the normalised statement
    span = clean[d.pos : proof_end] if proof_end is not None else clean[d.pos :]
    fidelity_ok = normalize_statement(span) == normalize_statement(statement)
    fidelity.update({
        "decl": d.name,
        "ok": fidelity_ok,
        "span_chars": len(span),
        "statement_chars": len(statement),
    })
    rec = {
        "id": f"{split}:{provenance_base['source_file']}::{d.name}@{d.line}",
        "split": split,
        "task": task,
        "statement": statement,
        "binders": d.binders,
        "type_text": d.type_text,
        "informal": d.docstring,
        "source_file": provenance_base["source_file"],
        "line": d.line,
        "decl_name": d.name,
        "proof": proof if split == "sft" else None,
        "provenance": provenance_base,
        "hashes": {
            "type_sha256": type_hash(d.type_text),
            "type_sha256_squash": type_hash_squash(d.type_text),
            "stmt_sha256": stmt_hash(d.binders, d.type_text),
            "stmt_sha256_squash": stmt_hash_squash(d.binders, d.type_text),
            "decl_sha256": decl_hash(d.name, d.binders, d.type_text),
        },
        "decontamination": {"status": "pending"},
    }
    return rec, fidelity_ok, fidelity


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split-manifest", default="data/eval/physics_split.json")
    ap.add_argument("--out-dir", default="data/samples")
    ap.add_argument("--skip-lean", action="store_true",
                    help="skip lake env lean verification (records stay verified=false)")
    args = ap.parse_args()

    split = json.loads(Path(args.split_manifest).read_text(encoding="utf-8"))
    physlib_commit = git_head(PHYSLIB_ROOT)
    maxwell_commit = git_head(MAXWELL_ROOT)
    physlib_tc = read_toolchain(PHYSLIB_ROOT)
    maxwell_tc = read_toolchain(MAXWELL_ROOT)
    assert split["commits"]["physlib"] == physlib_commit, (
        "physics_split.json commit differs from current Physlib checkout — "
        "re-run extract_eval.py")

    picks = select_files(split)
    print(f"selected {len(picks)} files:", file=sys.stderr)
    for p in picks:
        print(f"  {p['pkg']}: {p['file']} (take {p['take']})", file=sys.stderr)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    sft_records, rl_records = [], []
    fidelity_log = []
    lake_checks: dict[str, dict] = {}

    for pick in picks:
        root: Path = pick["root"]
        rel = pick["file"]
        path = root / rel
        src = path.read_text(encoding="utf-8")
        clean, _ = strip_comments_with_map(src)
        dp = parsed_decls_with_proofs(src)

        # verification: whole-file lake check (once per file)
        if args.skip_lean:
            check = {"file": rel, "exit_code": None, "seconds": None,
                     "stderr_head": ["skipped (--skip-lean)"], "toolchain": None}
        else:
            key = f"{root}:{rel}"
            if key not in lake_checks:
                print(f"lake env lean {rel} ...", file=sys.stderr)
                lake_checks[key] = lake_check(root, rel)
            check = lake_checks[key]
        verified = check.get("exit_code") == 0

        if pick["pkg"] == "Physlib":
            prov_base = {
                "source_repo": PHYSLIB_REPO,
                "source_commit": physlib_commit,
                "source_file": rel,
                "decl_name": None,  # filled per decl
                "license": "Apache-2.0",
                "upstream_toolchain": physlib_tc,
                "compiled_with": physlib_tc if verified else None,
                "verified_by": "lake-env-lean whole-file check" if verified else "UNVERIFIED",
                "verified": verified,
                "extracted_by": "scripts/dedup/make_samples.py",
                "extracted_at": TODAY,
            }
        else:
            prov_base = {
                "source_repo": MAXWELL_REPO,
                "source_commit": maxwell_commit,
                "source_file": rel,
                "decl_name": None,
                "license": "Apache-2.0",
                "upstream_toolchain": maxwell_tc,
                "compiled_with": maxwell_tc if verified else None,
                "verified_by": "lake-env-lean whole-file check" if verified else "UNVERIFIED",
                "verified": verified,
                "extracted_by": "scripts/dedup/make_samples.py",
                "extracted_at": TODAY,
            }

        taken = 0
        for decl, proof, proof_end in dp:
            if taken >= pick["take"]:
                break
            prov = dict(prov_base)
            prov["decl_name"] = decl.name
            fid: dict = {"file": rel}
            sft_rec, ok, fid = make_record(
                split="sft", task="statement_proving", decl=decl,
                proof=proof, proof_end=proof_end, clean=clean,
                provenance_base=prov, fidelity=fid,
            )
            fidelity_log.append(fid)
            if ok and verified:
                sft_records.append(sft_rec)
                rl_rec = dict(sft_rec)
                rl_rec["id"] = sft_rec["id"].replace("sft:", "rl:", 1)
                rl_rec["split"] = "rl"
                rl_rec["statement"] = decl.full_text  # problem-only prompt
                rl_rec["proof"] = None
                rl_records.append(rl_rec)
            taken += 1

    with open(out_dir / "sft_candidates_physlib.jsonl", "w", encoding="utf-8") as f:
        for r in sft_records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(out_dir / "rl_candidates_physlib.jsonl", "w", encoding="utf-8") as f:
        for r in rl_records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    log = {
        "generated_at": TODAY,
        "selection_rule": "see scripts/dedup/make_samples.py docstring",
        "picks": [{**p, "root": str(p["root"])} for p in picks],
        "lake_checks": list(lake_checks.values()),
        "fidelity": {
            "total": len(fidelity_log),
            "ok": sum(1 for x in fidelity_log if x["ok"]),
            "failed": [x for x in fidelity_log if not x["ok"]],
        },
        "sft_records": len(sft_records),
        "rl_records": len(rl_records),
        "note": "records whose file failed the lake check or fidelity check were "
                "dropped from the candidate files (counts above reflect only kept records)",
    }
    (out_dir / "verification_log.json").write_text(
        json.dumps(log, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "sft_records": len(sft_records),
        "rl_records": len(rl_records),
        "files_checked": len(lake_checks),
        "files_ok": sum(1 for v in lake_checks.values() if v.get("exit_code") == 0),
        "fidelity_ok": log["fidelity"]["ok"],
        "fidelity_total": log["fidelity"]["total"],
    }, indent=2), file=sys.stderr)


if __name__ == "__main__":
    main()
