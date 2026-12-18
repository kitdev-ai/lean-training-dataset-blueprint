#!/usr/bin/env python3
"""Build held-out evaluation manifests into data/eval/.

Sources (cloned read-only into data/external/, gitignored):
  - miniF2F (Lean 4):  google-deepmind/miniF2F  (Apache-2.0), Test.lean/Valid.lean
  - PutnamBench:       trishullab/PutnamBench   (Apache-2.0 for lean4/), 672 files
  - ProofNet (Lean 4): rahul3613/ProofNet-lean4 (MIT), proofnet_lean4.jsonl
  - physics-eval:      Physlib + MaxwellLean local checkouts, file-level holdout

Output records (JSONL, one per declaration) always carry:
  provenance.source_repo / source_commit / source_file / decl_name / license
  + upstream_toolchain, extracted_by, extracted_at
  hashes.type_sha256 / type_sha256_squash / decl_sha256

Physics holdout rule (mechanical, to avoid cherry-picking):
  - Physlib: for each domain in {ClassicalMechanics, QuantumMechanics,
    Electromagnetism, Relativity, Cosmology}, hold out the file with the
    most parsed declarations (ties: lexicographically first path).
  - MaxwellLean: hold out the 3 files with the most parsed declarations
    (ties: lexicographically first path).
  Everything else is a training *candidate* file, further restricted to
  files that do not transitively import any held-out file (import isolation,
  see physics_split.json).

Usage:
  python3 scripts/dedup/extract_eval.py [--external data/external] [--out data/eval]
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from lean_stmt import (  # noqa: E402
    decl_hash,
    extract_decls,
    extract_decls_with_proofs,
    imports_of,
    lake_module_to_path,
    stmt_hash,
    stmt_hash_squash,
    transitive_imports,
    type_hash,
    type_hash_squash,
)

TODAY = date.today().isoformat()

PHYSICS_DOMAINS = [
    "ClassicalMechanics",
    "QuantumMechanics",
    "Electromagnetism",
    "Relativity",
    "Cosmology",
]
MAXWELLLEAN_EVAL_FILES = 3


def git_head(repo_dir: Path) -> str:
    return subprocess.run(
        ["git", "-C", str(repo_dir), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()


def read_toolchain(repo_dir: Path, sub: str = "") -> str | None:
    p = repo_dir / sub / "lean-toolchain" if sub else repo_dir / "lean-toolchain"
    if p.exists():
        return p.read_text().strip()
    return None


def make_record(
    *,
    eval_set: str,
    decl_name: str,
    kind: str,
    binders: str,
    type_text: str,
    informal: str | None,
    source_file: str,
    line: int,
    provenance: dict,
) -> dict:
    rec = {
        # line included in the id: the same declaration name can occur twice
        # in one file under different namespaces (e.g. freeSpace_ in PhyslibBridge)
        "id": f"{eval_set}:{source_file}::{decl_name}@{line}",
        "split": "eval",
        "task": "statement_proving",
        "eval_set": eval_set,
        "decl_name": decl_name,
        "kind": kind,
        "binders": binders,
        "type_text": type_text,
        "informal": informal,
        "source_file": source_file,
        "line": line,
        "provenance": provenance,
        "hashes": {
            "type_sha256": type_hash(type_text),
            "type_sha256_squash": type_hash_squash(type_text),
            "stmt_sha256": stmt_hash(binders, type_text),
            "stmt_sha256_squash": stmt_hash_squash(binders, type_text),
            "decl_sha256": decl_hash(decl_name, binders, type_text),
        },
    }
    return rec


def base_provenance(
    repo_url: str, commit: str, source_file: str, decl_name: str,
    license_: str, toolchain: str | None,
) -> dict:
    return {
        "source_repo": repo_url,
        "source_commit": commit,
        "source_file": source_file,
        "decl_name": decl_name,
        "license": license_,
        "upstream_toolchain": toolchain,
        "extracted_by": "scripts/dedup/extract_eval.py",
        "extracted_at": TODAY,
    }


# --------------------------------------------------------------------------
# miniF2F
# --------------------------------------------------------------------------


def extract_minif2f(external: Path, out_dir: Path) -> dict:
    repo = external / "miniF2F-lean4"
    commit = git_head(repo)
    toolchain = read_toolchain(repo)
    stats = {}
    for split, fname in (("miniF2F-test", "Test.lean"), ("miniF2F-valid", "Valid.lean")):
        path = repo / "MiniF2F" / fname
        src = path.read_text(encoding="utf-8")
        decls = extract_decls(src)
        records = []
        unparsed = []
        for d in decls:
            if not d.parsed:
                unparsed.append(d.name)
                continue
            records.append(
                make_record(
                    eval_set=split,
                    decl_name=d.name,
                    kind=d.kind,
                    binders=d.binders,
                    type_text=d.type_text,
                    informal=d.docstring,
                    source_file=f"MiniF2F/{fname}",
                    line=d.line,
                    provenance=base_provenance(
                        "https://github.com/google-deepmind/miniF2F",
                        commit, f"MiniF2F/{fname}", d.name, "Apache-2.0", toolchain,
                    ),
                )
            )
        out = out_dir / f"{split}.jsonl"
        with open(out, "w", encoding="utf-8") as f:
            for r in records:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        stats[split] = {
            "records": len(records),
            "unparsed": unparsed,
            "with_informal": sum(1 for r in records if r["informal"]),
            "out": str(out),
        }
    return stats


# --------------------------------------------------------------------------
# PutnamBench
# --------------------------------------------------------------------------


def extract_putnambench(external: Path, out_dir: Path) -> dict:
    repo = external / "PutnamBench"
    commit = git_head(repo)
    toolchain = read_toolchain(repo, "lean4")
    src_dir = repo / "lean4" / "src"
    records = []
    unparsed = []
    files = sorted(src_dir.glob("putnam_*.lean"))
    for path in files:
        src = path.read_text(encoding="utf-8")
        rel = f"lean4/src/{path.name}"
        decls = extract_decls(src)
        for d in decls:
            if not d.parsed:
                unparsed.append(f"{rel}::{d.name}")
                continue
            records.append(
                make_record(
                    eval_set="putnambench-lean4",
                    decl_name=d.name,
                    kind=d.kind,
                    binders=d.binders,
                    type_text=d.type_text,
                    informal=d.docstring,
                    source_file=rel,
                    line=d.line,
                    provenance=base_provenance(
                        "https://github.com/trishullab/PutnamBench",
                        commit, rel, d.name, "Apache-2.0", toolchain,
                    ),
                )
            )
    out = out_dir / "putnambench-lean4.jsonl"
    with open(out, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    years = sorted({int(m.group(1)) for m in
                    (re.match(r"putnam_(\d{4})_", r["decl_name"]) for r in records) if m})
    return {
        "putnambench-lean4": {
            "records": len(records),
            "files": len(files),
            "unparsed": unparsed,
            "with_informal": sum(1 for r in records if r["informal"]),
            "years": [years[0], years[-1]] if years else None,
            "out": str(out),
        }
    }


# --------------------------------------------------------------------------
# ProofNet
# --------------------------------------------------------------------------


def extract_proofnet(external: Path, out_dir: Path) -> dict:
    repo = external / "ProofNet-lean4"
    commit = git_head(repo)
    toolchain = read_toolchain(repo)
    jsonl = repo / "proofnet_lean4.jsonl"
    records = []
    unparsed = []
    names_seen: set[str] = set()
    dup_names = []
    for ln, line in enumerate(jsonl.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        name = row["name"]
        if name in names_seen:
            dup_names.append(name)
        names_seen.add(name)
        decls = extract_decls(row["formal_statement"])
        if len(decls) != 1 or not decls[0].parsed:
            unparsed.append(name)
            continue
        d = decls[0]
        records.append(
            make_record(
                eval_set="proofnet-lean4",
                decl_name=d.name,
                kind=d.kind,
                binders=d.binders,
                type_text=d.type_text,
                informal=row.get("informal_stmt"),
                source_file=f"proofnet_lean4.jsonl:{ln}",
                line=ln,
                provenance=base_provenance(
                    "https://github.com/rahul3613/ProofNet-lean4",
                    commit, "proofnet_lean4.jsonl", d.name, "MIT", toolchain,
                ),
            )
        )
    out = out_dir / "proofnet-lean4.jsonl"
    with open(out, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return {
        "proofnet-lean4": {
            "records": len(records),
            "jsonl_lines": ln,
            "duplicate_names": dup_names,
            "unparsed": unparsed,
            "with_informal": sum(1 for r in records if r["informal"]),
            "out": str(out),
        }
    }


# --------------------------------------------------------------------------
# Physics eval (Physlib + MaxwellLean, file-level holdout)
# --------------------------------------------------------------------------


def count_decls(path: Path) -> tuple[int, list]:
    src = path.read_text(encoding="utf-8")
    decls = extract_decls(src)
    return sum(1 for d in decls if d.parsed), decls


def extract_physics(out_dir: Path) -> dict:
    physlib_root = Path("../physlib")
    maxwell_root = Path("../maxwell-lean")
    physlib_commit = git_head(physlib_root)
    maxwell_commit = git_head(maxwell_root)
    physlib_toolchain = read_toolchain(physlib_root)
    maxwell_toolchain = read_toolchain(maxwell_root)

    # --- apply the mechanical holdout rule -------------------------------
    eval_files: dict[str, dict] = {}  # abs path -> info

    def consider(rel: str, abs_path: Path, pkg: str, repo_url: str,
                 commit: str, toolchain: str | None, license_: str):
        n, _ = count_decls(abs_path)
        eval_files[str(abs_path)] = {
            "rel": rel, "pkg": pkg, "decls": n, "repo": repo_url,
            "commit": commit, "toolchain": toolchain, "license": license_,
        }

    physlib_src = physlib_root / "Physlib"
    per_domain_pick: dict[str, tuple[str, int]] = {}
    for domain in PHYSICS_DOMAINS:
        ddir = physlib_src / domain
        best: tuple[str, int] | None = None
        for path in sorted(ddir.rglob("*.lean")):
            n, _ = count_decls(path)
            rel = str(path.relative_to(physlib_root))
            cand = (rel, n)
            if best is None or n > best[1] or (n == best[1] and cand[0] < best[0]):
                best = cand
        if best:
            per_domain_pick[domain] = best
            p = physlib_root / best[0]
            consider(
                best[0], p, "Physlib", "https://github.com/leanprover-community/physlib",
                physlib_commit, physlib_toolchain, "Apache-2.0",
            )

    maxwell_src = maxwell_root / "MaxwellLean"
    mw_candidates = []
    for path in sorted(maxwell_src.glob("*.lean")):
        n, _ = count_decls(path)
        mw_candidates.append((f"MaxwellLean/{path.name}", n, path))
    mw_candidates.sort(key=lambda t: (-t[1], t[0]))
    for rel, n, path in mw_candidates[:MAXWELLLEAN_EVAL_FILES]:
        consider(
            rel, path, "MaxwellLean",
            "https://github.com/kitdev-ai/maxwell-1865-lean",
            maxwell_commit, maxwell_toolchain, "Apache-2.0",
        )

    # --- import isolation: training candidates must not import eval files --
    # NOTE: roots are the *package parents*: module "Physlib.X" must resolve
    # to <root>/Physlib/X.lean, so the root is the checkout dir, not its
    # Physlib/ subdir.
    pkg_src_roots = {
        "Physlib": [str(physlib_root)],
        "MaxwellLean": [str(maxwell_root)],
    }

    def module_of(abs_path: Path, root: Path) -> str:
        rel = abs_path.relative_to(root)
        return ".".join(rel.with_suffix("").parts)

    physlib_eval_modules = {
        module_of(Path(p), physlib_root)
        for p, info in eval_files.items() if info["pkg"] == "Physlib"
    }
    maxwell_eval_modules = {
        module_of(Path(p), maxwell_root)
        for p, info in eval_files.items() if info["pkg"] == "MaxwellLean"
    }

    # train candidate pool: every other .lean file in the two checkouts
    train_files = []
    import_violations = []
    for path in sorted(physlib_src.rglob("*.lean")):
        rel = str(path.relative_to(physlib_root))
        if str(path) in eval_files:
            continue
        mod = module_of(path, physlib_root)
        transit = transitive_imports(mod, pkg_src_roots)
        bad = transit & physlib_eval_modules
        if bad:
            import_violations.append({"file": rel, "imports_eval": sorted(bad)})
        else:
            train_files.append({"file": rel, "pkg": "Physlib"})
    for path in sorted(maxwell_src.glob("*.lean")):
        rel = f"MaxwellLean/{path.name}"
        if str(path) in eval_files:
            continue
        mod = module_of(path, maxwell_root)
        transit = transitive_imports(mod, pkg_src_roots)
        bad = transit & maxwell_eval_modules
        if bad:
            import_violations.append({"file": rel, "imports_eval": sorted(bad)})
        else:
            train_files.append({"file": rel, "pkg": "MaxwellLean"})

    # --- write eval records + reference proofs ----------------------------
    records = []
    ref_proofs = []
    unparsed = []
    skipped_where = []
    for abs_path, info in sorted(eval_files.items()):
        p = Path(abs_path)
        src = p.read_text(encoding="utf-8")
        decls = extract_decls(src)
        for d in decls:
            if not d.parsed:
                unparsed.append(f"{info['rel']}::{d.name}")
                continue
            # `instance x : C T where field := ...` — the where-clause is
            # proof syntax, not part of the statement; our lexical extractor
            # cannot split it. Skip such decls for eval purposes (reported).
            if re.search(r"\bwhere\b", d.type_text):
                skipped_where.append(f"{info['rel']}::{d.name}")
                continue
            records.append(
                make_record(
                    eval_set="physics-eval",
                    decl_name=d.name,
                    kind=d.kind,
                    binders=d.binders,
                    type_text=d.type_text,
                    informal=d.docstring,
                    source_file=info["rel"],
                    line=d.line,
                    provenance=base_provenance(
                        info["repo"], info["commit"], info["rel"], d.name,
                        info["license"], info["toolchain"],
                    ),
                )
            )
        # reference proofs: full declaration proof text from the source file
        for d, proof in extract_decls_with_proofs(src):
            if proof is None or re.search(r"\bwhere\b", d.type_text):
                continue
            ref_proofs.append({
                "eval_set": "physics-eval",
                "source_file": info["rel"],
                "decl_name": d.name,
                "line": d.line,
                "reference_proof": proof,
                "provenance": {
                    "source_repo": info["repo"],
                    "source_commit": info["commit"],
                    "source_file": info["rel"],
                    "decl_name": d.name,
                    "license": info["license"],
                },
            })

    out = out_dir / "physics-eval.jsonl"
    with open(out, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    out_ref = out_dir / "physics-eval-reference-proofs.jsonl"
    with open(out_ref, "w", encoding="utf-8") as f:
        for r in ref_proofs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    split = {
        "rule": {
            "physlib": "per domain in " + str(PHYSICS_DOMAINS) +
                       ": file with most parsed declarations (ties: lexicographic)",
            "maxwelllean": f"top {MAXWELLLEAN_EVAL_FILES} files by parsed declarations "
                           "(ties: lexicographic)",
            "train_candidates": "all other files, excluding those transitively "
                                "importing a held-out file",
        },
        "commits": {
            "physlib": physlib_commit,
            "maxwell-lean": maxwell_commit,
        },
        "eval_files": [
            {"file": info["rel"], "pkg": info["pkg"], "decls": info["decls"]}
            for info in sorted(eval_files.values(), key=lambda i: i["rel"])
        ],
        "train_candidate_files": train_files,
        "import_violations_excluded": import_violations,
        "unparsed": unparsed,
    }
    out_split = out_dir / "physics_split.json"
    with open(out_split, "w", encoding="utf-8") as f:
        json.dump(split, f, indent=2, ensure_ascii=False)

    return {
        "physics-eval": {
            "records": len(records),
            "eval_files": len(eval_files),
            "reference_proofs": len(ref_proofs),
            "train_candidate_files": len(train_files),
            "import_violations_excluded": len(import_violations),
            "unparsed": unparsed,
            "skipped_where_syntax": skipped_where,
            "with_informal": sum(1 for r in records if r["informal"]),
            "out": str(out),
            "split_out": str(out_split),
        }
    }


# --------------------------------------------------------------------------


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--external", default="data/external")
    ap.add_argument("--out", default="data/eval")
    args = ap.parse_args()
    external = Path(args.external)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    all_stats = {}
    all_stats.update(extract_minif2f(external, out_dir))
    all_stats.update(extract_putnambench(external, out_dir))
    all_stats.update(extract_proofnet(external, out_dir))
    all_stats.update(extract_physics(out_dir))

    print(json.dumps(all_stats, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
