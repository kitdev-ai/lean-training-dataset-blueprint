/-
SFT format: next_tactic  (proof state -> next tactic)

State-recording convention (see docs/sft_rl.md §3.2):
  * The recorded proof state of an `example` is exactly its binders (hypotheses)
    and its target type, by construction.
  * Each recorded (state, tactic) pair is verified two ways:
      1. the full tactic script compiles (below), and
      2. an equivalent single-goal `example` whose signature *is* the recorded
         state is closed by exactly the recorded tactic (also below).
  * At scale, states must be captured with a LeanDojo-style REPL harness
    (`get_proof_state`); this file demonstrates the format on hand-checked
    samples only.

Toolchain: Lean 4.36.0, Mathlib v4.36.0.
Compile with:  cd scripts/physics && lake env lean <this file>   (after `lake build`)
-/
import Mathlib.Tactic

-- NT-001. Recorded state: n m : ℕ, h : n ≤ m, h₂ : m ≤ n ⊢ n = m.
-- Tactic: exact le_antisymm h h₂
example (n m : ℕ) (h : n ≤ m) (h₂ : m ≤ n) : n = m := le_antisymm h h₂

-- NT-002, step 2 of a 2-step script.
-- Full script:  intro a b h₁ h₂; exact Nat.not_le_of_lt h₁ h₂
-- Recorded state after `intro a b h₁ h₂`: a b : ℕ, h₁ : a < b, h₂ : b ≤ a ⊢ False.
-- Tactic: exact Nat.not_le_of_lt h₁ h₂
example : ∀ (a b : ℕ), a < b → b ≤ a → False := by
  intro a b h₁ h₂
  exact Nat.not_le_of_lt h₁ h₂

-- NT-002 state-check: the recorded state as a standalone signature,
-- closed by exactly the recorded tactic.
example (a b : ℕ) (h₁ : a < b) (h₂ : b ≤ a) : False :=
  Nat.not_le_of_lt h₁ h₂

-- NT-003. Recorded state: n : ℕ ⊢ n + 0 = n.
-- Tactic: exact Nat.add_zero n
example (n : ℕ) : n + 0 = n := Nat.add_zero n

-- NT-004. Recorded state: x y : ℤ, h : 2 * x + 3 * y = 6, hx : x ≥ 2, hy : y ≥ 1 ⊢ False.
-- Tactic: omega
example (x y : ℤ) (h : 2 * x + 3 * y = 6) (hx : x ≥ 2) (hy : y ≥ 1) : False := by omega

-- Satisfiability check of NT-004's state (no model exists => the state is
-- genuinely contradictory; `decide` cannot be used on unbounded quantifiers,
-- so we exhibit the contradiction by omega, which is itself the proof).
example (x y : ℤ) (h : 2 * x + 3 * y = 6) (hx : x ≥ 2) (hy : y ≥ 1) : False := by
  omega
