/-
SFT format: proof_repair  (broken proof + Lean error -> fixed proof)

This file contains the FIXED proofs (all compile). The BROKEN proofs live in
sft_proof_repair_broken/*.lean, one file per case, each expected to fail;
scripts/verify/verify.sh captures their exact error output, which is what the
dataset records as `lean_error`.

Toolchain: Lean 4.36.0, Mathlib v4.36.0.
Compile with:  cd scripts/physics && lake env lean <this file>   (after `lake build`)
-/
import Mathlib.Tactic

-- PR-001. Goal: a b : ℕ, h : a ∣ b ⊢ a ∣ b * 2.
-- Broken proof used `dvd_mul_of_dvd_right h 2` (produces `a ∣ 2 * b`, wrong order).
-- Fix: `dvd_mul_of_dvd_left h 2 : a ∣ b * c` (Mathlib/Algebra/Divisibility/Basic.lean:84).
example (a b : ℕ) (h : a ∣ b) : a ∣ b * 2 :=
  dvd_mul_of_dvd_left h 2

-- PR-002. Goal: n : ℕ ⊢ 2 ∣ n ^ 2 + n.
-- Broken proof ended in `sorry` (reward: 0 under the no-sorry verifier).
-- Fix: factor n² + n = n * (n + 1) and use `Nat.two_dvd_mul_add_one`
-- (Mathlib/Algebra/Ring/Parity.lean:347).
example (n : ℕ) : 2 ∣ n ^ 2 + n := by
  have h : n ^ 2 + n = n * (n + 1) := by ring
  rw [h]
  exact Nat.two_dvd_mul_add_one n

-- PR-003. Goal: n : ℕ ⊢ n ≤ n * n.
-- Broken proof used `omega`, which cannot handle the nonlinear term n * n.
-- Fix: case split, then omega on the now-linear goal (omega atomises n * (n + 1)).
example (n : ℕ) : n ≤ n * n := by
  rcases n with _ | n
  · simp
  · rw [add_mul, one_mul]
    omega

-- PR-004. Goal: n : ℕ ⊢ n + 0 = n.
-- Broken proof misspelled the lemma as `Nat.add_zer` (unknown identifier).
-- Fix: `Nat.add_zero`.
example (n : ℕ) : n + 0 = n := by rw [Nat.add_zero]
