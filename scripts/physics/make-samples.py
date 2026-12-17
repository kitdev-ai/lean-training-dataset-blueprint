#!/usr/bin/env python3
"""Generate data/samples/physics.jsonl from the physics-lane Lean files.

Parses the docstring-tagged seed theorems in PhysicsSeed/ (training-safe, no sorry)
and the conjecture theorems in PhysicsConjectures/ (sorry, never training data), and
emits one JSON record per statement with provenance.

Usage:  python3 scripts/physics/make-samples.py   (from the repo root)

The parser is deliberately simple and deterministic: every seed theorem carries a
docstring of the form

    /-- **Seed phys-<fam>-<nn> (tier <n>, <new|restate `Source.decl`>).** <informal> -/

which is what it reads.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEED_DIR = ROOT / "scripts/physics/PhysicsSeed"
CONJ_DIR = ROOT / "scripts/physics/PhysicsConjectures"
OUT = ROOT / "data/samples/physics.jsonl"

# Provenance of the upstream libraries (verified 2026-12-17 with git commands shown
# in docs/physics.md).
PHYSlib = {
    "repo": "https://github.com/leanprover-community/physlib",
    "commit": "3a61c790632fbb863b1a9a0f42cb9ff83a46af4f",
    "tag": "v4.36.0-183-g3a61c790",
    "licence": "Apache-2.0",
}
MAXWELL = {
    "repo": "https://github.com/kitdev-ai/maxwell-1865-lean",
    "commit": "646f7b91f8cd43c621903f5249804e76947c8c6b",
    "commit_note": "pre-release snapshot; the public repo is one squashed commit, see RELEASE_NOTES.md",
    "tag": None,
    "licence": "Apache-2.0 (per the MaxwellLean owner; see NOTICE)",
}
MATHLIB = {
    "repo": "https://github.com/leanprover-community/mathlib4",
    "commit": "fc4f59e577feb1a4956671bc04ac18aaaf8cd842",
    "tag": "v4.36.0",
    "licence": "Apache-2.0",
}

FAMILY = {
    "VectorCalculus.lean": "vector-calculus-identities",
    "MaxwellElectromagnetism.lean": "maxwell-1865-vs-modern",
    "PhyslibSpace.lean": "vector-calculus-identities",
    "PhyslibElectromagnetism.lean": "maxwell-1865-vs-modern",
    "ClassicalMechanics.lean": "classical-mechanics",
    "QuantumInfo.lean": "quantum-info",
    "DimensionalAnalysis.lean": "dimensional-analysis",
    "ThreeHDM.lean": "3hdm-vacuum-stability",
    "MaxwellMedia.lean": "maxwell-in-media",
}

DOC_RE = re.compile(r"/--(.*?)-/\s*\n(?=theorem)", re.S)
THEOREM_RE = re.compile(r"theorem\s+(\w+)", re.S)
SEED_TAG_RE = re.compile(r"Seed (phys-[a-z0-9]+-\d+) \(tier (\d), (new|restate)")
RESTATE_RE = re.compile(r"restate(?:\s+from)?\s+`([^`]+)`")

# Task families per seed id prefix / range (the EM file spans several families).
def family_for(seed_id: str, fname: str) -> str:
    if seed_id.startswith("phys-vc-") or seed_id.startswith("phys-sp-"):
        return "vector-calculus-identities"
    if seed_id.startswith("phys-cm-"):
        return "classical-mechanics"
    if seed_id.startswith("phys-qi-"):
        return "quantum-info"
    if seed_id.startswith("phys-da-"):
        return "dimensional-analysis"
    if seed_id.startswith("phys-em3d-"):
        return "maxwell-1865-vs-modern"
    if seed_id.startswith("phys-em-"):
        n = int(seed_id.rsplit("-", 1)[1])
        if 13 <= n <= 19:
            return "charge-conservation"
        if n in (20, 21, 24):
            return "poynting-energy"
        if n in (22, 23):
            return "wave-equations"
        if 25 <= n <= 30:
            return "gauge-theory"
        if 31 <= n <= 34:
            return "scalar-field-no-go"
        return "maxwell-1865-vs-modern"
    return FAMILY.get(fname, "unknown")


def strip_markup(text: str) -> str:
    t = re.sub(r"/--|-/|`", "", text)
    t = re.sub(r"\*\*", "", t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\s*\n\s*", " ", t)
    return t.strip()


def statement_of(block: str) -> tuple[str, str]:
    """Return (declaration line + statement, proof tail) for a theorem block."""
    m = re.search(r"theorem\s+\w+.*?:=", block, re.S)
    if not m:
        return block.strip(), ""
    stmt = block[: m.end()].rstrip()
    proof = block[m.end():].strip()
    # drop a trailing 'by' + tactic script marker for compactness
    return stmt, proof


def upstream_for(restate: str | None, fname: str) -> dict | None:
    if not restate:
        return None
    if (fname == "MaxwellElectromagnetism.lean" or "MaxwellLean" in restate
            or restate.startswith("Maxwell.")):
        return {"library": "MaxwellLean", **MAXWELL}
    return {"library": "Physlib", **PHYSlib}


def parse_file(path: Path, status: str) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    recs = []
    for m in DOC_RE.finditer(text):
        doc = m.group(1)
        after = text[m.end():]
        tm = THEOREM_RE.match(after)
        if not tm:
            continue
        name = tm.group(1)
        # find the end of this declaration: next top-level '/--' or 'theorem' or 'end ' or EOF
        rest = after[tm.end():]
        nxt = re.search(r"\n(?=/--|theorem |def |end |variable |namespace |noncomputable|open )", rest)
        block = after[: tm.end() + (nxt.start() if nxt else len(rest))]
        stmt, proof = statement_of(block)
        tag = SEED_TAG_RE.search(strip_markup(doc))
        seed_id = tag.group(1) if tag else f"phys-conj-{name}"
        tier = int(tag.group(2)) if tag else None
        kind = tag.group(3) if tag else None
        rm = RESTATE_RE.search(doc)
        restate = rm.group(1) if rm else None
        rec = {
            "id": seed_id,
            "lane": "physics",
            "status": status,
            "difficulty_tier": tier,
            "family": family_for(seed_id, path.name),
            "informal": strip_markup(doc),
            "lean_statement": stmt,
            "proof": ("sorry" if "sorry" in proof else "compiled") if status == "proven" else "sorry (open)",
            "file": str(path.relative_to(ROOT)),
            "declaration": f"PhysicsSeed.{name}" if status == "proven" else f"PhysicsConjectures.{name}",
            "split_hint": "sft" if status == "proven" else "conjecture-generation (NEVER data/sft)",
        }
        if status == "proven":
            rec["proof_kind"] = kind or "new"
            up = upstream_for(restate, path.name)
            if up:
                rec["upstream"] = {**up, "declaration": restate}
        else:
            cite = re.findall(r"arXiv:[\w./-]+", doc)
            if cite:
                rec["citations"] = sorted(set(cite))
        recs.append(rec)
    return recs


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True,
                          text=True).stdout.strip()


def main() -> int:
    records: list[dict] = []
    for path in sorted(SEED_DIR.glob("*.lean")):
        records.extend(parse_file(path, "proven"))
    for path in sorted(CONJ_DIR.glob("*.lean")):
        records.extend(parse_file(path, "conjecture"))

    # Documented open problems without a faithful Lean statement yet (citations only).
    records.append({
        "id": "phys-open-z2z2-3hdm",
        "lane": "physics",
        "status": "open-problem",
        "difficulty_tier": None,
        "family": "3hdm-vacuum-stability",
        "informal": ("Z2xZ2-symmetric three-Higgs-doublet model: no necessary and sufficient "
                     "bounded-from-below conditions on the quartic couplings are known "
                     "(arXiv:2603.23590, SciPost Phys. Core 9, 041 (2026)); the algorithmic "
                     "criterion of arXiv:2612.04443 states its checks 'do not constitute a "
                     "formal proof or an independent mathematical review'."),
        "lean_statement": None,
        "proof": None,
        "file": "scripts/physics/PhysicsConjectures/ThreeHDM.lean",
        "declaration": None,
        "split_hint": "conjecture-generation (NEVER data/sft)",
        "citations": ["arXiv:2603.23590", "arXiv:2612.04443", "arXiv:2208.01068"],
    })
    records.append({
        "id": "phys-open-media-conservation",
        "lane": "physics",
        "status": "open-problem",
        "difficulty_tier": None,
        "family": "maxwell-in-media",
        "informal": ("Classification of translation-invariant conserved quantities quadratic in the "
                     "fields, for source-free Maxwell equations in a homogeneous, lossless, linear "
                     "medium with constant symmetric positive-definite epsilon and mu. Expected "
                     "(UNVERIFIED inference of the scoping study): energy law plus 'polynomial in "
                     "the Maxwell operator' generalisations (zilch / optical-chirality family), "
                     "with extra helicity-type laws exactly when epsilon is proportional to mu. "
                     "Vacuum classification exists (Anco-Pohjanpelto); no extension to anisotropic "
                     "media found in two searches (weak evidence; expert check needed)."),
        "lean_statement": None,
        "proof": None,
        "file": "scripts/physics/PhysicsConjectures/MaxwellMedia.lean",
        "declaration": None,
        "split_hint": "conjecture-generation (NEVER data/sft)",
        "citations": ["arXiv:math-ph/0108017", "arXiv:1608.02722"],
    })
    records.append({
        "id": "phys-open-qrt-second-law",
        "lane": "physics",
        "status": "open-problem",
        "difficulty_tier": None,
        "family": "quantum-info",
        "informal": ("Second law of quantum resource theories: in a resource theory satisfying the "
                     "Brandao-Plenio axioms, under asymptotically resource-non-generating operations, "
                     "the optimal asymptotic conversion rate from rho to sigma equals the ratio of "
                     "their regularised relative entropies of resource (Theorem 2 of Hayashi-Yamasaki, "
                     "arXiv:2408.02722; wording is the scoping study's paraphrase). The generalised "
                     "quantum Stein's lemma IS formalised in Physlib (QuantumInfo/ResourceTheory/"
                     "SteinsLemma.lean, no sorry); the second law is listed there as future work "
                     "(arXiv:2510.08672)."),
        "lean_statement": None,
        "proof": None,
        "file": None,
        "declaration": None,
        "split_hint": "conjecture-generation (NEVER data/sft)",
        "citations": ["arXiv:2408.02722", "arXiv:2510.08672", "arXiv:2205.02813"],
    })

    meta = {
        "generated_by": "scripts/physics/make-samples.py",
        "generated_at_utc": git("log", "-1", "--format=%cI") or None,
        "lean_toolchain": "leanprover/lean4:v4.36.0",
        "build_command": "cd scripts/physics && lake exe cache get && lake build",
        "axioms": ["propext", "Classical.choice", "Quot.sound"],
        "upstream": {"Physlib": PHYSlib, "MaxwellLean": MAXWELL, "Mathlib": MATHLIB},
    }
    # Licence of each record itself (this repository is Apache-2.0); upstream licences
    # of restated declarations are recorded separately under "upstream".
    for r in records:
        r.setdefault("licence", "Apache-2.0")
    with OUT.open("w", encoding="utf-8") as f:
        f.write(json.dumps({"_meta": meta}) + "\n")
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    n_prov = sum(1 for r in records if r["status"] == "proven")
    n_conj = sum(1 for r in records if r["status"] != "proven")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(records)} records "
          f"({n_prov} proven, {n_conj} conjecture/open)")
    return 0


if __name__ == "__main__":
    sys.exit(main())