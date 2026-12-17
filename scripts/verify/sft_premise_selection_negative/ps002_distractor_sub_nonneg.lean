-- PS-002 distractor (expected to fail): sub_nonneg.mpr needs b ≤ a, but h : a ≤ b.
import Mathlib.Tactic
example (a b : ℝ) (h : a ≤ b) : a - b ≤ 0 := sub_nonneg.mpr h
