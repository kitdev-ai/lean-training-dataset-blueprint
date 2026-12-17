-- PS-004 distractor (expected to fail): dvd_rfl : a ∣ a, goal is a ∣ c.
import Mathlib.Tactic
example (a b c : ℕ) (h : a ∣ b) (h₂ : b ∣ c) : a ∣ c := dvd_rfl
