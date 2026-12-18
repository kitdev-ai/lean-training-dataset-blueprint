#!/usr/bin/env python3
"""Lean verification harness for the physics eval (append mode).

DESIGN (see docs/eval_dedup.md §"Harness design" for the full rationale and
the two bugs that led here):

The earlier design replaced every proof in a held-out source file with
`sorry` ("problem files"). That is fragile: Physlib code exists where a later
declaration's *elaboration* depends on an earlier declaration's proof being
definitionally true (e.g. EMPotential.lean's `action_val := rfl` is needed by
the `MulAction` instance below it); sorry-ing it makes the whole file fail to
elaborate even though no statement changed.

Append mode avoids this entirely: the ORIGINAL source file is used verbatim
(it is known to compile — verified with `lake env lean` per file), and the
candidate proof is checked as an EXTRA declaration inserted immediately after
the target declaration:

    <original file, untouched>
    ...
    lemma action_val ... := rfl            <- original, keeps its proof
    lemma action_val_eval_harness {d} ... : (Λ • A).val = ... := <proof>
    ...                                    <- inserted here, same namespace
                                               and variable scope as the target
    <rest of file unchanged>

Properties:
  - The context is exactly the original (compiles) context: no elaboration
    distortion from sorry-ing other proofs.
  - The inserted declaration sits textually right after the target, so it
    resolves in the same namespace/section/variable scope.
  - The model never sees the file: it only gets the statement from the eval
    manifest. The reference proof staying in the file is not a leak.
  - The harness declaration is named `<decl>_eval_harness` and carries no
    attributes, so it cannot join the simp set or instance cache and affect
    other declarations.

Verification: `lake env lean <tmpfile>` inside the owning checkout
(Physlib or MaxwellLean) under a wall-clock timeout. Pass iff exit code 0 and
no `: error` lines (sorry warnings elsewhere are expected; a `sorry` token in
the candidate proof is an automatic fail).

Usage:
  python3 scripts/eval/harness_verify.py \
      --eval-id "physics-eval:Physlib/...::decl@123" --proof "by simp"
  python3 scripts/eval/harness_verify.py --self-check [--limit N] [--timeout 300]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts" / "dedup"))
from lean_stmt import (  # noqa: E402
    extract_decl_spans,
    extract_decls,
    strip_comments_with_map,
)

ELAN_BIN = Path("../maxwell-lean/.elan/bin")
PHYSLIB_ROOT = Path("../physlib")
MAXWELL_ROOT = Path("../maxwell-lean")
EVAL_MANIFEST = REPO / "data" / "eval" / "physics-eval.jsonl"
REF_PROOFS = REPO / "data" / "eval" / "physics-eval-reference-proofs.jsonl"
HARNESS_DIR = REPO / "data" / "eval" / "harness"

_MODIFIERS = ("noncomputable", "private", "protected", "partial")


def load_eval_records() -> dict[str, dict]:
    recs = {}
    for line in EVAL_MANIFEST.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            recs[r["id"]] = r
    return recs


def source_root(source_file: str) -> Path:
    return PHYSLIB_ROOT if source_file.startswith("Physlib/") else MAXWELL_ROOT


def find_target_decl(src: str, line: int):
    """The parsed declaration on 1-based `line`, with its proof-end offset in
    clean coordinates and the previous declaration's end (for modifier scan).
    Returns (decl, proof_end_clean, prev_end_clean) or raises."""
    clean, omap = strip_comments_with_map(src)
    decls = [d for d in extract_decls(src) if d.parsed and d.pos >= 0]
    target = next((d for d in decls if d.line == line), None)
    if target is None:
        raise SystemExit(f"no parsed declaration on line {line}")
    # proof end: walk to top-level := then to the first command boundary
    i = target.pos
    depth = 0
    ceq = -1
    while i < len(clean):
        c = clean[i]
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif depth == 0 and clean.startswith(":=", i):
            ceq = i + 2
            break
        i += 1
    if ceq < 0:
        raise SystemExit(f"no top-level := for line {line}")
    from lean_stmt import find_proof_end

    next_pos = min((d.pos for d in decls if d.pos > target.pos), default=len(clean))
    proof_end = min(find_proof_end(clean, ceq), next_pos)

    # previous declaration: we need its PROOF END (not its start) so the
    # modifier scan for the target's own header region doesn't pick up the
    # previous declaration's `noncomputable`/`private` etc.
    prev_decls = [d for d in decls if d.pos < target.pos]
    prev_end = 0
    if prev_decls:
        prev = max(prev_decls, key=lambda d: d.pos)
        i = prev.pos
        depth = 0
        pceq = -1
        while i < len(clean):
            c = clean[i]
            if c in "([{":
                depth += 1
            elif c in ")]}":
                depth -= 1
            elif depth == 0 and clean.startswith(":=", i):
                pceq = i + 2
                break
            i += 1
        if pceq >= 0:
            prev_next = min(
                (d.pos for d in decls if d.pos > prev.pos), default=len(clean)
            )
            prev_end = min(find_proof_end(clean, pceq), prev_next)
        else:
            prev_end = prev.pos
    return target, proof_end, prev_end, clean, omap


def build_harness_decl(src: str, rec: dict, target, proof_end: int,
                       prev_end: int, clean: str, proof: str) -> str:
    """The declaration text to insert after the target: modifiers copied from
    the target's own header (immediately preceding its keyword, whitespace in
    between only — a backwards scan, so anonymous declarations between the
    previous named decl and the target cannot contribute their modifiers),
    kind, unique name, binders, type, candidate proof."""
    # backwards scan for modifiers directly before the target keyword
    mods: list[str] = []
    j = target.pos
    while True:
        # skip whitespace backwards
        while j > 0 and clean[j - 1] in " \t\n":
            j -= 1
        matched = None
        for m in _MODIFIERS:
            if j >= len(m) and clean[j - len(m):j] == m:
                # must be a whole word (not part of a longer identifier)
                before = clean[j - len(m) - 1] if j - len(m) - 1 >= 0 else " "
                if not (before.isalnum() or before == "_"):
                    matched = m
                    break
        if matched is None:
            break
        mods.insert(0, matched)
        j -= len(matched)
    prefix = (" ".join(mods) + " ") if mods else ""
    binders = (rec.get("binders") or "").strip()
    name = rec["decl_name"] + "_eval_harness"
    parts = [prefix + target.kind, name]
    if binders:
        parts.append(binders)
    parts.append(":")
    parts.append(rec["type_text"])
    parts.append(":=")
    parts.append(proof.strip())
    return " ".join(p for p in parts if p)


def verify_once(eval_id: str, proof: str, timeout_s: int,
                records: dict[str, dict] | None = None) -> dict:
    records = records if records is not None else load_eval_records()
    rec = records.get(eval_id)
    if rec is None:
        return {"passed": False, "error": f"unknown eval_id {eval_id}", "seconds": 0.0}
    root = source_root(rec["source_file"])
    src = (root / rec["source_file"]).read_text(encoding="utf-8")
    try:
        target, proof_end, prev_end, clean, omap = find_target_decl(src, rec["line"])
    except SystemExit as e:
        return {"passed": False, "error": str(e), "seconds": 0.0}
    harness = build_harness_decl(src, rec, target, proof_end, prev_end, clean, proof)
    insert_raw = omap[proof_end]
    filled = src[:insert_raw] + "\n\n" + harness + "\n" + src[insert_raw:]

    workdir = Path(tempfile.mkdtemp(prefix="harness-", dir="/tmp/opencode"))
    tmp = workdir / f"{Path(rec['source_file']).name}.L{rec['line']}.lean"
    tmp.write_text(filled, encoding="utf-8")

    env = dict(os.environ)
    env["ELAN_HOME"] = str(ELAN_BIN.parent)
    env["PATH"] = f"{ELAN_BIN}:{env.get('PATH', '')}"
    t0 = time.time()
    try:
        proc = subprocess.run(
            ["lake", "env", "lean", str(tmp)],
            cwd=str(root), env=env, capture_output=True, text=True,
            timeout=timeout_s,
        )
        dt = time.time() - t0
        out = proc.stdout + proc.stderr
        # Lean error lines: "file:line:col: error: msg" or
        # "file:line:col: error(lean.foo): msg". Warnings must NOT count.
        has_error = any(re.search(r":\s*error", ln) for ln in out.splitlines())
        passed = proc.returncode == 0 and not has_error
        if passed and re.search(r"\bsorry\b", proof):
            passed = False
            has_error = True
        return {
            "passed": passed,
            "exit_code": proc.returncode,
            "seconds": round(dt, 2),
            "error": None if not has_error else out.strip().splitlines()[:8],
            "tmp_file": str(tmp),
        }
    except subprocess.TimeoutExpired:
        return {
            "passed": False,
            "exit_code": None,
            "seconds": round(time.time() - t0, 2),
            "error": [f"TIMEOUT after {timeout_s}s"],
            "tmp_file": str(tmp),
        }


def self_check(limit: int | None, timeout_s: int) -> dict:
    records = load_eval_records()
    ref = {
        (r["source_file"], r["decl_name"], r["line"]): r["reference_proof"]
        for r in (
            json.loads(l)
            for l in REF_PROOFS.read_text(encoding="utf-8").splitlines()
            if l.strip()
        )
    }
    results = []
    done = 0
    for eval_id, rec in records.items():
        if limit is not None and done >= limit:
            break
        key = (rec["source_file"], rec["decl_name"], rec["line"])
        proof = ref.get(key)
        if proof is None:
            results.append({"eval_id": eval_id, "passed": False,
                            "error": ["no reference proof"], "seconds": 0.0})
            done += 1
            continue
        res = verify_once(eval_id, proof, timeout_s, records=records)
        res["eval_id"] = eval_id
        results.append(res)
        done += 1
        print(
            f"[{'PASS' if res['passed'] else 'FAIL'}] {eval_id} ({res['seconds']}s)",
            file=sys.stderr,
        )
    passed = sum(1 for r in results if r["passed"])
    summary = {
        "checked": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "total_seconds": round(sum(r.get("seconds", 0) for r in results), 1),
        "failures": [
            {"eval_id": r["eval_id"], "error": r.get("error"),
             "seconds": r.get("seconds")}
            for r in results if not r["passed"]
        ][:30],
    }
    HARNESS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = HARNESS_DIR / "self_check.json"
    out_path.write_text(
        json.dumps({"summary": summary, "results": results}, indent=2, ensure_ascii=False)
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False), file=sys.stderr)
    return summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval-id", help="physics-eval record id from the manifest")
    ap.add_argument("--proof")
    ap.add_argument("--proof-file")
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--self-check", action="store_true")
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()

    if args.self_check:
        sys.exit(0 if self_check(args.limit, args.timeout)["failed"] == 0 else 1)

    if not (args.eval_id and (args.proof or args.proof_file)):
        ap.error("--eval-id and --proof/--proof-file required (or --self-check)")
    proof = args.proof if args.proof else Path(args.proof_file).read_text(encoding="utf-8")
    res = verify_once(args.eval_id, proof, args.timeout)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    sys.exit(0 if res["passed"] else 1)


if __name__ == "__main__":
    main()
