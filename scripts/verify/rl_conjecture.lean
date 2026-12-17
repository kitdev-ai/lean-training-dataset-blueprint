/-
RL task samples: conjecture generation + verifiable theorem proving.
Reward model: "Lean compiles the submission with no sorry" (binary), with
partial-credit variants discussed in docs/sft_rl.md §5.

All theorems below compile with no `sorry`. The sorry-detection mechanism the
verifier will use (`#print axioms` showing `sorryAx`) is demonstrated in
rl_verifier_sorry_demo.lean (a SEPARATE file that is EXPECTED to contain a
sorry; it is never part of the gold data).

Toolchain: Lean 4.36.0, Mathlib v4.36.0.
Compile with:  cd scripts/physics && lake env lean <this file>   (after `lake build`)
-/
import Mathlib.Tactic

-- RC-001. CONJECTURE, DISPROVABLE.
-- Conjecture: "n² + n + 41 is prime for every natural number n" (Euler's
-- polynomial). False: n = 40 gives 1681 = 41².
-- RL reward for a disproof submission = verifier accepts a Lean proof of the
-- negation (or an explicit counterexample whose non-primality is checked).
theorem rl_euler_poly_false : ¬ (∀ n : ℕ, Nat.Prime (n ^ 2 + n + 41)) := by
  intro h
  have h40 : Nat.Prime (40 ^ 2 + 40 + 41) := h 40
  have hcast : 40 ^ 2 + 40 + 41 = 1681 := by norm_num
  rw [hcast] at h40
  have hnp : ¬ Nat.Prime 1681 := by norm_num
  exact hnp h40

-- RC-002. CONJECTURE, PROVABLE.
-- Conjecture: "2 divides n² + n for every natural number n."
-- Gold proof: n² + n = n * (n + 1) and `Nat.two_dvd_mul_add_one`
-- (Mathlib/Algebra/Ring/Parity.lean:347).
theorem rl_n2pn_even (n : ℕ) : 2 ∣ n ^ 2 + n := by
  have h : n ^ 2 + n = n * (n + 1) := by ring
  rw [h]
  exact Nat.two_dvd_mul_add_one n

-- RC-003. CURRICULUM TRAP: the BOUNDED variant of RC-001 is TRUE and
-- provable (Euler's polynomial is prime for n < 40), while the unbounded
-- conjecture is false (RC-001). Rewarding "model claims provable" without
-- checking the quantifier would let a model pass the bounded version and
-- fail the unbounded one; the task family must keep the two separate and
-- the verifier must compile the exact statement submitted.
theorem rl_euler_poly_bounded (n : ℕ) (h : n < 40) : Nat.Prime (n ^ 2 + n + 41) := by
  interval_cases n <;> norm_num

#print axioms rl_euler_poly_false
#print axioms rl_n2pn_even
#print axioms rl_euler_poly_bounded
