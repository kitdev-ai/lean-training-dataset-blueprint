/-
SFT format: physics_specialisation — Maxwell/electromagnetism, sample 2.

Source: Physlib (https://github.com/leanprover-community/physlib, commit 3a61c790,
version v4.36.0-183-g3a61c790, licence Apache-2.0 — verified in file headers
and repo LICENSE), file Physlib/Electromagnetism/Vacuum/HarmonicWave.lean,
lemma `harmonicWaveX_isExtrema` (a monochromatic harmonic wave in vacuum
satisfies Maxwell's equations in free space; general dimension d).

This file RESTATES the lemma with the identical proof and recompiles it
against the local Physlib build, so the dataset sample is verified.

Toolchain: Lean 4.36.0 (Mathlib v4.36.0, Physlib @ 3a61c790).
Compile with:
  cd scripts/physics && lake env lean <this file>   (after `lake build`)
NOTE: this import is heavy; expect a longer compile and higher RAM use than
the Mathlib-only samples. Run it alone (one Lean process at a time).
-/
import Physlib.Electromagnetism.Vacuum.HarmonicWave
import Mathlib.Tactic

namespace Electromagnetism.ElectromagneticPotential

open Space Module
open Time
open ClassicalMechanics
open Matrix
open Real
open InnerProductSpace

-- PH-002. The harmonic wave in vacuum is an extremal solution of Maxwell's
-- equations (Gauss + Ampère–Maxwell, magnetic-field matrix form), dimension d.
-- Restated from Physlib/Electromagnetism/Vacuum/HarmonicWave.lean:446
-- (full name `Electromagnetism.ElectromagneticPotential.harmonicWaveX_isExtrema`,
-- verified with `#check @...`); proof copied verbatim from the source.
lemma sample_ph002_harmonicWaveX_isExtrema {d : ℕ} (𝓕 : FreeSpace) (k : ℝ) (hk : k ≠ 0)
    (E₀ : Fin d → ℝ) (φ : Fin d → ℝ) :
    IsExtrema 𝓕 (harmonicWaveX 𝓕 k E₀ φ) 0 := by
  rw [isExtrema_iff_gauss_ampere_magneticFieldMatrix]
  intro t x
  apply And.intro
  /- Gauss's law -/
  · simp
    rw [harmonicWaveX_div_electricField_eq_zero 𝓕 k hk E₀ φ t x]
  /- Ampère's law -/
  · intro i
    rw [Fin.sum_univ_succ]
    conv_rhs =>
      enter [1, 2, 2, i]
      rw [harmonicWaveX_magneticFieldMatrix_space_deriv_succ _ _ hk]
    simp
    rcases Fin.eq_zero_or_eq_succ i with rfl | ⟨i, rfl⟩
    · simp
      rw [← Time.deriv_euclid]
      conv_lhs =>
        enter [1, t]
        rw [harmonicWaveX_electricField_zero 𝓕 k E₀]
      simp only [Time.deriv_const]
      exact electricField_differentiable_time (harmonicWaveX_contDiff 2 𝓕 k E₀ φ) x
    rw [harmonicWaveX_magneticFieldMatrix_zero_succ_space_deriv_zero _ k hk]
    rw [← Time.deriv_euclid]
    rw [harmonicWaveX_electricField_succ_time_deriv _ _ hk]
    field_simp
    simp [𝓕.c_sq]
    field_simp
    tauto
    exact electricField_differentiable_time (harmonicWaveX_contDiff 2 𝓕 k E₀ φ) x
  · apply harmonicWaveX_contDiff
  · change ContDiff ℝ _ (fun _ => 0)
    fun_prop

end Electromagnetism.ElectromagneticPotential
