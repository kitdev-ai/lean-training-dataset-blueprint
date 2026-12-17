-- PR-002 BROKEN (expected to compile WITH a sorry warning):
-- Goal: n : ℕ ⊢ 2 ∣ n ^ 2 + n
import Mathlib.Tactic

example (n : ℕ) : 2 ∣ n ^ 2 + n := by
  sorry
