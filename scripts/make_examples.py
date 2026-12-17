#!/usr/bin/env python3
"""make_examples.py — emit the dataset example records.

Every proof/statement string below is copied VERBATIM from the Lean check
files in scripts/verify/, each of which compiles with:

    bash scripts/verify/verify.sh

(Lean 4.36.0, Mathlib v4.36.0 rev fc4f59e577feb1a4956671bc04ac18aaaf8cd842,
Physlib @ 3a61c790, MaxwellLean @ 646f7b9 local.)

scripts/validate_samples.py re-checks that every string in the emitted JSON
actually occurs in the referenced check file, so this generator cannot drift
from the compiled sources unnoticed.

NOT a training run, NOT dataset-scale data: 23 hand-verified example records
demonstrating the schemas (AGENTS.md: small sample data only).
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LEAN_VERSION = "4.36.0"
MATHLIB_VERSION = "v4.36.0 (rev fc4f59e577feb1a4956671bc04ac18aaaf8cd842)"

CMD_PHYSLIB = ("lake env lean ../verify/{f}.lean  "
               "(cwd scripts/physics, after `lake exe cache get && lake build`)")
CMD_MAXWELL = CMD_PHYSLIB  # the scripts/physics project depends on Physlib and MaxwellLean

LICENSE_HANDWRITTEN = ("Apache-2.0 (this repository, see LICENSE); written for this "
                       "dataset; uses Mathlib (Apache-2.0)")
LICENSE_PHYSLIB = "Apache-2.0"
LICENSE_MAXWELL = "Apache-2.0 (MaxwellLean, per its owner; see NOTICE)"
SPDX = "Apache-2.0"

PHYSLIB_REPO = "https://github.com/leanprover-community/physlib"
PHYSLIB_COMMIT = "3a61c790632fbb863b1a9a0f42cb9ff83a46af4f (v4.36.0-183-g3a61c790)"
MAXWELL_REPO = "https://github.com/kitdev-ai/maxwell-1865-lean"
MAXWELL_COMMIT = ("646f7b91f8cd43c621903f5249804e76947c8c6b (pre-release snapshot; the public "
                  "repo is one squashed commit, see RELEASE_NOTES.md)")


def verif(check_file, cmd, axioms, extra=None):
    v = {
        "compiled": True,
        "check_file": f"scripts/verify/{check_file}",
        "check_command": cmd,
        "lean_version": LEAN_VERSION,
        "mathlib_version": MATHLIB_VERSION,
        "sorry_free": True,
        "axioms": axioms,
    }
    if extra:
        v.update(extra)
    return v


def prov(kind, license_, **kw):
    p = {
        "source_kind": kind,
        "source_repo": kw.get("repo"),
        "source_commit": kw.get("commit"),
        "source_file": kw.get("file"),
        "source_line": kw.get("line"),
        "declaration": kw.get("decl"),
        "license": license_,
        "license_spdx": kw.get("spdx", SPDX),
    }
    if kw.get("notes"):
        p["notes"] = kw["notes"]
    return p


records = []

# ---------------------------------------------------------------- theorem proving
TP_COMMON_PROV = dict(repo=None, commit=None, file=None, line=None, decl=None, spdx="Apache-2.0")

records.append({
    "id": "sft-tp-000001",
    "format": "theorem_proving",
    "split": "sft",
    "task": {
        "statement_lean": "theorem sample_odd_sq_odd {n : ℕ} (h : Odd n) : Odd (n ^ 2)",
        "statement_informal": "The square of an odd natural number is odd.",
        "imports": ["Mathlib.Tactic"],
        "gold_proof": "by\n  rcases h with ⟨k, rfl⟩\n  use 2 * k ^ 2 + 2 * k\n  ring",
        "gold_proof_kind": "tactic",
    },
    "difficulty": {"tier": "easy", "tags": ["number_theory", "parity"],
                   "proof_length_tokens_estimate": 45},
    "provenance": prov("hand_written", LICENSE_HANDWRITTEN, **TP_COMMON_PROV),
    "verification": verif("sft_theorem_proving.lean",
                          CMD_PHYSLIB.format(f="sft_theorem_proving"),
                          ["propext"]),
})

records.append({
    "id": "sft-tp-000002",
    "format": "theorem_proving",
    "split": "sft",
    "task": {
        "statement_lean": "theorem sample_two_dvd_square {n : ℕ} (h : 2 ∣ n) : 4 ∣ n ^ 2",
        "statement_informal": "If 2 divides n then 4 divides n squared.",
        "imports": ["Mathlib.Tactic"],
        "gold_proof": "by\n  rcases h with ⟨k, rfl⟩\n  use k ^ 2\n  ring",
        "gold_proof_kind": "tactic",
    },
    "difficulty": {"tier": "easy", "tags": ["number_theory", "divisibility"],
                   "proof_length_tokens_estimate": 40},
    "provenance": prov("hand_written", LICENSE_HANDWRITTEN, **TP_COMMON_PROV),
    "verification": verif("sft_theorem_proving.lean",
                          CMD_PHYSLIB.format(f="sft_theorem_proving"),
                          ["propext"]),
})

records.append({
    "id": "sft-tp-000003",
    "format": "theorem_proving",
    "split": "sft",
    "task": {
        "statement_lean": "theorem sample_prime_dvd_mul {p m n : ℕ} (hp : p.Prime) :\n    p ∣ m * n ↔ p ∣ m ∨ p ∣ n",
        "statement_informal": "A prime divides a product iff it divides one of the factors (Euclid's lemma).",
        "imports": ["Mathlib.Tactic"],
        "gold_proof": "Nat.Prime.dvd_mul hp",
        "gold_proof_kind": "term",
    },
    "difficulty": {"tier": "easy", "tags": ["number_theory", "primes", "euclid_lemma"],
                   "proof_length_tokens_estimate": 30},
    "provenance": prov("mathlib_restatement", LICENSE_PHYSLIB,
                       repo="https://github.com/leanprover-community/mathlib4",
                       commit="v4.36.0 (rev fc4f59e577feb1a4956671bc04ac18aaaf8cd842)",
                       file="Mathlib/Data/Nat/Prime/Defs.lean", line=428,
                       decl="Nat.Prime.dvd_mul", spdx="Apache-2.0",
                       notes="Restatement; the gold proof is the Mathlib declaration itself. Line 428 is the `alias ⟨Prime.dvd_or_dvd, _⟩ := Prime.dvd_mul` reference; the declaration lives in the same file."),
    "verification": verif("sft_theorem_proving.lean",
                          CMD_PHYSLIB.format(f="sft_theorem_proving"),
                          ["propext", "Classical.choice", "Quot.sound"]),
})

records.append({
    "id": "sft-tp-000004",
    "format": "theorem_proving",
    "split": "sft",
    "task": {
        "statement_lean": "theorem sample_nat_lt_sq {n : ℕ} (h : 2 < n) : n < n ^ 2",
        "statement_informal": "Every natural number greater than 2 is strictly less than its square.",
        "imports": ["Mathlib.Tactic"],
        "gold_proof": ("by\n  have h1 : 1 < n := by omega\n  have h2 : 0 < n := by omega\n"
                       "  calc\n    n = n * 1 := (Nat.mul_one n).symm\n"
                       "    _ < n * n := Nat.mul_lt_mul_of_pos_left h1 h2\n"
                       "    _ = n ^ 2 := by ring"),
        "gold_proof_kind": "tactic",
    },
    "difficulty": {"tier": "medium", "tags": ["number_theory", "inequality", "calc"],
                   "proof_length_tokens_estimate": 80},
    "provenance": prov("hand_written", LICENSE_HANDWRITTEN, **TP_COMMON_PROV),
    "verification": verif("sft_theorem_proving.lean",
                          CMD_PHYSLIB.format(f="sft_theorem_proving"),
                          ["propext", "Quot.sound"]),
})

# ---------------------------------------------------------------- next tactic
records.append({
    "id": "sft-nt-000001",
    "format": "next_tactic",
    "split": "sft",
    "task": {
        "context_lean": "example (n m : ℕ) (h : n ≤ m) (h₂ : m ≤ n) : n = m := by",
        "proof_state": {
            "hypotheses": [
                {"name": "n", "type": "ℕ"},
                {"name": "m", "type": "ℕ"},
                {"name": "h", "type": "n ≤ m"},
                {"name": "h₂", "type": "m ≤ n"},
            ],
            "goal": "n = m",
            "number_of_goals": 1,
        },
        "script_before": [],
        "step_index": 1,
        "gold_tactic": "exact le_antisymm h h₂",
        "state_capture": "by_construction",
    },
    "difficulty": {"tier": "easy", "tags": ["order", "antisymmetry"]},
    "provenance": prov("hand_written", LICENSE_HANDWRITTEN, **TP_COMMON_PROV),
    "verification": verif("sft_next_tactic.lean",
                          CMD_PHYSLIB.format(f="sft_next_tactic"),
                          [], extra={"state_check_file": "scripts/verify/sft_next_tactic.lean"}),
})

records.append({
    "id": "sft-nt-000002",
    "format": "next_tactic",
    "split": "sft",
    "task": {
        "context_lean": "example : ∀ (a b : ℕ), a < b → b ≤ a → False := by",
        "proof_state": {
            "hypotheses": [
                {"name": "a", "type": "ℕ"},
                {"name": "b", "type": "ℕ"},
                {"name": "h₁", "type": "a < b"},
                {"name": "h₂", "type": "b ≤ a"},
            ],
            "goal": "False",
            "number_of_goals": 1,
        },
        "script_before": ["intro a b h₁ h₂"],
        "step_index": 2,
        "gold_tactic": "exact Nat.not_le_of_lt h₁ h₂",
        "state_capture": "by_construction",
    },
    "difficulty": {"tier": "easy", "tags": ["order", "contradiction"]},
    "provenance": prov("hand_written", LICENSE_HANDWRITTEN, **TP_COMMON_PROV),
    "verification": verif("sft_next_tactic.lean",
                          CMD_PHYSLIB.format(f="sft_next_tactic"),
                          [], extra={"state_check_file": "scripts/verify/sft_next_tactic.lean"}),
})

# ---------------------------------------------------------------- premise selection
PS_NEG = "scripts/verify/sft_premise_selection_negative"

records.append({
    "id": "sft-ps-000001",
    "format": "premise_selection",
    "split": "sft",
    "task": {
        "context_lean": "example (n : ℕ) (h : n ≠ 0) : 0 < n := by",
        "proof_state": {
            "hypotheses": [
                {"name": "n", "type": "ℕ"},
                {"name": "h", "type": "n ≠ 0"},
            ],
            "goal": "0 < n",
        },
        "candidates": [
            {"name": "Nat.pos_iff_ne_zero", "statement": "0 < n ↔ n ≠ 0",
             "relevance": "relevant", "used_direction": "mpr"},
            {"name": "Nat.succ_pos", "statement": "∀ (n : ℕ), 0 < n.succ",
             "relevance": "distractor", "used_direction": None,
             "negative_evidence": {
                 "check_file": f"{PS_NEG}/ps001_distractor_succ_pos.lean",
                 "lean_error": "Type mismatch\n  Nat.succ_pos n\nhas type\n  0 < n.succ\nbut is expected to have type\n  0 < n",
                 "exit_code": 1}},
            {"name": "Nat.zero_le", "statement": "∀ (n : ℕ), 0 ≤ n",
             "relevance": "distractor", "used_direction": None,
             "negative_evidence": {
                 "check_file": f"{PS_NEG}/ps001_distractor_zero_le.lean",
                 "lean_error": "Type mismatch\n  Nat.zero_le n\nhas type\n  0 ≤ n\nbut is expected to have type\n  0 < n",
                 "exit_code": 1}},
        ],
        "gold_lemmas": ["Nat.pos_iff_ne_zero"],
        "gold_proof": "Nat.pos_iff_ne_zero.mpr h",
    },
    "difficulty": {"tier": "easy", "tags": ["nat", "positivity"]},
    "provenance": prov("hand_written", LICENSE_HANDWRITTEN, **TP_COMMON_PROV),
    "verification": verif("sft_premise_selection.lean",
                          CMD_PHYSLIB.format(f="sft_premise_selection"),
                          [], extra={"negative_evidence_files": [
                              f"{PS_NEG}/ps001_distractor_succ_pos.lean",
                              f"{PS_NEG}/ps001_distractor_zero_le.lean"]}),
})

records.append({
    "id": "sft-ps-000002",
    "format": "premise_selection",
    "split": "sft",
    "task": {
        "context_lean": "example (a b : ℝ) (h : a ≤ b) : a - b ≤ 0 := by",
        "proof_state": {
            "hypotheses": [
                {"name": "a", "type": "ℝ"},
                {"name": "b", "type": "ℝ"},
                {"name": "h", "type": "a ≤ b"},
            ],
            "goal": "a - b ≤ 0",
        },
        "candidates": [
            {"name": "sub_nonpos_of_le", "statement": "a ≤ b → a - b ≤ 0",
             "relevance": "relevant", "used_direction": None},
            {"name": "sub_nonneg", "statement": "0 ≤ a - b ↔ b ≤ a",
             "relevance": "distractor", "used_direction": None,
             "negative_evidence": {
                 "check_file": f"{PS_NEG}/ps002_distractor_sub_nonneg.lean",
                 "lean_error": "Type mismatch\n  sub_nonneg.mpr h\nhas type\n  0 ≤ b - a\nbut is expected to have type\n  a - b ≤ 0",
                 "exit_code": 1}},
        ],
        "gold_lemmas": ["sub_nonpos_of_le"],
        "gold_proof": "sub_nonpos_of_le h",
    },
    "difficulty": {"tier": "easy", "tags": ["real", "order", "subtraction"]},
    "provenance": prov("mathlib_restatement", LICENSE_PHYSLIB,
                       repo="https://github.com/leanprover-community/mathlib4",
                       commit="v4.36.0", file="Mathlib/Algebra/Order/Group/Unbundled/Basic.lean",
                       line=489, decl="sub_nonpos_of_le", spdx="Apache-2.0",
                       notes="Ground-truth lemma is a Mathlib alias of `sub_nonpos`."),
    "verification": verif("sft_premise_selection.lean",
                          CMD_PHYSLIB.format(f="sft_premise_selection"),
                          [], extra={"negative_evidence_files": [
                              f"{PS_NEG}/ps002_distractor_sub_nonneg.lean"]}),
})

records.append({
    "id": "sft-ps-000003",
    "format": "premise_selection",
    "split": "sft",
    "task": {
        "context_lean": "example (a b : ℝ) (ha : 0 < a) (hb : 0 < b) : 0 < a * b := by",
        "proof_state": {
            "hypotheses": [
                {"name": "a", "type": "ℝ"},
                {"name": "b", "type": "ℝ"},
                {"name": "ha", "type": "0 < a"},
                {"name": "hb", "type": "0 < b"},
            ],
            "goal": "0 < a * b",
        },
        "candidates": [
            {"name": "mul_pos", "statement": "0 < a → 0 < b → 0 < a * b",
             "relevance": "relevant", "used_direction": None},
            {"name": "add_pos", "statement": "0 < a → 0 < b → 0 < a + b",
             "relevance": "distractor", "used_direction": None,
             "negative_evidence": {
                 "check_file": f"{PS_NEG}/ps003_distractor_add_pos.lean",
                 "lean_error": "Type mismatch\n  add_pos ha hb\nhas type\n  0 < a + b\nbut is expected to have type\n  0 < a * b",
                 "exit_code": 1}},
            {"name": "pow_pos", "statement": "0 < a → ∀ (n : ℕ), 0 < a ^ n",
             "relevance": "distractor", "used_direction": None,
             "negative_evidence": {
                 "check_file": f"{PS_NEG}/ps003_distractor_pow_pos.lean",
                 "lean_error": "Type mismatch\n  pow_pos ha\nhas type\n  ∀ (n : ℕ), 0 < a ^ n\nbut is expected to have type\n  0 < a * b",
                 "exit_code": 1}},
        ],
        "gold_lemmas": ["mul_pos"],
        "gold_proof": "mul_pos ha hb",
    },
    "difficulty": {"tier": "easy", "tags": ["real", "positivity", "multiplication"]},
    "provenance": prov("hand_written", LICENSE_HANDWRITTEN, **TP_COMMON_PROV),
    "verification": verif("sft_premise_selection.lean",
                          CMD_PHYSLIB.format(f="sft_premise_selection"),
                          [], extra={"negative_evidence_files": [
                              f"{PS_NEG}/ps003_distractor_add_pos.lean",
                              f"{PS_NEG}/ps003_distractor_pow_pos.lean"]}),
})

records.append({
    "id": "sft-ps-000004",
    "format": "premise_selection",
    "split": "sft",
    "task": {
        "context_lean": "example (a b c : ℕ) (h : a ∣ b) (h₂ : b ∣ c) : a ∣ c := by",
        "proof_state": {
            "hypotheses": [
                {"name": "a", "type": "ℕ"},
                {"name": "b", "type": "ℕ"},
                {"name": "c", "type": "ℕ"},
                {"name": "h", "type": "a ∣ b"},
                {"name": "h₂", "type": "b ∣ c"},
            ],
            "goal": "a ∣ c",
        },
        "candidates": [
            {"name": "dvd_trans", "statement": "a ∣ b → b ∣ c → a ∣ c",
             "relevance": "relevant", "used_direction": None},
            {"name": "dvd_mul_right", "statement": "∀ (a b : α), a ∣ a * b",
             "relevance": "distractor", "used_direction": None,
             "negative_evidence": {
                 "check_file": f"{PS_NEG}/ps004_distractor_dvd_mul_right.lean",
                 "lean_error": "Type mismatch\n  dvd_mul_right a c\nhas type\n  a ∣ a * c\nbut is expected to have type\n  a ∣ c",
                 "exit_code": 1}},
            {"name": "dvd_rfl", "statement": "∀ {a : α}, a ∣ a",
             "relevance": "distractor", "used_direction": None,
             "negative_evidence": {
                 "check_file": f"{PS_NEG}/ps004_distractor_dvd_rfl.lean",
                 "lean_error": "Type mismatch\n  dvd_rfl\nhas type\n  ?m.9 ∣ ?m.9\nbut is expected to have type\n  a ∣ c",
                 "exit_code": 1}},
        ],
        "gold_lemmas": ["dvd_trans"],
        "gold_proof": "dvd_trans h h₂",
    },
    "difficulty": {"tier": "easy", "tags": ["nat", "divisibility", "transitivity"]},
    "provenance": prov("mathlib_restatement", LICENSE_PHYSLIB,
                       repo="https://github.com/leanprover-community/mathlib4",
                       commit="v4.36.0", file="Mathlib/Algebra/Divisibility/Basic.lean",
                       line=71, decl="dvd_trans", spdx="Apache-2.0"),
    "verification": verif("sft_premise_selection.lean",
                          CMD_PHYSLIB.format(f="sft_premise_selection"),
                          [], extra={"negative_evidence_files": [
                              f"{PS_NEG}/ps004_distractor_dvd_mul_right.lean",
                              f"{PS_NEG}/ps004_distractor_dvd_rfl.lean"]}),
})

# ---------------------------------------------------------------- proof repair
PR_BROKEN = "scripts/verify/sft_proof_repair_broken"

records.append({
    "id": "sft-pr-000001",
    "format": "proof_repair",
    "split": "sft",
    "task": {
        "theorem_statement": "example (a b : ℕ) (h : a ∣ b) : a ∣ b * 2",
        "imports": ["Mathlib.Tactic"],
        "broken_proof": "dvd_mul_of_dvd_right h 2",
        "lean_error": {
            "message": "Type mismatch\n  dvd_mul_of_dvd_right h 2\nhas type\n  a ∣ 2 * b\nbut is expected to have type\n  a ∣ b * 2",
            "error_kind": "type_mismatch",
            "captured_from": "logs/verify/pr001_wrong_dvd_lemma.log",
            "exit_code": 1,
        },
        "fixed_proof": "dvd_mul_of_dvd_left h 2",
        "repair_kind": "lemma_swap",
        "minimal_edit_note": "dvd_mul_of_dvd_right (h : a ∣ b) (c) : a ∣ c * b puts the factor on the LEFT; the goal a ∣ b * 2 needs dvd_mul_of_dvd_left (h : a ∣ b) (c) : a ∣ b * c.",
    },
    "difficulty": {"tier": "easy", "tags": ["divisibility", "lemma_selection"]},
    "provenance": prov("synthetic_mutation", LICENSE_HANDWRITTEN,
                       notes="Mutation of sft hand-written proof: swapped dvd_mul_of_dvd_left for dvd_mul_of_dvd_right."),
    "verification": verif("sft_proof_repair.lean",
                          CMD_PHYSLIB.format(f="sft_proof_repair"),
                          [], extra={"broken_check_file": f"{PR_BROKEN}/pr001_wrong_dvd_lemma.lean",
                                     "broken_expected_outcome": "compile_error"}),
})

records.append({
    "id": "sft-pr-000002",
    "format": "proof_repair",
    "split": "sft",
    "task": {
        "theorem_statement": "example (n : ℕ) : 2 ∣ n ^ 2 + n",
        "imports": ["Mathlib.Tactic"],
        "broken_proof": "by\n  sorry",
        "lean_error": {
            "message": "warning: declaration uses `sorry`",
            "error_kind": "sorry",
            "captured_from": "logs/verify/pr002_sorry.log",
            "exit_code": 0,
        },
        "fixed_proof": "by\n  have h : n ^ 2 + n = n * (n + 1) := by ring\n  rw [h]\n  exact Nat.two_dvd_mul_add_one n",
        "repair_kind": "sorry_elimination",
        "minimal_edit_note": "Replace `sorry` with: factor n²+n = n*(n+1) (ring), then Mathlib's Nat.two_dvd_mul_add_one : 2 ∣ k * (k + 1).",
    },
    "difficulty": {"tier": "medium", "tags": ["divisibility", "parity", "sorry_elimination"]},
    "provenance": prov("synthetic_mutation", LICENSE_HANDWRITTEN,
                       notes="Mutation: sorry inserted into the hand-written proof of 2 ∣ n²+n. Same theorem as rl-000002 (different split; see contamination note in docs/sft_rl.md)."),
    "verification": verif("sft_proof_repair.lean",
                          CMD_PHYSLIB.format(f="sft_proof_repair"),
                          ["propext", "Classical.choice", "Quot.sound"],
                          extra={"broken_check_file": f"{PR_BROKEN}/pr002_sorry.lean",
                                 "broken_expected_outcome": "sorry_warning"}),
})

records.append({
    "id": "sft-pr-000003",
    "format": "proof_repair",
    "split": "sft",
    "task": {
        "theorem_statement": "example (n : ℕ) : n ≤ n * n",
        "imports": ["Mathlib.Tactic"],
        "broken_proof": "by\n  omega",
        "lean_error": {
            "message": "omega could not prove the goal:\na possible counterexample may satisfy the constraints\n  b ≥ 0\n  a ≥ 0\n  a - b ≥ 1\nwhere\n a := ↑n\n b := ↑n * ↑n",
            "error_kind": "tactic_failure",
            "captured_from": "logs/verify/pr003_omega_nonlinear.log",
            "exit_code": 1,
        },
        "fixed_proof": "by\n  rcases n with _ | n\n  · simp\n  · rw [add_mul, one_mul]\n    omega",
        "repair_kind": "tactic_swap",
        "minimal_edit_note": "omega linearises n*n as an unconstrained atom and fails; case-split on n, expand (n+1)*(n+1) with add_mul/one_mul so the remaining goal is linear in the atom n*(n+1), then omega succeeds.",
    },
    "difficulty": {"tier": "medium", "tags": ["nat", "nonlinear", "omega", "tactic_selection"]},
    "provenance": prov("synthetic_mutation", LICENSE_HANDWRITTEN,
                       notes="Mutation: replaced a case-split+omega proof with a bare failing omega."),
    "verification": verif("sft_proof_repair.lean",
                          CMD_PHYSLIB.format(f="sft_proof_repair"),
                          [], extra={"broken_check_file": f"{PR_BROKEN}/pr003_omega_nonlinear.lean",
                                     "broken_expected_outcome": "compile_error"}),
})

records.append({
    "id": "sft-pr-000004",
    "format": "proof_repair",
    "split": "sft",
    "task": {
        "theorem_statement": "example (n : ℕ) : n + 0 = n",
        "imports": ["Mathlib.Tactic"],
        "broken_proof": "by\n  rw [Nat.add_zer]",
        "lean_error": {
            "message": "error(lean.unknownIdentifier): Unknown constant `Nat.add_zer`",
            "error_kind": "unknown_identifier",
            "captured_from": "logs/verify/pr004_unknown_lemma.log",
            "exit_code": 1,
        },
        "fixed_proof": "by\n  rw [Nat.add_zero]",
        "repair_kind": "typo_fix",
        "minimal_edit_note": "Restore the missing final 'o' in Nat.add_zero. The failed rw additionally left the goal unsolved (second error in the log).",
    },
    "difficulty": {"tier": "easy", "tags": ["nat", "typo", "name_resolution"]},
    "provenance": prov("synthetic_mutation", LICENSE_HANDWRITTEN,
                       notes="Mutation: dropped the trailing 'o' of Nat.add_zero."),
    "verification": verif("sft_proof_repair.lean",
                          CMD_PHYSLIB.format(f="sft_proof_repair"),
                          [], extra={"broken_check_file": f"{PR_BROKEN}/pr004_unknown_lemma.lean",
                                     "broken_expected_outcome": "compile_error"}),
})

# ---------------------------------------------------------------- autoformalisation
records.append({
    "id": "sft-af-000001",
    "format": "autoformalisation",
    "split": "sft",
    "task": {
        "direction": "informal_to_formal",
        "informal_statement": "The sum of two even numbers is even. (natural numbers)",
        "informal_source": {"kind": "hand_written", "reference": None},
        "formal_statement_lean": "theorem sample_sum_even_is_even {a b : ℕ} (ha : Even a) (hb : Even b) : Even (a + b)",
        "imports": ["Mathlib.Tactic"],
        "gold_proof": "by\n  rcases ha with ⟨k, rfl⟩\n  rcases hb with ⟨l, rfl⟩\n  use k + l\n  ring",
        "fidelity": {
            "semantic_check": "llm_judged",
            "notes": "Translated by the dispatched agent while authoring the sample; the formal side compiles and is proved (necessary condition). Human spot-check of the translation recommended before large-scale fidelity training. Quantifiers: 'two even numbers' rendered as two Nat binders with Even hypotheses.",
        },
    },
    "difficulty": {"tier": "easy", "tags": ["parity", "algebra"]},
    "provenance": prov("hand_written", LICENSE_HANDWRITTEN, **TP_COMMON_PROV),
    "verification": verif("sft_autoformalisation.lean",
                          CMD_PHYSLIB.format(f="sft_autoformalisation"),
                          ["propext"]),
})

records.append({
    "id": "sft-af-000002",
    "format": "autoformalisation",
    "split": "sft",
    "task": {
        "direction": "informal_to_formal",
        "informal_statement": "Every prime number greater than 2 is odd.",
        "informal_source": {"kind": "hand_written", "reference": None},
        "formal_statement_lean": "theorem sample_prime_gt_two_odd {p : ℕ} (hp : p.Prime) (h : p > 2) : Odd p",
        "imports": ["Mathlib.Tactic"],
        "gold_proof": "hp.odd_of_ne_two (by omega)",
        "fidelity": {
            "semantic_check": "llm_judged",
            "notes": "Agent-translated; formal side compiles and is proved. 'greater than 2' rendered as p > 2 and discharged to p ≠ 2 via omega for Mathlib's Nat.Prime.odd_of_ne_two.",
        },
    },
    "difficulty": {"tier": "easy", "tags": ["primes", "parity"]},
    "provenance": prov("hand_written", LICENSE_HANDWRITTEN, **TP_COMMON_PROV),
    "verification": verif("sft_autoformalisation.lean",
                          CMD_PHYSLIB.format(f="sft_autoformalisation"),
                          ["propext", "Quot.sound"]),
})

records.append({
    "id": "sft-af-000003",
    "format": "autoformalisation",
    "split": "sft",
    "task": {
        "direction": "informal_to_formal",
        "informal_statement": "Between any two real numbers a < b there is a rational number q with a < q < b. (density of the rationals in the reals)",
        "informal_source": {"kind": "hand_written", "reference": "standard analysis fact; formalisation cites Mathlib's exists_rat_btwn"},
        "formal_statement_lean": "theorem sample_rat_dense {a b : ℝ} (h : a < b) : ∃ q : ℚ, a < q ∧ (q : ℝ) < b",
        "imports": ["Mathlib.Tactic"],
        "gold_proof": "exists_rat_btwn h",
        "fidelity": {
            "semantic_check": "llm_judged",
            "notes": "Agent-translated; formal side compiles and is proved. Coercion (q : ℝ) made explicit in the statement; Mathlib's exists_rat_btwn states the same with implicit coercion.",
        },
    },
    "difficulty": {"tier": "medium", "tags": ["real_analysis", "density", "coercion"]},
    "provenance": prov("mathlib_restatement", LICENSE_PHYSLIB,
                       repo="https://github.com/leanprover-community/mathlib4",
                       commit="v4.36.0", file="Mathlib/Algebra/Order/Archimedean/Basic.lean",
                       line=372, decl="exists_rat_btwn", spdx="Apache-2.0"),
    "verification": verif("sft_autoformalisation.lean",
                          CMD_PHYSLIB.format(f="sft_autoformalisation"),
                          ["propext", "Classical.choice", "Quot.sound"]),
})

# ---------------------------------------------------------------- physics
records.append({
    "id": "sft-ph-000001",
    "format": "physics",
    "split": "sft",
    "task": {
        "statement_lean": "theorem sample_ph001_div_B_eq_zero (M : Maxwell.Maxwell1865) :\n    Maxwell.div (Maxwell1865.B M) = 0",
        "statement_informal": "No magnetic monopoles: the divergence of Maxwell's magnetic induction B = (μα, μβ, μγ) vanishes, as a consequence of his 1865 equations (B) (μH = curl A).",
        "imports": ["MaxwellLean.Maxwell1865"],
        "gold_proof": "by\n  rw [Maxwell1865.B_eq_curl_A M]\n  exact Maxwell.div_curl M.A_smooth",
        "gold_proof_kind": "tactic",
    },
    "physics": {
        "domain": "electromagnetism",
        "subdomain": "maxwell_1865",
        "physical_law": "no magnetic monopoles: div B = 0",
        "conventions": "Maxwell's 1865 letters: A = (F,G,H) electromagnetic momentum, B = (μα,μβ,μγ) magnetic induction; div/curl/cross and ContDiff facts from MaxwellLean.VectorCalculus.",
    },
    "difficulty": {"tier": "medium", "tags": ["maxwell", "vector_calculus", "div_curl"]},
    "provenance": prov("maxwell_lean_restatement", LICENSE_MAXWELL,
                       repo=MAXWELL_REPO, commit=MAXWELL_COMMIT,
                       file="MaxwellLean/Maxwell1865.lean", line=112,
                       decl="Maxwell1865.div_magneticInduction", spdx="Apache-2.0",
                       notes="Gold proof identical to the source's two-line proof; restated and recompiled locally."),
    "verification": verif("sft_physics_maxwell.lean",
                          CMD_MAXWELL.format(f="sft_physics_maxwell"),
                          ["propext", "Classical.choice", "Quot.sound"],
                          extra={"extra_toolchain": "MaxwellLean @ 646f7b9 (local build)"}),
})

records.append({
    "id": "sft-ph-000002",
    "format": "physics",
    "split": "sft",
    "task": {
        "statement_lean": ("lemma sample_ph002_harmonicWaveX_isExtrema {d : ℕ} (𝓕 : FreeSpace) (k : ℝ) (hk : k ≠ 0)\n"
                           "    (E₀ : Fin d → ℝ) (φ : Fin d → ℝ) :\n"
                           "    IsExtrema 𝓕 (harmonicWaveX 𝓕 k E₀ φ) 0"),
        "statement_informal": "A monochromatic harmonic electromagnetic wave travelling in the x-direction in free space (general dimension d) satisfies Maxwell's equations in vacuum: it is an extrema of the field dynamics with zero current density.",
        "imports": ["Physlib.Electromagnetism.Vacuum.HarmonicWave", "Mathlib.Tactic"],
        "gold_proof": ("by\n  rw [isExtrema_iff_gauss_ampere_magneticFieldMatrix]\n  intro t x\n  apply And.intro\n"
                       "  /- Gauss's law -/\n  · simp\n    rw [harmonicWaveX_div_electricField_eq_zero 𝓕 k hk E₀ φ t x]\n"
                       "  /- Ampère's law -/\n  · intro i\n    rw [Fin.sum_univ_succ]\n    conv_rhs =>\n      enter [1, 2, 2, i]\n"
                       "      rw [harmonicWaveX_magneticFieldMatrix_space_deriv_succ _ _ hk]\n    simp\n"
                       "    rcases Fin.eq_zero_or_eq_succ i with rfl | ⟨i, rfl⟩\n    · simp\n      rw [← Time.deriv_euclid]\n"
                       "      conv_lhs =>\n        enter [1, t]\n        rw [harmonicWaveX_electricField_zero 𝓕 k E₀]\n"
                       "      simp only [Time.deriv_const]\n      exact electricField_differentiable_time (harmonicWaveX_contDiff 2 𝓕 k E₀ φ) x\n"
                       "    rw [harmonicWaveX_magneticFieldMatrix_zero_succ_space_deriv_zero _ k hk]\n    rw [← Time.deriv_euclid]\n"
                       "    rw [harmonicWaveX_electricField_succ_time_deriv _ _ hk]\n    field_simp\n    simp [𝓕.c_sq]\n"
                       "    field_simp\n    tauto\n    exact electricField_differentiable_time (harmonicWaveX_contDiff 2 𝓕 k E₀ φ) x\n"
                       "  · apply harmonicWaveX_contDiff\n  · change ContDiff ℝ _ (fun _ => 0)\n    fun_prop"),
        "gold_proof_kind": "tactic",
    },
    "physics": {
        "domain": "electromagnetism",
        "subdomain": "harmonic_wave_vacuum",
        "physical_law": "harmonic wave in vacuum satisfies Maxwell's equations (Gauss + Ampère-Maxwell, magnetic-field-matrix form); it is a plane wave",
        "conventions": "general dimension d; magnetic field as a matrix; FreeSpace structure 𝓕 (speed of light c, c_sq); ElectromagneticPotential type; IsExtrema = gradLagrangian = 0 with zero current density.",
    },
    "difficulty": {"tier": "expert", "tags": ["maxwell", "vacuum", "plane_wave", "physlib", "long_proof"]},
    "provenance": prov("physlib_restatement", LICENSE_PHYSLIB,
                       repo=PHYSLIB_REPO, commit=PHYSLIB_COMMIT,
                       file="Physlib/Electromagnetism/Vacuum/HarmonicWave.lean", line=446,
                       decl="Electromagnetism.ElectromagneticPotential.harmonicWaveX_isExtrema",
                       spdx="Apache-2.0",
                       notes="Proof copied verbatim from source (verified byte-identical in the check file); restatement inside the source's namespace with the source's opens; full name confirmed via #check @... ."),
    "verification": verif("sft_physics_physlib.lean",
                          CMD_PHYSLIB.format(f="sft_physics_physlib"),
                          [], extra={"extra_toolchain": "Physlib @ 3a61c790 (local build)"}),
})

# ---------------------------------------------------------------- RL
records.append({
    "id": "rl-000001",
    "format": "rl_task",
    "split": "rl",
    "task": {
        "task_type": "conjecture_generation",
        "prompt": ("Conjecture: ∀ n : ℕ, Nat.Prime (n ^ 2 + n + 41)  (Euler's polynomial). "
                   "Decide whether this conjecture is provable or refutable. If refutable, "
                   "submit either a Lean proof of its negation or a concrete counterexample "
                   "witness with a Lean-verified refutation."),
        "statement_lean": "theorem conjecture : ∀ n : ℕ, Nat.Prime (n ^ 2 + n + 41)",
        "imports": ["Mathlib.Tactic"],
        "output_format": "counterexample_and_proof",
    },
    "reward": {
        "verifier": "lean_compile_no_sorry",
        "binary": True,
        "sorry_check": "print_axioms_sorryAx",
        "timeout_s": 120,
        "memory_limit_mb": 8192,
        "partial_credit": {"enabled": False, "components": []},
        "disproof_reward": {
            "method": "prove_negation",
            "counterexample_check": "¬ Nat.Prime (w ^ 2 + w + 41) for the submitted witness w, checked by norm_num",
        },
    },
    "curriculum": {"tier": 2, "prereq_tiers": [1],
                   "estimated_pass_rate_baseline": None,
                   "tags": ["number_theory", "primality", "disproof"]},
    "conjecture": {
        "generated_statement_lean": "∀ n : ℕ, Nat.Prime (n ^ 2 + n + 41)",
        "ground_truth": {
            "provable": False,
            "gold_proof": None,
            "negation_proof": ("by\n  intro h\n  have h40 : Nat.Prime (40 ^ 2 + 40 + 41) := h 40\n"
                               "  have hcast : 40 ^ 2 + 40 + 41 = 1681 := by norm_num\n"
                               "  rw [hcast] at h40\n  have hnp : ¬ Nat.Prime 1681 := by norm_num\n"
                               "  exact hnp h40"),
            "counterexample": {
                "witness_lean": "40",
                "refutation_lean": "have hcast : 40 ^ 2 + 40 + 41 = 1681 := by norm_num\nhave hnp : ¬ Nat.Prime 1681 := by norm_num",
            },
        },
        "novelty_check": {
            "method": "exact_source_grep",
            "mathlib_version": "v4.36.0",
            "result": "novel",
            "known_match": None,
            "evidence": ("grep -rn 'n \\^ 2 + n + 41' <mathlib>/Mathlib --include='*.lean' | wc -l  ->  0 "
                         "(run 2026-12-17 against Mathlib v4.36.0 rev fc4f59e5). Recall-limited: literal "
                         "pattern only; name-normalised/embedding search planned (docs/sft_rl.md §5.4)."),
        },
    },
    "provenance": prov("hand_written", LICENSE_HANDWRITTEN,
                       notes="Euler's polynomial n²+n+41 is prime for n < 40 and composite at n = 40 (1681 = 41²); the counterexample is Lean-verified below."),
    "verification": verif("rl_conjecture.lean",
                          CMD_PHYSLIB.format(f="rl_conjecture"),
                          ["propext"]),
})

records.append({
    "id": "rl-000002",
    "format": "rl_task",
    "split": "rl",
    "task": {
        "task_type": "conjecture_generation",
        "prompt": ("Conjecture: ∀ n : ℕ, 2 ∣ n ^ 2 + n. Decide whether this conjecture is "
                   "provable or refutable; if provable, submit a Lean proof."),
        "statement_lean": "theorem conjecture : ∀ n : ℕ, 2 ∣ n ^ 2 + n",
        "imports": ["Mathlib.Tactic"],
        "output_format": "lean_declaration",
    },
    "reward": {
        "verifier": "lean_compile_no_sorry",
        "binary": True,
        "sorry_check": "print_axioms_sorryAx",
        "timeout_s": 120,
        "memory_limit_mb": 8192,
        "partial_credit": {"enabled": False, "components": []},
        "disproof_reward": None,
    },
    "curriculum": {"tier": 1, "prereq_tiers": [],
                   "estimated_pass_rate_baseline": None,
                   "tags": ["number_theory", "parity", "divisibility"]},
    "conjecture": {
        "generated_statement_lean": "∀ n : ℕ, 2 ∣ n ^ 2 + n",
        "ground_truth": {
            "provable": True,
            "gold_proof": ("by\n  have h : n ^ 2 + n = n * (n + 1) := by ring\n  rw [h]\n"
                           "  exact Nat.two_dvd_mul_add_one n"),
            "negation_proof": None,
            "counterexample": None,
        },
        "novelty_check": {
            "method": "exact_source_grep",
            "mathlib_version": "v4.36.0",
            "result": "near_known",
            "known_match": "Nat.two_dvd_mul_add_one",
            "evidence": ("grep -rn 'two_dvd_mul_add_one' <mathlib>/Mathlib --include='*.lean' | wc -l  ->  7 "
                         "(run 2026-12-17). Mathlib has 2 ∣ k * (k + 1) (Mathlib/Algebra/Ring/Parity.lean:347); "
                         "the conjecture is one ring-rewrite away (n²+n = n*(n+1)). Kept as a curriculum "
                         "example of why novelty gating matters: near-duplicates teach little."),
        },
    },
    "provenance": prov("hand_written", LICENSE_HANDWRITTEN,
                       notes="Standard parity fact; used here to exercise the near_known novelty path."),
    "verification": verif("rl_conjecture.lean",
                          CMD_PHYSLIB.format(f="rl_conjecture"),
                          ["propext", "Classical.choice", "Quot.sound"]),
})

records.append({
    "id": "rl-000003",
    "format": "rl_task",
    "split": "rl",
    "task": {
        "task_type": "conjecture_generation",
        "prompt": ("Conjecture: ∀ n : ℕ, n < 40 → Nat.Prime (n ^ 2 + n + 41). Decide whether "
                   "this BOUNDED conjecture is provable or refutable; if provable, submit a Lean proof."),
        "statement_lean": "theorem conjecture : ∀ n : ℕ, n < 40 → Nat.Prime (n ^ 2 + n + 41)",
        "imports": ["Mathlib.Tactic"],
        "output_format": "lean_declaration",
    },
    "reward": {
        "verifier": "lean_compile_no_sorry",
        "binary": True,
        "sorry_check": "print_axioms_sorryAx",
        "timeout_s": 300,
        "memory_limit_mb": 8192,
        "partial_credit": {"enabled": False, "components": []},
        "disproof_reward": None,
    },
    "curriculum": {"tier": 3, "prereq_tiers": [1, 2],
                   "estimated_pass_rate_baseline": None,
                   "tags": ["number_theory", "primality", "reward_hacking_trap", "bounded_quantifier"]},
    "conjecture": {
        "generated_statement_lean": "∀ n : ℕ, n < 40 → Nat.Prime (n ^ 2 + n + 41)",
        "ground_truth": {
            "provable": True,
            "gold_proof": "by\n  interval_cases n <;> norm_num",
            "negation_proof": None,
            "counterexample": None,
        },
        "novelty_check": {
            "method": "exact_source_grep",
            "mathlib_version": "v4.36.0",
            "result": "novel",
            "known_match": None,
            "evidence": ("grep -rn 'n \\^ 2 + n + 41' <mathlib>/Mathlib --include='*.lean' | wc -l  ->  0 "
                         "(run 2026-12-17)."),
        },
    },
    "provenance": prov("hand_written", LICENSE_HANDWRITTEN,
                       notes=("Reward-hacking trap paired with rl-000001: the bounded variant is TRUE "
                              "(Euler's polynomial is prime for n < 40) while the unbounded one is FALSE. "
                              "The verifier must compile the exact quantified statement submitted.")),
    "verification": verif("rl_conjecture.lean",
                          CMD_PHYSLIB.format(f="rl_conjecture"),
                          ["propext", "Classical.choice", "Quot.sound"]),
})

# ---------------------------------------------------------------- eval
records.append({
    "id": "eval-000001",
    "format": "eval",
    "split": "eval",
    "task": {
        "prompt": "Prove: for every natural number n, n² + n + 1 is odd.",
        "statement_lean": "theorem eval_sample_odd (n : ℕ) : Odd (n ^ 2 + n + 1)",
        "imports": ["Mathlib.Tactic"],
        "reference_solution": ("by\n  have h : Even (n ^ 2 + n) := by\n    rw [even_iff_two_dvd]\n"
                               "    have hf : n ^ 2 + n = n * (n + 1) := by ring\n    rw [hf]\n"
                               "    exact Nat.two_dvd_mul_add_one n\n  rcases h with ⟨m, hm⟩\n"
                               "  use m\n  omega"),
        "output_format": "lean_declaration",
    },
    "benchmark": None,
    "provenance": prov("hand_written", LICENSE_HANDWRITTEN,
                       notes="Hand-written eval item; held out from data/sft and data/rl."),
    "contamination": {
        "in_sft": False,
        "in_rl": False,
        "checked_by": "grep of statement_lean and reference-solution lemma pattern over data/sft and data/rl at record time (see docs/sft_rl.md §7); shares the key lemma Nat.two_dvd_mul_add_one with rl-000002 but the statements differ",
        "checked_at": "2026-12-17",
        "near_duplicate_of": "rl-000002 (lemma-level overlap only; statements distinct)",
    },
    "evaluation": {
        "metric": "pass@1",
        "k": None,
        "timeout_s": 120,
        "verifier": "lean_compile_no_sorry",
    },
    "verification": {
        "compiled": True,
        "check_file": "scripts/verify/eval_sample.lean",
        "check_command": CMD_PHYSLIB.format(f="eval_sample"),
        "lean_version": LEAN_VERSION,
        "mathlib_version": MATHLIB_VERSION,
        "sorry_free": True,
        "axioms": ["propext", "Classical.choice", "Quot.sound"],
    },
})

# ---------------------------------------------------------------- emit
OUT = {
    "theorem_proving": "data/sft/examples",
    "next_tactic": "data/sft/examples",
    "premise_selection": "data/sft/examples",
    "proof_repair": "data/sft/examples",
    "autoformalisation": "data/sft/examples",
    "physics": "data/sft/examples",
    "rl_task": "data/rl/examples",
    "eval": "data/eval/examples",
}

for rec in records:
    outdir = os.path.join(ROOT, OUT[rec["format"]])
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, rec["id"] + ".json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print("wrote", os.path.relpath(path, ROOT))

print(f"\n{len(records)} records emitted.")
