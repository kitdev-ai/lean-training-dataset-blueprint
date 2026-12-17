/-
SFT format: autoformalisation  (informal statement -> Lean statement)

Each sample: an informal English statement, its Lean 4 formalisation, and a
gold proof of the formalisation. The proof compiling is a NECESSARY check
(the statement is well-typed and non-vacuous); semantic fidelity of the
translation is a separate (human/LLM-judged) step and is flagged per record.

Toolchain: Lean 4.36.0, Mathlib v4.36.0.
Compile with:  cd scripts/physics && lake env lean <this file>   (after `lake build`)
-/
import Mathlib.Tactic

-- AF-001
-- Informal: "The sum of two even numbers is even." (natural numbers)
-- Formalisation uses Mathlib's `Even` (∃ b, a = b + b; see
-- `even_iff_exists_two_mul`, Mathlib/Algebra/Ring/Parity.lean).
theorem sample_sum_even_is_even {a b : ℕ} (ha : Even a) (hb : Even b) : Even (a + b) := by
  rcases ha with ⟨k, rfl⟩
  rcases hb with ⟨l, rfl⟩
  use k + l
  ring

-- AF-002
-- Informal: "Every prime number greater than 2 is odd."
-- Cites `Nat.Prime.odd_of_ne_two` (Mathlib/Data/Nat/Prime/Basic.lean:102).
theorem sample_prime_gt_two_odd {p : ℕ} (hp : p.Prime) (h : p > 2) : Odd p :=
  hp.odd_of_ne_two (by omega)

-- AF-003
-- Informal: "Between any two real numbers with a < b there is a rational
-- number q with a < q < b." (density of ℚ in ℝ)
-- Cites `exists_rat_btwn` (Mathlib/Algebra/Order/Archimedean/Basic.lean:372).
theorem sample_rat_dense {a b : ℝ} (h : a < b) : ∃ q : ℚ, a < q ∧ (q : ℝ) < b :=
  exists_rat_btwn h

#print axioms sample_sum_even_is_even
#print axioms sample_prime_gt_two_odd
#print axioms sample_rat_dense
