# Statements in the physics seed library

Generated from `data/samples/physics.jsonl` (produced by `scripts/physics/make-samples.py`
from the Lean sources). Every `PhysicsSeed.*` theorem below is compiled by
`lake build` in `scripts/physics` with no `sorry` (checked by `scripts/ci/check_no_sorry.py`).
"restates" means the statement is the upstream lemma re-declared under a new name and
proved by applying it; "new proof" means the proof was written for this repository.
The exact Lean statement of each declaration is in the `lean_statement` field of its record.

**`PhysicsSeed/ClassicalMechanics.lean`** (10)

- `PhysicsSeed.seed_poissonBracket_antisymm` — restates `ClassicalMechanics.poissonBracket_antisymm` (Physlib)
- `PhysicsSeed.seed_poissonBracket_self` — restates `ClassicalMechanics.poissonBracket_self` (Physlib)
- `PhysicsSeed.seed_poissonBracket_add_left` — restates `ClassicalMechanics.poissonBracket_add_left` (Physlib)
- `PhysicsSeed.seed_poissonBracket_const_mul_left` — restates `ClassicalMechanics.poissonBracket_const_mul_left` (Physlib)
- `PhysicsSeed.seed_poissonBracket_mul_left` — restates `ClassicalMechanics.poissonBracket_mul_left` (Physlib)
- `PhysicsSeed.seed_poissonBracket_position_momentum` — restates `ClassicalMechanics.poissonBracket_position_momentum` (Physlib)
- `PhysicsSeed.seed_poissonBracket_position_position` — restates `ClassicalMechanics.poissonBracket_position_position` (Physlib)
- `PhysicsSeed.seed_poissonBracket_momentum_momentum` — restates `ClassicalMechanics.poissonBracket_momentum_momentum` (Physlib)
- `PhysicsSeed.seed_deriv_comp_eq_poissonBracket` — restates `ClassicalMechanics.deriv_comp_eq_poissonBracket` (Physlib)
- `PhysicsSeed.seed_hamiltons_equations_varGradient` — restates `ClassicalMechanics.hamiltons_equations_varGradient` (Physlib)

**`PhysicsSeed/DimensionalAnalysis.lean`** (6)

- `PhysicsSeed.seed_energyMass_dim` — restates `UnitExamples.energyMassWithDim'_isDimensionallyCorrect` (Physlib)
- `PhysicsSeed.seed_newtonsSecond_dim` — restates `UnitExamples.newtonsSecondWithDim'_isDimensionallyCorrect` (Physlib)
- `PhysicsSeed.seed_speedEq_dim` — restates `UnitExamples.speedEq_isDimensionallyCorrect` (Physlib)
- `PhysicsSeed.seed_E_mc_not_dim` — restates `UnitExamples.energyMassWithDimNot_not_isDimensionallyCorrect` (Physlib)
- `PhysicsSeed.seed_energy_mass_SI` — restates `UnitExamples.example1_energyMass` (Physlib)
- `PhysicsSeed.seed_energy_mass_any_units` — restates `UnitExamples.example2_energyMass` (Physlib)

**`PhysicsSeed/MaxwellElectromagnetism.lean`** (36)

- `PhysicsSeed.seed_B_eq_curl_A` — restates `Maxwell1865.B_eq_curl_A` (MaxwellLean)
- `PhysicsSeed.seed_div_magneticInduction` — restates `Maxwell1865.div_magneticInduction` (MaxwellLean)
- `PhysicsSeed.seed_E_eq` — restates `Maxwell1865.E_eq` (MaxwellLean)
- `PhysicsSeed.seed_faraday` — restates `Maxwell1865.faraday` (MaxwellLean)
- `PhysicsSeed.seed_faraday_moving` — restates `Maxwell1865.faraday_moving` (MaxwellLean)
- `PhysicsSeed.seed_faraday_components` — restates `Maxwell1865.faraday_components` (MaxwellLean)
- `PhysicsSeed.seed_eqA_vec` — restates `MaxwellAF.eqA_vec` (MaxwellLean)
- `PhysicsSeed.seed_ampere_maxwell` — restates `MaxwellAF.ampere_maxwell` (MaxwellLean)
- `PhysicsSeed.seed_eqE_vec` — restates `MaxwellAF.eqE_vec` (MaxwellLean)
- `PhysicsSeed.seed_eqF_vec` — restates `MaxwellAF.eqF_vec` (MaxwellLean)
- `PhysicsSeed.seed_eqG_vec` — restates `Maxwell1865Full.eqG_vec` (MaxwellLean)
- `PhysicsSeed.seed_eqG` — restates `Maxwell1873.eqG'_vec` (MaxwellLean)
- `PhysicsSeed.seed_charge_frozen` — restates `Maxwell1865Full.charge_frozen` (MaxwellLean)
- `PhysicsSeed.seed_continuity` — restates `Maxwell1873.continuity` (MaxwellLean)
- `PhysicsSeed.seed_eqH` — restates `Maxwell1873.eqH` (MaxwellLean)
- `PhysicsSeed.seed_sign_dichotomy` — restates `Maxwell.sign_dichotomy` (MaxwellLean)
- `PhysicsSeed.seed_card_consistent` — restates `Maxwell.card_consistent` (MaxwellLean)
- `PhysicsSeed.seed_signs1865_inconsistent` — restates `Maxwell.signs1865_inconsistent` (MaxwellLean)
- `PhysicsSeed.seed_signs1873_consistent` — restates `Maxwell.signs1873_consistent` (MaxwellLean)
- `PhysicsSeed.seed_poynting` — restates `MaxwellAF.poynting` (MaxwellLean)
- `PhysicsSeed.seed_poynting_joule` — restates `MaxwellAF.poynting_joule` (MaxwellLean)
- `PhysicsSeed.seed_wave_H` — restates `MaxwellAF.wave_H` (MaxwellLean)
- `PhysicsSeed.seed_wave_speed` — new proof
- `PhysicsSeed.seed_energy_density_nonneg` — new proof
- `PhysicsSeed.seed_curl_gauge` — restates `Maxwell.curl_gauge` (MaxwellLean)
- `PhysicsSeed.seed_emf_gauge_vector_only` — restates `Maxwell.emf_gauge_vector_only` (MaxwellLean)
- `PhysicsSeed.seed_emf_gauge_invariant` — restates `Maxwell.emf_gauge_invariant` (MaxwellLean)
- `PhysicsSeed.seed_gauge_fields` — restates `Maxwell1873.gauge_fields` (MaxwellLean)
- `PhysicsSeed.seed_heaviside` — restates `Maxwell1873.heaviside` (MaxwellLean)
- `PhysicsSeed.seed_potentials_unique_mod_gauge` — restates `Maxwell1873.potentials_unique_mod_gauge` (MaxwellLean)
- `PhysicsSeed.seed_box_C_eq_zero_of_continuity` — restates `Maxwell.box_C_eq_zero_of_continuity` (MaxwellLean)
- `PhysicsSeed.seed_lorenzScalar_eq_zero` — restates `Maxwell.lorenzScalar_eq_zero` (MaxwellLean)
- `PhysicsSeed.seed_lorenzScalar_stays_zero` — restates `Maxwell.lorenzScalar_stays_zero` (MaxwellLean)
- `PhysicsSeed.seed_scalarEnergy_indefinite` — restates `Maxwell.scalarEnergy_indefinite` (MaxwellLean)
- `PhysicsSeed.seed_vacuum_witness` — restates `MaxwellLean.Examples` (MaxwellLean)
- `PhysicsSeed.seed_vacuum_gauss` — new proof

**`PhysicsSeed/PhyslibElectromagnetism.lean`** (4)

- `PhysicsSeed.seed_gaussLawElectric` — restates `Electromagnetism.ThreeDimension.gaussLawElectric` (Physlib)
- `PhysicsSeed.seed_gaussLawMagnetic` — restates `Electromagnetism.ThreeDimension.gaussLawMagnetic` (Physlib)
- `PhysicsSeed.seed_ampereLaw` — restates `Electromagnetism.ThreeDimension.ampereLaw` (Physlib)
- `PhysicsSeed.seed_faradayLaw` — restates `Electromagnetism.ThreeDimension.faradayLaw` (Physlib)

**`PhysicsSeed/PhyslibSpace.lean`** (17)

- `PhysicsSeed.seed_space_div_zero` — restates `Space.div_zero` (Physlib)
- `PhysicsSeed.seed_space_div_const` — restates `Space.div_const` (Physlib)
- `PhysicsSeed.seed_space_div_add` — restates `Space.div_add` (Physlib)
- `PhysicsSeed.seed_space_div_smul` — restates `Space.div_smul` (Physlib)
- `PhysicsSeed.seed_space_grad_zero` — restates `Space.grad_zero` (Physlib)
- `PhysicsSeed.seed_space_grad_const` — restates `Space.grad_const` (Physlib)
- `PhysicsSeed.seed_space_grad_add` — restates `Space.grad_add` (Physlib)
- `PhysicsSeed.seed_space_curl_zero` — restates `Space.curl_zero` (Physlib)
- `PhysicsSeed.seed_space_curl_const` — restates `Space.curl_const` (Physlib)
- `PhysicsSeed.seed_space_curl_add` — restates `Space.curl_add` (Physlib)
- `PhysicsSeed.seed_space_curl_smul` — restates `Space.curl_smul` (Physlib)
- `PhysicsSeed.seed_space_div_of_curl_eq_zero` — restates `Space.div_of_curl_eq_zero` (Physlib)
- `PhysicsSeed.seed_space_curl_of_grad_eq_zero` — restates `Space.curl_of_grad_eq_zero` (Physlib)
- `PhysicsSeed.seed_space_curl_of_curl` — restates `Space.curl_of_curl` (Physlib)
- `PhysicsSeed.seed_space_div_cross` — restates `Space.div_cross` (Physlib)
- `PhysicsSeed.seed_space_exists_curl_of_div_zero` — restates `Space.exists_curl_of_div_zero` (Physlib)
- `PhysicsSeed.seed_space_exists_grad_of_curl_zero` — restates `Space.exists_grad_of_curl_zero` (Physlib)

**`PhysicsSeed/QuantumInfo.lean`** (5)

- `PhysicsSeed.seed_vn_entropy_nonneg` — restates `Sᵥₙ_nonneg` (Physlib)
- `PhysicsSeed.seed_vn_entropy_le_log_dim` — restates `Sᵥₙ_le_log_d` (Physlib)
- `PhysicsSeed.seed_vn_entropy_pure_zero` — restates `Sᵥₙ_of_pure_zero` (Physlib)
- `PhysicsSeed.seed_vn_entropy_unit_zero` — restates `Sᵥₙ_unit_zero` (Physlib)
- `PhysicsSeed.seed_sandwiched_renyi_DPI` — restates `sandwichedRenyiEntropy_DPI` (Physlib)

**`PhysicsSeed/VectorCalculus.lean`** (23)

- `PhysicsSeed.seed_curl_zero` — new proof
- `PhysicsSeed.seed_div_zero` — new proof
- `PhysicsSeed.seed_dtV_zero` — new proof
- `PhysicsSeed.seed_cross_self` — new proof
- `PhysicsSeed.seed_dot_self_nonneg` — new proof
- `PhysicsSeed.seed_grad_const` — new proof
- `PhysicsSeed.seed_pd_mul_dt` — restates `Maxwell.pd_mul` (MaxwellLean)
- `PhysicsSeed.seed_div_add` — restates `Maxwell.div_add` (MaxwellLean)
- `PhysicsSeed.seed_div_smul` — restates `Maxwell.div_smul` (MaxwellLean)
- `PhysicsSeed.seed_curl_add` — restates `Maxwell.curl_add` (MaxwellLean)
- `PhysicsSeed.seed_curl_smul` — restates `Maxwell.curl_smul` (MaxwellLean)
- `PhysicsSeed.seed_curl_sub` — restates `Maxwell.curl_sub` (MaxwellLean)
- `PhysicsSeed.seed_dtV_add` — restates `Maxwell.dtV_add` (MaxwellLean)
- `PhysicsSeed.seed_dtV_smul` — restates `Maxwell.dtV_smul` (MaxwellLean)
- `PhysicsSeed.seed_dtV_grad` — restates `Maxwell.dtV_grad` (MaxwellLean)
- `PhysicsSeed.seed_grad_sub` — restates `Maxwell.grad_sub` (MaxwellLean)
- `PhysicsSeed.seed_div_curl` — restates `Maxwell.div_curl` (MaxwellLean)
- `PhysicsSeed.seed_curl_grad` — restates `Maxwell.curl_grad` (MaxwellLean)
- `PhysicsSeed.seed_curl_dtV` — restates `Maxwell.curl_dtV` (MaxwellLean)
- `PhysicsSeed.seed_div_dtV` — restates `Maxwell.div_dtV` (MaxwellLean)
- `PhysicsSeed.seed_div_cross` — restates `Maxwell.div_cross` (MaxwellLean)
- `PhysicsSeed.seed_dt_dot_self` — restates `Maxwell.dt_dot_self` (MaxwellLean)
- `PhysicsSeed.seed_curl_curl` — restates `Maxwell.curl_curl` (MaxwellLean)

**Conjectures (`sorry`, NOT training data)**

- `PhysicsConjectures.poissonBracket_jacobi`
- `PhysicsConjectures.spacetime_poincare_div`
- `PhysicsConjectures.spacetime_poincare_curl`
- `PhysicsConjectures.potentials_unique_mod_gauge_unconditional`
- `PhysicsConjectures.delta54_bfb_conjecture`
- `PhysicsConjectures.a4_bfb_conjecture`
