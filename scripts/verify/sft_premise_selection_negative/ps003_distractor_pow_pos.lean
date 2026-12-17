-- PS-003 distractor (expected to fail): pow_pos concludes positivity of a power of a.
import Mathlib.Tactic
example (a b : ℝ) (ha : 0 < a) (hb : 0 < b) : 0 < a * b := pow_pos ha
