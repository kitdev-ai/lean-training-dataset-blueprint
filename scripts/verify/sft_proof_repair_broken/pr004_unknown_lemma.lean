-- PR-004 BROKEN (expected to fail): misspelled lemma name.
-- Goal: n : ℕ ⊢ n + 0 = n
import Mathlib.Tactic

example (n : ℕ) : n + 0 = n := by
  rw [Nat.add_zer]
