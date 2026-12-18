#!/usr/bin/env python3
"""Self-test for decontaminate.py: build fixtures with KNOWN contamination
and assert each quarantine rule fires. Fixtures are synthetic test data —
they are NOT dataset records and must never be committed to data/sft or
data/rl.

Run: python3 scripts/dedup/selftest_decontaminate.py
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE))
from lean_stmt import stmt_hash, stmt_hash_squash, type_hash  # noqa: E402

FAILS = 0


def check(name: str, cond: bool, detail: str = ""):
    global FAILS
    print(f"[{'ok' if cond else 'FAIL'}] {name} {detail}")
    if not cond:
        FAILS += 1


def main():
    # a real eval record to contaminate from
    eval_recs = [json.loads(l) for l in
                 open(REPO / "data/eval/miniF2F-test.jsonl", encoding="utf-8")]
    victim = next(r for r in eval_recs if r["decl_name"] == "mathd_algebra_478")
    print(f"using victim: {victim['id']}")

    def train_rec(rid, binders, type_text, prov=True, tamper_hash=False):
        prov_d = {
            "source_repo": "https://example.invalid/fake-lane",
            "source_commit": "0" * 40,
            "source_file": "Fake/Lane.lean",
            "decl_name": rid,
            "license": "MIT",
        }
        if not prov:
            prov_d = {"source_repo": prov_d["source_repo"],
                      "source_commit": prov_d["source_commit"],
                      "source_file": prov_d["source_file"]}
        rec = {
            "id": rid,
            "split": "sft",
            "task": "statement_proving",
            "binders": binders,
            "type_text": type_text,
            "provenance": prov_d,
            "hashes": {
                "stmt_sha256": stmt_hash(binders, type_text),
                "stmt_sha256_squash": stmt_hash_squash(binders, type_text),
                "type_sha256": type_hash(type_text),
            },
        }
        if tamper_hash:
            rec["hashes"]["stmt_sha256"] = "f" * 64
        return rec

    fixtures = [
        # R2: exact stmt hash (same binders+type, different name/provenance)
        train_rec("t_exact", victim["binders"], victim["type_text"]),
        # R3: squash (whitespace-mangled copy of the same statement)
        train_rec(
            "t_squash",
            victim["binders"].replace(" : ", ":"),
            victim["type_text"].replace(" = ", "=").replace(" * ", "*"),
        ),
        # R4: near-dup (one constant changed: 65 -> 66)
        train_rec("t_near", victim["binders"], victim["type_text"].replace("65", "66")),
        # R1: missing provenance (license + decl_name gone)
        train_rec("t_noprovenance", "(n : ℕ)", "n + 0 = n", prov=False),
        # R6: tampered stored hash
        train_rec("t_tampered", "(n : ℕ)", "n + 1 = 1 + n", tamper_hash=True),
        # clean control: trivially-true statement, full provenance, no overlap
        train_rec("t_clean", "(n : ℕ)", "n + 0 = n"),
    ]

    with tempfile.TemporaryDirectory(prefix="dedup-selftest-") as td:
        td = Path(td)
        train_path = td / "train.jsonl"
        with open(train_path, "w", encoding="utf-8") as f:
            for r in fixtures:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        clean_path = td / "clean.jsonl"
        quar_path = td / "quarantine.jsonl"
        rep_path = td / "report.json"
        proc = subprocess.run(
            [
                sys.executable, str(HERE / "decontaminate.py"),
                "--train", str(train_path),
                "--eval", str(REPO / "data/eval/miniF2F-test.jsonl"),
                "--out-clean", str(clean_path),
                "--out-quarantine", str(quar_path),
                "--out-report", str(rep_path),
            ],
            capture_output=True, text=True,
        )
        check("decontaminate exits 0", proc.returncode == 0, proc.stderr[-400:])
        report = json.loads(rep_path.read_text())
        quar = [json.loads(l) for l in quar_path.read_text().splitlines() if l.strip()]
        clean = [json.loads(l) for l in clean_path.read_text().splitlines() if l.strip()]
        quar_by_id = {r["id"]: r["quarantine_reasons"] for r in quar}

        check("clean control passes", "t_clean" not in quar_by_id)
        check("t_clean in clean output", any(r["id"] == "t_clean" for r in clean))
        check("R2 fires on exact", any(x.startswith("R2") for x in quar_by_id.get("t_exact", [])),
              str(quar_by_id.get("t_exact")))
        check("R3 fires on squash", any(x.startswith("R3") for x in quar_by_id.get("t_squash", [])),
              str(quar_by_id.get("t_squash")))
        check("R4 fires on near-dup", any(x.startswith("R4") for x in quar_by_id.get("t_near", [])),
              str(quar_by_id.get("t_near")))
        check("R1 fires on missing provenance",
              any(x.startswith("R1") for x in quar_by_id.get("t_noprovenance", [])),
              str(quar_by_id.get("t_noprovenance")))
        check("R6 fires on tampered hash",
              any(x.startswith("R6") for x in quar_by_id.get("t_tampered", [])),
              str(quar_by_id.get("t_tampered")))
        check("counts add up", report["clean"] + report["quarantined"] == len(fixtures))

        # R5: import isolation — a record claiming a held-out physics eval file
        split = json.loads((REPO / "data/eval/physics_split.json").read_text())
        held_out = split["eval_files"][0]["file"]
        r5 = train_rec("t_import", "(n : ℕ)", "n + 0 = n")
        r5["provenance"]["source_file"] = held_out
        with open(train_path, "w", encoding="utf-8") as f:
            f.write(json.dumps(r5, ensure_ascii=False) + "\n")
        proc = subprocess.run(
            [
                sys.executable, str(HERE / "decontaminate.py"),
                "--train", str(train_path),
                "--eval", str(REPO / "data/eval/miniF2F-test.jsonl"),
                "--check-imports",
                "--out-clean", str(clean_path),
                "--out-quarantine", str(quar_path),
                "--out-report", str(rep_path),
            ],
            capture_output=True, text=True,
        )
        check("decontaminate --check-imports exits 0", proc.returncode == 0, proc.stderr[-400:])
        quar2 = [json.loads(l) for l in quar_path.read_text().splitlines() if l.strip()]
        reasons2 = {r["id"]: r["quarantine_reasons"] for r in quar2}
        check("R5 fires on held-out file",
              any(x.startswith("R5") for x in reasons2.get("t_import", [])),
              str(reasons2.get("t_import")))

    print()
    if FAILS:
        print(f"{FAILS} FAILURES")
        sys.exit(1)
    print("self-test passed: all quarantine rules fire as designed")


if __name__ == "__main__":
    main()
