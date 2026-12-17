-- PR-001 BROKEN (expected to fail): wrong-side divisibility lemma.
-- Goal: a b : ℕ, h : a ∣ b ⊢ a ∣ b * 2
import Mathlib.Tactic

example (a b : ℕ) (h : a ∣ b) : a ∣ b * 2 :=
  dvd_mul_of_dvd_right h 2
