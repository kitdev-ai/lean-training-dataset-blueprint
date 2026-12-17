/-
Verifier mechanism demo (NOT dataset data): sorry detection.

The RL verifier's binary reward is "compiles AND no sorry". Lean's own
`#print axioms` exposes `sorryAx` for any declaration proved with `sorry`.
This file is EXPECTED to compile with warnings and its output is inspected:
  * rl_sorry_demo       -> axiom list must CONTAIN `sorryAx`
  * rl_no_sorry_example -> axiom list must NOT contain `sorryAx`

Run with:
  cd scripts/physics && lake env lean <this file>   (after `lake build`)
-/
import Mathlib.Tactic

theorem rl_sorry_demo (n : ℕ) : 2 ∣ n ^ 2 + n := by
  sorry

theorem rl_no_sorry_example (n : ℕ) : 2 ∣ n ^ 2 + n := by
  have h : n ^ 2 + n = n * (n + 1) := by ring
  rw [h]
  exact Nat.two_dvd_mul_add_one n

#print axioms rl_sorry_demo
#print axioms rl_no_sorry_example
