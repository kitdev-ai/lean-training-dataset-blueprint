/-
SFT format: physics_specialisation — Maxwell/electromagnetism, sample 1.

Source: maxwell-lean (LOCAL project, commit 646f7b9, no LICENSE file found —
licence UNVERIFIED, see docs/sft_rl.md §8), file MaxwellLean/Maxwell1865.lean,
theorem `Maxwell1865.div_magneticInduction` ("no magnetic monopoles",
div B = 0, derived from Maxwell's 1865 equations (B)).

This file RESTATES the theorem with the same gold proof and recompiles it,
so the dataset sample is verified against the local MaxwellLean build.

Toolchain: Lean 4.36.0 (Mathlib v4.36.0).
Compile with:
  cd scripts/physics && lake env lean <this file>   (after `lake build`)
-/
import MaxwellLean.Maxwell1865

open Maxwell

-- PH-001. No magnetic monopoles: div (μH) = 0, i.e. div B = 0 where
-- B = (μα, μβ, μγ) is Maxwell's magnetic induction, from equations (B).
-- Gold proof (same two lines as the source): rewrite B = curl A (equations
-- (B) in vector form), then apply the vector identity div (curl A) = 0
-- (Maxwell.VectorCalculus.div_curl, valid for C² fields).
theorem sample_ph001_div_B_eq_zero (M : Maxwell.Maxwell1865) :
    Maxwell.div (Maxwell1865.B M) = 0 := by
  rw [Maxwell1865.B_eq_curl_A M]
  exact Maxwell.div_curl M.A_smooth

-- PH-001b. Faraday's law for a body at rest, restated from the same source:
-- curl E = -∂B/∂t, derived from equations (B) and (D) of the 1865 paper.
theorem sample_ph001b_faraday (M : Maxwell.Maxwell1865) (hrest : M.v = 0) :
    Maxwell.curl (Maxwell1865.E M) = -Maxwell.dtV (Maxwell1865.B M) :=
  Maxwell1865.faraday M hrest

#print axioms sample_ph001_div_B_eq_zero
#print axioms sample_ph001b_faraday
