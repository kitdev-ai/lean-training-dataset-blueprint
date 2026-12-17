-- PR-003 BROKEN (expected to fail): omega cannot prove the nonlinear goal.
-- Goal: n : ℕ ⊢ n ≤ n * n
import Mathlib.Tactic

example (n : ℕ) : n ≤ n * n := by
  omega
