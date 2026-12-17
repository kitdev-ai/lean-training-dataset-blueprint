/-
SFT format: theorem_proving  (statement -> full proof)
Lane: sft_rl.  Every `theorem` below is a dataset gold sample; the file must
compile with no errors and no `sorry`.

Toolchain: Lean 4.36.0, Mathlib v4.36.0 (rev fc4f59e577feb1a4956671bc04ac18aaaf8cd842).
Compile with:  cd scripts/physics && lake env lean <this file>   (after `lake build`)
-/
import Mathlib.Tactic

-- TP-001: the square of an odd number is odd.
-- `Odd n` in Mathlib is `∃ k, n = 2 * k + 1` (Mathlib/Algebra/Ring/Parity.lean:100).
theorem sample_odd_sq_odd {n : ℕ} (h : Odd n) : Odd (n ^ 2) := by
  rcases h with ⟨k, rfl⟩
  use 2 * k ^ 2 + 2 * k
  ring

-- TP-002: if 2 ∣ n then 4 ∣ n².
theorem sample_two_dvd_square {n : ℕ} (h : 2 ∣ n) : 4 ∣ n ^ 2 := by
  rcases h with ⟨k, rfl⟩
  use k ^ 2
  ring

-- TP-003: restatement of a Mathlib theorem (premise-selection/TP source material).
-- Cites `Nat.Prime.dvd_mul` (Mathlib/Data/Nat/Prime/Defs.lean, alias referenced at line 428).
theorem sample_prime_dvd_mul {p m n : ℕ} (hp : p.Prime) :
    p ∣ m * n ↔ p ∣ m ∨ p ∣ n :=
  Nat.Prime.dvd_mul hp

-- TP-004: n < n² for n > 2, via an explicit calc chain.
theorem sample_nat_lt_sq {n : ℕ} (h : 2 < n) : n < n ^ 2 := by
  have h1 : 1 < n := by omega
  have h2 : 0 < n := by omega
  calc
    n = n * 1 := (Nat.mul_one n).symm
    _ < n * n := Nat.mul_lt_mul_of_pos_left h1 h2
    _ = n ^ 2 := by ring

#print axioms sample_odd_sq_odd
#print axioms sample_two_dvd_square
#print axioms sample_prime_dvd_mul
#print axioms sample_nat_lt_sq
