import Physlib.Electromagnetism.ThreeDimension.MaxwellEquations

/-!
# Physics seed set — Maxwell's equations in three dimensions (Physlib)

Task family: `maxwell-1865-vs-modern` (modern covariant-derived formulation).

Source: Physlib (commit 3a61c790, Apache-2.0), module
`Physlib/Electromagnetism/ThreeDimension/MaxwellEquations.lean`. The four differential
equations are derived from the covariant extremality condition `IsExtrema` (Gauss and
Ampère) and from the potential definitions (the two homogeneous equations). All results
are compiled with no `sorry`.

Notation: `𝓕 : FreeSpace` carries the permittivity `ε₀` and permeability `μ₀`;
`V : ElectromagneticPotential 3` is the electromagnetic potential, `J₄` the Lorentz
current density; `Time`, `Space` are Physlib's time and 3-dimensional space;
`∇ ⬝`/`∇ ⨯` are `Space.div`/`Space.curl`; `∂ₜ` is `Time.deriv`.
-/

noncomputable section

namespace PhysicsSeed

open scoped Space ContDiff

/-- **Seed phys-em3d-01 (tier 2, restate `Electromagnetism.ThreeDimension.gaussLawElectric`).**
Gauss's law for the electric field, derived from the covariant extremality condition:
`∇ · E = ρ / ε₀` pointwise, for smooth potentials and currents. -/
theorem seed_gaussLawElectric {𝓕 : Electromagnetism.FreeSpace}
    (V : Electromagnetism.ElectromagneticPotential 3)
    (J₄ : Electromagnetism.LorentzCurrentDensity 3) (t : Time) (x : Space)
    (h : Electromagnetism.ElectromagneticPotential.IsExtrema 𝓕 V J₄)
    (hV : ContDiff ℝ ∞ V) (hJ : ContDiff ℝ ∞ J₄) :
    (∇ ⬝ Electromagnetism.ElectromagneticPotential.electricField 𝓕.c V t) x =
      Electromagnetism.LorentzCurrentDensity.chargeDensity 𝓕.c J₄ t x / 𝓕.ε₀ :=
  Electromagnetism.ThreeDimension.gaussLawElectric (𝓕 := 𝓕) V J₄ t x h hV hJ

/-- **Seed phys-em3d-02 (tier 2, restate `Electromagnetism.ThreeDimension.gaussLawMagnetic`).**
Gauss's law for the magnetic field: `∇ · B = 0` (no magnetic monopoles), for smooth
potentials. -/
theorem seed_gaussLawMagnetic {𝓕 : Electromagnetism.FreeSpace}
    (V : Electromagnetism.ElectromagneticPotential 3) (t : Time) (x : Space)
    (hV : ContDiff ℝ ∞ V) :
    (∇ ⬝ Electromagnetism.ElectromagneticPotential.magneticField 𝓕.c V t) x = 0 :=
  Electromagnetism.ThreeDimension.gaussLawMagnetic (𝓕 := 𝓕) V t x hV

/-- **Seed phys-em3d-03 (tier 2, restate `Electromagnetism.ThreeDimension.ampereLaw`).**
Ampère's law with the displacement-current term:
`∇ × B = μ₀ J + μ₀ ε₀ ∂E/∂t` pointwise. -/
theorem seed_ampereLaw {𝓕 : Electromagnetism.FreeSpace}
    (V : Electromagnetism.ElectromagneticPotential 3)
    (J₄ : Electromagnetism.LorentzCurrentDensity 3) (t : Time) (x : Space)
    (h : Electromagnetism.ElectromagneticPotential.IsExtrema 𝓕 V J₄)
    (hV : ContDiff ℝ ∞ V) (hJ : ContDiff ℝ ∞ J₄) :
    (∇ ⨯ Electromagnetism.ElectromagneticPotential.magneticField 𝓕.c V t) x =
      𝓕.μ₀ • Electromagnetism.LorentzCurrentDensity.currentDensity 𝓕.c J₄ t x +
        𝓕.μ₀ • 𝓕.ε₀ • Time.deriv
          (fun t => Electromagnetism.ElectromagneticPotential.electricField 𝓕.c V t x) t :=
  Electromagnetism.ThreeDimension.ampereLaw (𝓕 := 𝓕) V J₄ t x h hV hJ

/-- **Seed phys-em3d-04 (tier 2, restate `Electromagnetism.ThreeDimension.faradayLaw`).**
Faraday's law: `∇ × E = −∂B/∂t` pointwise, for smooth potentials. -/
theorem seed_faradayLaw {𝓕 : Electromagnetism.FreeSpace}
    (V : Electromagnetism.ElectromagneticPotential 3) (t : Time) (x : Space)
    (hV : ContDiff ℝ ∞ V) :
    (∇ ⨯ Electromagnetism.ElectromagneticPotential.electricField 𝓕.c V t) x =
      -Time.deriv
        (fun t => Electromagnetism.ElectromagneticPotential.magneticField 𝓕.c V t x) t :=
  Electromagnetism.ThreeDimension.faradayLaw (𝓕 := 𝓕) V t x hV

end PhysicsSeed