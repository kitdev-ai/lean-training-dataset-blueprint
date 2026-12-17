import Physlib.Units.Examples

/-!
# Physics seed set — dimensional analysis (Physlib Units)

Task family: `dimensional-analysis`.

Source: Physlib (commit 3a61c790, Apache-2.0), module `Physlib/Units/Examples.lean` on top
of the `Physlib/Units` library (dimensionful quantities via `WithDim`, unit choices via
`LTMCTUnitChoices`: Length, Time, Mass, Current, Temperature; `SI` and a primed copy).
`IsDimensionallyCorrect` says a quantity relation holds under every rescaling of units.
All results are compiled with no `sorry`.
-/

noncomputable section

namespace PhysicsSeed

/-- **Seed phys-da-01 (tier 2, restate `UnitExamples.energyMassWithDim'_isDimensionallyCorrect`).**
`E = m c²` is dimensionally correct (energy = mass × velocity²). -/
theorem seed_energyMass_dim :
    IsDimensionallyCorrect UnitExamples.EnergyMassWithDim' :=
  UnitExamples.energyMassWithDim'_isDimensionallyCorrect

/-- **Seed phys-da-02 (tier 2, restate `UnitExamples.newtonsSecondWithDim'_isDimensionallyCorrect`).**
`F = m a` (Newton's second law) is dimensionally correct. -/
theorem seed_newtonsSecond_dim :
    IsDimensionallyCorrect UnitExamples.NewtonsSecondWithDim' :=
  UnitExamples.newtonsSecondWithDim'_isDimensionallyCorrect

/-- **Seed phys-da-03 (tier 2, restate `UnitExamples.speedEq_isDimensionallyCorrect`).**
`s = d / t` (speed = distance / time) is dimensionally correct. -/
theorem seed_speedEq_dim :
    IsDimensionallyCorrect UnitExamples.SpeedEq :=
  UnitExamples.speedEq_isDimensionallyCorrect

/-- **Seed phys-da-04 (tier 2, restate
`UnitExamples.energyMassWithDimNot_not_isDimensionallyCorrect`).** `E = m c` (energy = mass ×
velocity, without the square) is *not* dimensionally correct. -/
theorem seed_E_mc_not_dim :
    ¬ IsDimensionallyCorrect UnitExamples.EnergyMassWithDimNot :=
  UnitExamples.energyMassWithDimNot_not_isDimensionallyCorrect

/-- **Seed phys-da-05 (tier 2, restate `UnitExamples.example1_energyMass`).** Concretely, in
SI units with the speed of light `c = 299792458 m/s`, `E = m c²` relates a mass of `2` to an
energy of `2 * 299792458²`. -/
theorem seed_energy_mass_SI :
    UnitExamples.EnergyMass ⟨2⟩ ⟨2 * 299792458 ^ 2⟩ LTMCTUnitChoices.SI :=
  UnitExamples.example1_energyMass

/-- **Seed phys-da-06 (tier 3, restate `UnitExamples.example2_energyMass`).** Dimensional
correctness is unit-system independent: the `E = m c²` relation proved in SI holds for the
same numbers rescaled into *any* unit choice `u`. -/
theorem seed_energy_mass_any_units (u : LTMCTUnitChoices) :
    UnitExamples.EnergyMass
      (UnitDependent.scaleUnit LTMCTUnitChoices.SI u ⟨2⟩)
      (UnitDependent.scaleUnit LTMCTUnitChoices.SI u ⟨2 * 299792458 ^ 2⟩) u :=
  UnitExamples.example2_energyMass u

end PhysicsSeed