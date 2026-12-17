/-
SFT format: premise_selection  (proof state -> relevant lemmas)

This file contains the GOLD proofs (each compiles). The distractor
("negative") applications live in sft_premise_selection_negative/*.lean and
are expected to FAIL; scripts/verify/verify.sh captures their error messages
as evidence that the distractors are genuinely inapplicable.

Toolchain: Lean 4.36.0, Mathlib v4.36.0.
Compile with:  cd scripts/physics && lake env lean <this file>   (after `lake build`)
-/
import Mathlib.Tactic

-- PS-001. State: n : ℕ, h : n ≠ 0 ⊢ 0 < n.
-- Ground truth: Nat.pos_iff_ne_zero (used in the .mpr direction).
-- Distractors (verified inapplicable): Nat.succ_pos, Nat.zero_le.
example (n : ℕ) (h : n ≠ 0) : 0 < n := Nat.pos_iff_ne_zero.mpr h

-- PS-002. State: a b : ℝ, h : a ≤ b ⊢ a - b ≤ 0.
-- Ground truth: sub_nonpos_of_le (Mathlib/Algebra/Order/Group/Unbundled/Basic.lean:489,
-- alias of `sub_nonpos`).
-- Distractor (verified inapplicable): sub_nonneg (wrong direction).
example (a b : ℝ) (h : a ≤ b) : a - b ≤ 0 := sub_nonpos_of_le h

-- PS-003. State: a b : ℝ, ha : 0 < a, hb : 0 < b ⊢ 0 < a * b.
-- Ground truth: mul_pos.
-- Distractors (verified inapplicable): add_pos, pow_pos.
example (a b : ℝ) (ha : 0 < a) (hb : 0 < b) : 0 < a * b := mul_pos ha hb

-- PS-004. State: a b c : ℕ, h : a ∣ b, h₂ : b ∣ c ⊢ a ∣ c.
-- Ground truth: dvd_trans (Mathlib/Algebra/Divisibility/Basic.lean:71).
-- Distractors (verified inapplicable): dvd_mul_right, dvd_rfl.
example (a b c : ℕ) (h : a ∣ b) (h₂ : b ∣ c) : a ∣ c := dvd_trans h h₂
