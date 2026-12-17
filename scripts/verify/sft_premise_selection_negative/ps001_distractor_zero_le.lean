-- PS-001 distractor (expected to fail): Nat.zero_le proves 0 ≤ n, not 0 < n.
import Mathlib.Tactic
example (n : ℕ) (h : n ≠ 0) : 0 < n := Nat.zero_le n
