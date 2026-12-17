/-
Evaluation sample check (data/eval). Held out: NOT used in SFT or RL.

EV-001: "For every natural number n, n² + n + 1 is odd."
Hand-written for this dataset; compiled against Mathlib v4.36.0.

Toolchain: Lean 4.36.0.
Compile with:  cd scripts/physics && lake env lean <this file>   (after `lake build`)
-/
import Mathlib.Tactic

theorem eval_sample_odd (n : ℕ) : Odd (n ^ 2 + n + 1) := by
  have h : Even (n ^ 2 + n) := by
    rw [even_iff_two_dvd]
    have hf : n ^ 2 + n = n * (n + 1) := by ring
    rw [hf]
    exact Nat.two_dvd_mul_add_one n
  rcases h with ⟨m, hm⟩
  use m
  omega

#print axioms eval_sample_odd
