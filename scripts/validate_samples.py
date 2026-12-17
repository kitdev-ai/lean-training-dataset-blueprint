#!/usr/bin/env python3
"""validate_samples.py — validate every example record.

Three layers:
  1. JSON Schema (draft 2020-12) conformance of each record against its format's
     schema in schemas/; every schema file is itself checked with check_schema.
  2. Source-consistency: every substantive line of a record's statement/proof
     strings must occur (as a stripped line) in the referenced scripts/verify
     check file — i.e. the JSON cannot drift from the Lean sources that were
     actually compiled. 'by'-only lines are checked as substrings (the check
     files write ':= by' inline).
  3. Split/contamination hygiene: files live under the directory matching their
     split; eval records' statements must not occur under data/sft or data/rl.

Exit code 0 = all good.
"""
import json
import os
import re
import sys

from jsonschema import Draft202012Validator

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SCHEMA_FOR_FORMAT = {
    "theorem_proving": "sft_theorem_proving.schema.json",
    "next_tactic": "sft_next_tactic.schema.json",
    "premise_selection": "sft_premise_selection.schema.json",
    "proof_repair": "sft_proof_repair.schema.json",
    "autoformalisation": "sft_autoformalisation.schema.json",
    "physics": "sft_physics.schema.json",
    "rl_task": "rl_task.schema.json",
    "eval": "eval.schema.json",
}

DIR_FOR_SPLIT = {"sft": "data/sft", "rl": "data/rl", "eval": "data/eval"}

errors = []
checks = 0


def err(msg):
    errors.append(msg)
    print("  ERROR:", msg)


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def stripped_lines(text):
    return [ln.strip() for ln in text.splitlines() if ln.strip()]


def check_provenance_in_file(rid, text, check_file_rel, label):
    """Every substantive line of `text` must occur in the check file as a
    whitespace-delimited token sequence (the check files may append ':= by'
    or ':= <term>' on the same line, so full-line equality is too strict,
    but bare substring matching would be too lax)."""
    global checks
    path = os.path.join(ROOT, check_file_rel)
    if not os.path.isfile(path):
        err(f"{rid}: check file missing: {check_file_rel}")
        return
    with open(path, encoding="utf-8") as fh:
        content = fh.read()
    file_lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
    for ln in stripped_lines(text):
        checks += 1
        pat = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(ln) + r"(?![A-Za-z0-9_])")
        if not any(pat.search(fl) for fl in file_lines):
            err(f"{rid}: {label}: line not found (token-boundary) in {check_file_rel}: {ln!r}")


def main():
    global checks
    # 0. schemas themselves must be valid
    schemas = {}
    for name in sorted(os.listdir(os.path.join(ROOT, "schemas"))):
        if not name.endswith(".schema.json"):
            continue
        path = os.path.join(ROOT, "schemas", name)
        schema = load_json(path)
        try:
            Draft202012Validator.check_schema(schema)
            print(f"schema OK: schemas/{name}")
        except Exception as e:  # noqa: BLE001
            err(f"schemas/{name}: invalid schema: {e}")
            continue
        schemas[name] = schema

    # 1+2+3. records
    for split, dirpath in DIR_FOR_SPLIT.items():
        abs_dir = os.path.join(ROOT, dirpath, "examples")
        if not os.path.isdir(abs_dir):
            continue
        for fname in sorted(os.listdir(abs_dir)):
            if not fname.endswith(".json"):
                continue
            path = os.path.join(abs_dir, fname)
            rec = load_json(path)
            rid = rec.get("id", fname)
            rel = os.path.relpath(path, ROOT)
            fmt = rec.get("format")
            print(f"record {rel}")

            if rec.get("split") != split:
                err(f"{rid}: split={rec.get('split')!r} but file lives under {dirpath}")

            schema_name = SCHEMA_FOR_FORMAT.get(fmt)
            if schema_name is None or schema_name not in schemas:
                err(f"{rid}: no schema for format {fmt!r}")
                continue
            validator = Draft202012Validator(schemas[schema_name])
            for verr in validator.iter_errors(rec):
                err(f"{rid}: schema violation at {list(verr.absolute_path)}: {verr.message[:200]}")
            checks += 1

            ver = rec.get("verification", {})
            check_file = ver.get("check_file")

            if fmt in ("theorem_proving", "physics", "autoformalisation"):
                task = rec["task"]
                check_provenance_in_file(rid, task["gold_proof"], check_file, "gold_proof")
                # statement: for restatements the header lines must appear; for RL-style
                # 'conjecture' placeholders they need not.
                stmt = task.get("statement_lean") or task.get("formal_statement_lean")
                if stmt and "conjecture" not in stmt:
                    check_provenance_in_file(rid, stmt, check_file, "statement_lean")

            elif fmt == "next_tactic":
                gt = rec["task"]["gold_tactic"]
                m = re.match(r"^exact\s+(.+)$", gt.strip())
                if m:
                    check_provenance_in_file(rid, m.group(1), check_file, "gold_tactic")
                else:
                    # non-exact tactic: check the whole tactic appears
                    check_provenance_in_file(rid, gt, check_file, "gold_tactic")
                scf = ver.get("state_check_file")
                if scf and not os.path.isfile(os.path.join(ROOT, scf)):
                    err(f"{rid}: state_check_file missing: {scf}")

            elif fmt == "premise_selection":
                task = rec["task"]
                check_provenance_in_file(rid, task["gold_proof"], check_file, "gold_proof")
                for cand in task["candidates"]:
                    checks += 1
                    if cand["name"] not in open(os.path.join(ROOT, check_file), encoding="utf-8").read():
                        err(f"{rid}: candidate {cand['name']} not in {check_file}")
                    ne = cand.get("negative_evidence")
                    if ne:
                        checks += 1
                        if not os.path.isfile(os.path.join(ROOT, ne["check_file"])):
                            err(f"{rid}: negative check file missing: {ne['check_file']}")
                        log = ne.get("captured_log")
                        if log and not os.path.isfile(os.path.join(ROOT, log)):
                            err(f"{rid}: captured log missing: {log}")

            elif fmt == "proof_repair":
                task = rec["task"]
                check_provenance_in_file(rid, task["fixed_proof"], check_file, "fixed_proof")
                bcf = ver.get("broken_check_file")
                if not bcf or not os.path.isfile(os.path.join(ROOT, bcf)):
                    err(f"{rid}: broken_check_file missing: {bcf}")
                else:
                    check_provenance_in_file(rid, task["broken_proof"], bcf, "broken_proof")
                msg = task["lean_error"]["message"]
                cap = task["lean_error"].get("captured_from")
                if cap:
                    logpath = os.path.join(ROOT, cap)
                    if not os.path.isfile(logpath):
                        err(f"{rid}: captured log missing (run scripts/verify/verify.sh): {cap}")
                    else:
                        with open(logpath, encoding="utf-8") as fh:
                            logtext = fh.read()
                        checks += 1
                        first = stripped_lines(msg)[0]
                        if first not in logtext:
                            err(f"{rid}: lean_error message not in {cap}: {first!r}")

            elif fmt == "rl_task":
                conj = rec.get("conjecture")
                if rec["task"]["task_type"] == "conjecture_generation" and not conj:
                    err(f"{rid}: conjecture_generation task without conjecture block")
                if conj:
                    gt = conj["ground_truth"]
                    if gt.get("gold_proof"):
                        check_provenance_in_file(rid, gt["gold_proof"], check_file, "gold_proof")
                    if gt.get("negation_proof"):
                        check_provenance_in_file(rid, gt["negation_proof"], check_file, "negation_proof")
                    ce = gt.get("counterexample")
                    if ce and ce.get("refutation_lean"):
                        check_provenance_in_file(rid, ce["refutation_lean"], check_file, "counterexample.refutation_lean")

            elif fmt == "eval":
                task = rec["task"]
                if task.get("reference_solution"):
                    check_provenance_in_file(rid, task["reference_solution"], check_file, "reference_solution")
                check_provenance_in_file(rid, task["statement_lean"], check_file, "statement_lean")
                # contamination: statement must not occur in sft/rl data
                key = task["statement_lean"].split(":", 1)[-1].strip()
                for other in ("data/sft", "data/rl"):
                    od = os.path.join(ROOT, other)
                    for dirpath_, _dirnames, fnames in os.walk(od):
                        for fn in fnames:
                            if not fn.endswith(".json"):
                                continue
                            with open(os.path.join(dirpath_, fn), encoding="utf-8") as fh:
                                if key and key in fh.read():
                                    err(f"{rid}: eval statement fragment found in {other}/{fn} (contamination)")

    print()
    if errors:
        print(f"FAILED: {len(errors)} error(s), {checks} checks run")
        return 1
    print(f"OK: all records valid, {checks} checks run")
    return 0


if __name__ == "__main__":
    sys.exit(main())
