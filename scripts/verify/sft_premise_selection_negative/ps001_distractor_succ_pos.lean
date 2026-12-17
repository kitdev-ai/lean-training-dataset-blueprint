-- PS-001 distractor (expected to fail): Nat.succ_pos proves 0 < n.succ, not 0 < n.
import Mathlib.Tactic
example (n : ℕ) (h : n ≠ 0) : 0 < n := Nat.succ_pos n
