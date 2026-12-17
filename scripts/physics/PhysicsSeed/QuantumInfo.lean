import QuantumInfo.Entropy.VonNeumann
import QuantumInfo.Entropy.DPI

/-!
# Physics seed set — quantum information: entropy and the data-processing inequality

Task family: `quantum-info`.

Source: Physlib's `QuantumInfo` library (commit 3a61c790, Apache-2.0), modules
`QuantumInfo/Entropy/{VonNeumann,DPI}.lean`. `MState d` is a density matrix (positive
semidefinite, trace one) on a finite-dimensional system `d`; `Sᵥₙ` is the von Neumann
entropy; `D̃_α(ρ‖σ)` is the sandwiched α-Rényi relative entropy; `CPTPMap d₁ d₂ ℂ` is a
physical (completely positive trace-preserving) map. The sandwiched Rényi data-processing
inequality is formalised following Frank–Lieb and Leditzky–Rouzé–Datta; the generalised
quantum Stein's lemma is in `QuantumInfo/ResourceTheory/SteinsLemma.lean` (see
`docs/physics.md`). All results are compiled with no `sorry`.
-/

noncomputable section

namespace PhysicsSeed

/-- **Seed phys-qi-01 (tier 2, restate `Sᵥₙ_nonneg`).** The von Neumann entropy of any
density matrix is non-negative: `S(ρ) ≥ 0`. -/
theorem seed_vn_entropy_nonneg {d : Type*} [Fintype d] [DecidableEq d] (ρ : MState d) :
    0 ≤ Sᵥₙ ρ :=
  Sᵥₙ_nonneg ρ

/-- **Seed phys-qi-02 (tier 2, restate `Sᵥₙ_le_log_d`).** The von Neumann entropy is bounded
above by the logarithm of the dimension: `S(ρ) ≤ log (dim d)`. -/
theorem seed_vn_entropy_le_log_dim {d : Type*} [Fintype d] [DecidableEq d] (ρ : MState d) :
    Sᵥₙ ρ ≤ Real.log (Finset.card Finset.univ (α := d)) :=
  Sᵥₙ_le_log_d ρ

/-- **Seed phys-qi-03 (tier 2, restate `Sᵥₙ_of_pure_zero`).** Pure states have zero von
Neumann entropy: `S(|ψ⟩⟨ψ|) = 0`. -/
theorem seed_vn_entropy_pure_zero {d : Type*} [Fintype d] [DecidableEq d] (ψ : Ket d) :
    Sᵥₙ (MState.pure ψ) = 0 :=
  Sᵥₙ_of_pure_zero ψ

/-- **Seed phys-qi-04 (tier 2, restate `Sᵥₙ_unit_zero`).** On a one-dimensional system the
unique state has zero entropy. -/
theorem seed_vn_entropy_unit_zero {d : Type*} [Fintype d] [DecidableEq d] [Unique d]
    (ρ : MState d) : Sᵥₙ ρ = 0 :=
  Sᵥₙ_unit_zero ρ

/-- **Seed phys-qi-05 (tier 3, restate `sandwichedRenyiEntropy_DPI`).** Data-processing
inequality for the sandwiched α-Rényi relative entropy: for `α ≥ 1`, any physical map `Φ`
and states `ρ, σ`, `D̃_α(Φρ ‖ Φσ) ≤ D̃_α(ρ ‖ σ)`. -/
theorem seed_sandwiched_renyi_DPI {d₁ d₂ : Type*} [Fintype d₁] [Fintype d₂]
    [DecidableEq d₁] [DecidableEq d₂] {α : ℝ} (hα : 1 ≤ α)
    (ρ σ : MState d₁) (Φ : CPTPMap d₁ d₂) :
    D̃_α(Φ ρ‖Φ σ) ≤ D̃_α(ρ‖σ) :=
  sandwichedRenyiEntropy_DPI hα ρ σ Φ

end PhysicsSeed