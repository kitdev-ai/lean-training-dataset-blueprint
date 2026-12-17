-- PS-003 distractor (expected to fail): add_pos concludes 0 < a + b, goal is 0 < a * b.
import Mathlib.Tactic
example (a b : ℝ) (ha : 0 < a) (hb : 0 < b) : 0 < a * b := add_pos ha hb
