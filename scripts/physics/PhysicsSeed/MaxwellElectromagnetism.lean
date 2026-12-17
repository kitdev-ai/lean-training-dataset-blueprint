import PhysicsSeed.VectorCalculus

/-!
# Physics seed set — Maxwell's equations, 1865 vs the corrected (1873-sign) system

Task families: `maxwell-1865-vs-modern`, `charge-conservation`, `poynting-energy`,
`wave-equations`, `gauge-theory`, `scalar-field-no-go`.

Source: `MaxwellLean` (commit 646f7b9, this team's formalisation of J. C. Maxwell,
*A Dynamical Theory of the Electromagnetic Field* (1865), Part III, built on Physlib
3a61c790 / Mathlib v4.36.0). All results here are compiled with no `sorry`; `#print axioms`
on the underlying theorems reports only `propext`, `Classical.choice`, `Quot.sound`
(as claimed in the MaxwellLean README). Results marked "new" are short corollaries
written for this seed set.

Maxwell's letters: `F, G, H` electromagnetic momentum (modern `A`); `α, β, γ` magnetic
force (`H`); `μα, μβ, μγ` magnetic induction (`B = μH`); `P, Q, R` electromotive force
(`E`); `Ψ` electric potential; `k` electric elasticity, `ρ` specific resistance,
`e` free electricity (charge density), `(p, q, r)` conduction current, `(f, g, h)`
electric displacement, `(p', q', r')` total current.
-/

noncomputable section

namespace PhysicsSeed

open Maxwell Real
open scoped ContDiff

/-! ## Tier 2 — the equations themselves and immediate consequences -/

/-- **Seed phys-em-01 (tier 2, restate `Maxwell1865.B_eq_curl_A`).** Maxwell's equations (B)
in vector form: the magnetic induction is the curl of the electromagnetic momentum,
`B = ∇ × A`. -/
theorem seed_B_eq_curl_A (M : Maxwell1865) : M.B = curl M.A :=
  M.B_eq_curl_A

/-- **Seed phys-em-02 (tier 2, restate `Maxwell1865.div_magneticInduction`).** No magnetic
monopoles: `div B = 0`, i.e. `∂(μα)/∂x + ∂(μβ)/∂y + ∂(μγ)/∂z = 0`, derived from (B). -/
theorem seed_div_magneticInduction (M : Maxwell1865) : div M.B = 0 :=
  M.div_magneticInduction

/-- **Seed phys-em-03 (tier 2, restate `Maxwell1865.E_eq`).** Maxwell's equations (D) in
vector form: `E = v × B − ∂A/∂t − ∇Ψ` for a conductor moving with velocity `v`. -/
theorem seed_E_eq (M : Maxwell1865) : M.E = cross M.v M.B - dtV M.A - grad M.Ψ :=
  M.E_eq

/-- **Seed phys-em-04 (tier 2, restate `Maxwell1865.faraday`).** Faraday's law for a body at
rest, derived from (B) and (D): `curl E = −∂B/∂t`. -/
theorem seed_faraday (M : Maxwell1865) (hrest : M.v = 0) : curl M.E = -dtV M.B :=
  M.faraday hrest

/-- **Seed phys-em-05 (tier 2, restate `Maxwell1865.faraday_moving`).** Faraday's law for a
moving conductor: `curl E = curl (v × B) − ∂B/∂t`. -/
theorem seed_faraday_moving (M : Maxwell1865) (hv : M.v.ContDiff 1) :
    curl M.E = curl (cross M.v M.B) - dtV M.B :=
  M.faraday_moving hv

/-- **Seed phys-em-06 (tier 2, restate `Maxwell1865.faraday_components`).** Faraday's law in
Maxwell's component form (body at rest): `dR/dy − dQ/dz = −d(μα)/dt` and cyclic. -/
theorem seed_faraday_components (M : Maxwell1865) (hrest : M.v = 0) :
    dy M.R - dz M.Q = -dt (M.μ • M.α) ∧
    dz M.P - dx M.R = -dt (M.μ • M.β) ∧
    dx M.Q - dy M.P = -dt (M.μ • M.γ) :=
  M.faraday_components hrest

/-- **Seed phys-em-07 (tier 2, restate `MaxwellAF.eqA_vec`).** Equation (A) in vector form:
the total current is the conduction current plus the displacement current,
`J_tot = J + ∂D/∂t`. -/
theorem seed_eqA_vec (M : MaxwellAF) : M.Jtot = M.J + dtV M.D :=
  M.eqA_vec

/-- **Seed phys-em-08 (tier 2, restate `MaxwellAF.ampere_maxwell`).** Ampère–Maxwell law
(equations (A)+(C)): `curl H = 4π (J + ∂D/∂t)`. -/
theorem seed_ampere_maxwell (M : MaxwellAF) : curl M.Hv = (4 * π) • (M.J + dtV M.D) :=
  M.ampere_maxwell

/-- **Seed phys-em-09 (tier 2, restate `MaxwellAF.eqE_vec`).** Equation (E), electric
elasticity: `E = k D`. -/
theorem seed_eqE_vec (M : MaxwellAF) : M.E = M.k • M.D :=
  M.eqE_vec

/-- **Seed phys-em-10 (tier 2, restate `MaxwellAF.eqF_vec`).** Equation (F), electric
resistance (as transcribed from the 1865 paper): `E = −ρ J`. -/
theorem seed_eqF_vec (M : MaxwellAF) : M.E = (-M.ρ) • M.J :=
  M.eqF_vec

/-- **Seed phys-em-11 (tier 2, restate `Maxwell1865Full.eqG_vec`).** Equation (G) as
transcribed (1865): `e + div D = 0`. -/
theorem seed_eqG_vec (M : Maxwell1865Full) : M.e + div M.D = 0 :=
  M.eqG_vec

/-- **Seed phys-em-12 (tier 2, restate `Maxwell1873.eqG'_vec`).** Equation (G) with the
corrected (1873) sign: `e = div D`. -/
theorem seed_eqG'_vec (M : Maxwell1873) : M.e = div M.D :=
  M.eqG'_vec

/-! ## Tier 3 — the charge sector: 1865 signs versus the 1873 sign -/

/-- **Seed phys-em-13 (tier 3, restate `Maxwell1865Full.charge_frozen`).** The 1865 signs
freeze the charge: equations (A), (C), (G), (H) as transcribed force `div J = 0` and
`∂e/∂t = 0` (no charge dynamics at all). -/
theorem seed_charge_frozen (M : Maxwell1865Full)
    (hH : M.Hv.ContDiff 2) (hD : M.D.ContDiff 2) (hJ : M.J.ContDiff 1) :
    div M.J = 0 ∧ dt M.e = 0 :=
  M.charge_frozen hH hD hJ

/-- **Seed phys-em-14 (tier 3, restate `Maxwell1873.continuity`).** With the corrected (1873)
sign `e = div D`, charge continuity is a theorem: `∂e/∂t + div J = 0`. -/
theorem seed_continuity (M : Maxwell1873)
    (hH : M.Hv.ContDiff 2) (hD : M.D.ContDiff 2) (hJ : M.J.ContDiff 1) :
    dt M.e + div M.J = 0 :=
  M.continuity hH hD hJ

/-- **Seed phys-em-15 (tier 3, restate `Maxwell1873.eqH`).** Continuity in Maxwell's
component form: `de/dt + dp/dx + dq/dy + dr/dz = 0`. -/
theorem seed_eqH (M : Maxwell1873)
    (hH : M.Hv.ContDiff 2) (hD : M.D.ContDiff 2) (hJ : M.J.ContDiff 1) (X : Spacetime) :
    dt M.e X + dx M.p X + dy M.q X + dz M.r X = 0 :=
  M.eqH hH hD hJ X

/-- **Seed phys-em-16 (tier 2, restate `Maxwell.sign_dichotomy`).** Sign dichotomy for the
charge sector: with signed (A), (C), (G), the signed continuity equation (H) follows exactly
when `σG = σA σH`; otherwise (A), (C), (G), (H) together freeze the charge. -/
theorem seed_sign_dichotomy (s : SignAssignment) {Hf D J Jtot : VectorField} {e : ScalarField}
    (hH : Hf.ContDiff 2) (hD : D.ContDiff 2) (hJ : J.ContDiff 1)
    (eqA : Jtot = J + sgn (s 0) • dtV D) (eqC : curl Hf = (sgn (s 1) * (4 * π)) • Jtot)
    (eqG : e = sgn (s 3) • div D) :
    (s.Consistent → dt e + sgn (s 4) • div J = 0) ∧
      (¬ s.Consistent → dt e + sgn (s 4) • div J = 0 → div J = 0 ∧ dt e = 0) :=
  sign_dichotomy s hH hD hJ eqA eqC eqG

/-- **Seed phys-em-17 (tier 2, restate `Maxwell.card_consistent`).** Of the 32 sign
assignments for (A), (C), (F), (G), (H), exactly 16 are charge-consistent
(`σG = σA σH`). -/
theorem seed_card_consistent :
    (Finset.univ.filter fun s : SignAssignment => s.Consistent).card = 16 :=
  card_consistent

/-- **Seed phys-em-18 (tier 1, restate `Maxwell.signs1865_inconsistent`).** The 1865
transcription of the charge signs is not charge-consistent. -/
theorem seed_signs1865_inconsistent : ¬ signs1865.Consistent :=
  signs1865_inconsistent

/-- **Seed phys-em-19 (tier 1, restate `Maxwell.signs1873_consistent`).** The 1873
(Treatise) charge sign is charge-consistent. -/
theorem seed_signs1873_consistent : signs1873.Consistent :=
  signs1873_consistent

/-! ## Tier 3 — energy (Poynting) and waves -/

/-- **Seed phys-em-20 (tier 3, restate `MaxwellAF.poynting`).** Poynting's energy theorem,
derived from (A)–(E) for a medium at rest with constant `μ ≠ 0`, `k ≠ 0`:
`∂/∂t [μ H·H / 8π + k D·D / 2] + (1/4π) div (E × H) = −E · J`. -/
theorem seed_poynting (M : MaxwellAF) (hrest : M.v = 0) (hμ : M.μ ≠ 0) (hk : M.k ≠ 0) :
    dt ((M.μ / (8 * π)) • dot M.Hv M.Hv + (M.k / 2) • dot M.D M.D)
      + (1 / (4 * π)) • div (cross M.E M.Hv) = -dot M.E M.J :=
  M.poynting hrest hμ hk

/-- **Seed phys-em-21 (tier 3, restate `MaxwellAF.poynting_joule`).** Joule heating has the
wrong sign with (F) as transcribed: combining Poynting with `E = −ρ J` gives
`∂U/∂t + (1/4π) div (E × H) = +ρ J·J`, so for `ρ > 0` a current *creates* field energy. -/
theorem seed_poynting_joule (M : MaxwellAF) (hrest : M.v = 0) (hμ : M.μ ≠ 0) (hk : M.k ≠ 0) :
    dt ((M.μ / (8 * π)) • dot M.Hv M.Hv + (M.k / 2) • dot M.D M.D)
      + (1 / (4 * π)) • div (cross M.E M.Hv) = M.ρ • dot M.J M.J :=
  M.poynting_joule hrest hμ hk

/-- **Seed phys-em-22 (tier 3, restate `MaxwellAF.wave_H`).** Wave equation for the magnetic
force: in a non-conducting medium (`J = 0`) at rest with constant `μ ≠ 0`, `k ≠ 0` and `C³`
potentials, `∇²H = (4πμ/k) ∂²H/∂t²`. -/
theorem seed_wave_H (M : MaxwellAF) (hrest : M.v = 0) (hμ : M.μ ≠ 0) (hk : M.k ≠ 0)
    (hA : M.A.ContDiff 3) (hΨ : _root_.ContDiff ℝ 3 M.Ψ) (hJ : M.J = 0) :
    lapV M.Hv = (4 * π * M.μ / M.k) • dtV (dtV M.Hv) :=
  M.wave_H hrest hμ hk hA hΨ hJ

/-- **Seed phys-em-23 (tier 2, new).** Maxwell's wave speed, Part VI: under the hypotheses of
`seed_wave_H` there is a speed `V = √(k / 4πμ)` with `V² = k / 4πμ`, and the wave equation
reads `∇²H = (1/V²) ∂²H/∂t²`. -/
theorem seed_wave_speed (M : MaxwellAF) (hrest : M.v = 0) (hμ : 0 < M.μ) (hk : 0 < M.k)
    (hA : M.A.ContDiff 3) (hΨ : _root_.ContDiff ℝ 3 M.Ψ) (hJ : M.J = 0) :
    ∃ V : ℝ, V ^ 2 = M.k / (4 * π * M.μ) ∧ lapV M.Hv = (V ^ 2)⁻¹ • dtV (dtV M.Hv) :=
  ⟨Real.sqrt (M.k / (4 * π * M.μ)), Real.sq_sqrt (by positivity), by
    rw [Real.sq_sqrt (by positivity : 0 ≤ M.k / (4 * π * M.μ)), inv_div]
    exact M.wave_H hrest hμ.ne' hk.ne' hA hΨ hJ⟩

/-- **Seed phys-em-24 (tier 1, new).** The electromagnetic energy density
`μ H·H / 8π + k D·D / 2` is pointwise non-negative when `μ > 0` and `k > 0`. -/
theorem seed_energy_density_nonneg (M : MaxwellAF) (hμ : 0 < M.μ) (hk : 0 < M.k)
    (p : Spacetime) :
    0 ≤ ((M.μ / (8 * π)) • dot M.Hv M.Hv + (M.k / 2) • dot M.D M.D) p := by
  have h1 : 0 ≤ dot M.Hv M.Hv p := seed_dot_self_nonneg M.Hv p
  have h2 : 0 ≤ dot M.D M.D p := seed_dot_self_nonneg M.D p
  have hc1 : 0 ≤ M.μ / (8 * π) := div_nonneg hμ.le (by positivity)
  have hc2 : 0 ≤ M.k / 2 := div_nonneg hk.le (by norm_num)
  have g1 : 0 ≤ M.μ / (8 * π) * dot M.Hv M.Hv p := mul_nonneg hc1 h1
  have g2 : 0 ≤ M.k / 2 * dot M.D M.D p := mul_nonneg hc2 h2
  simp only [Pi.add_apply, Pi.smul_apply, smul_eq_mul]
  linarith

/-! ## Tier 2–3 — gauge transformations -/

/-- **Seed phys-em-25 (tier 2, restate `Maxwell.curl_gauge`).** Gauge covariance of (B):
`curl (A + ∇χ) = curl A` for `C¹` `A`, `C²` `χ`. -/
theorem seed_curl_gauge {A : VectorField} {χ : ScalarField} (hA : A.ContDiff 1)
    (hχ : _root_.ContDiff ℝ 2 χ) : curl (A + grad χ) = curl A :=
  curl_gauge hA hχ

/-- **Seed phys-em-26 (tier 2, restate `Maxwell.emf_gauge_vector_only`).** Maxwell's
Treatise Art. 616 transformation `A ↦ A + ∇χ` with `Ψ` left alone changes the electromotive
force (D) by `−∇(∂χ/∂t)`. -/
theorem seed_emf_gauge_vector_only {A v : VectorField} {Ψ χ : ScalarField} (hA : A.ContDiff 1)
    (hχ : _root_.ContDiff ℝ 2 χ) :
    cross v (curl (A + grad χ)) - dtV (A + grad χ) - grad Ψ
      = (cross v (curl A) - dtV A - grad Ψ) - grad (dt χ) :=
  emf_gauge_vector_only hA hχ

/-- **Seed phys-em-27 (tier 3, restate `Maxwell.emf_gauge_invariant`).** The full gauge
transformation `A ↦ A + ∇χ`, `Ψ ↦ Ψ − ∂χ/∂t` leaves (D) invariant, for any conductor
velocity `v`. -/
theorem seed_emf_gauge_invariant {A v : VectorField} {Ψ χ : ScalarField} (hA : A.ContDiff 1)
    (hΨ : Differentiable ℝ Ψ) (hχ : _root_.ContDiff ℝ 2 χ) :
    cross v (curl (A + grad χ)) - dtV (A + grad χ) - grad (Ψ - dt χ)
      = cross v (curl A) - dtV A - grad Ψ :=
  emf_gauge_invariant hA hΨ hχ

/-- **Seed phys-em-28 (tier 1, restate `Maxwell1873.gauge_fields`).** Gauge transformations
leave every physical field of the corrected system unchanged (potentials transform, fields
do not). -/
theorem seed_gauge_fields (M : Maxwell1873) (χ : ScalarField)
    (hχ : _root_.ContDiff ℝ 3 χ) :
    (M.gauge χ hχ).Hv = M.Hv ∧ (M.gauge χ hχ).B = M.B ∧ (M.gauge χ hχ).E = M.E ∧
      (M.gauge χ hχ).D = M.D ∧ (M.gauge χ hχ).J = M.J ∧ (M.gauge χ hχ).e = M.e ∧
      (M.gauge χ hχ).A = M.A + grad χ ∧ (M.gauge χ hχ).Ψ = M.Ψ - dt χ :=
  M.gauge_fields χ hχ

/-- **Seed phys-em-29 (tier 3, restate `Maxwell1873.heaviside`).** Corrected system ⟹
Heaviside: for a medium at rest, every solution of (A)–(F) with the 1873 sign in (G)
satisfies Heaviside's four equations and the constitutive relations. -/
theorem seed_heaviside (M : Maxwell1873) (hrest : M.v = 0) :
    M.toFields.Equations ∧ M.toFields.Constitutive :=
  M.heaviside hrest

/-- **Seed phys-em-30 (tier 3, restate `Maxwell1873.potentials_unique_mod_gauge`).**
Uniqueness modulo gauge (conditional on the curl-free Poincaré lemma): two solutions of the
corrected system at rest with smooth potentials and the same `B` and `E` have potentials
related by `A' = A + ∇χ` with `grad (Ψ' − Ψ + ∂χ/∂t) = 0`. -/
theorem seed_potentials_unique_mod_gauge (hPc : PoincareCurl) (M M' : Maxwell1873)
    (hrest : M.v = 0) (hrest' : M'.v = 0) (hA : M.A.ContDiff ∞) (hA' : M'.A.ContDiff ∞)
    (hB : M'.B = M.B) (hE : M'.E = M.E) :
    ∃ χ : ScalarField, ContDiff ℝ ∞ χ ∧ M'.A = M.A + grad χ ∧
      grad (M'.Ψ - (M.Ψ - dt χ)) = 0 :=
  Maxwell1873.potentials_unique_mod_gauge hPc M M' hrest hrest' hA hA' hB hE

/-! ## Tier 3 — extended electrodynamics: the scalar-mode no-go -/

/-- **Seed phys-em-31 (tier 3, restate `Maxwell.box_C_eq_zero_of_continuity`).** In extended
electrodynamics (potentials obeying inhomogeneous wave equations with no gauge condition),
the Lorenz scalar `C = div A + ε₀μ₀ ∂φ/∂t` obeys `□C = 0` whenever the source conserves
charge. -/
theorem seed_box_C_eq_zero_of_continuity {ε₀ μ₀ : ℝ} (hε : ε₀ ≠ 0) {A J : VectorField}
    {φ ρ : ScalarField} (hA : A.ContDiff 3) (hφ : _root_.ContDiff ℝ 3 φ)
    (hρ : Differentiable ℝ ρ) (hJ : J.ContDiff 1)
    (wave_φ : box (ε₀ * μ₀) φ = (1 / ε₀) • ρ) (wave_A : boxV (ε₀ * μ₀) A = μ₀ • J)
    (continuity : dt ρ + div J = 0) :
    box (ε₀ * μ₀) (div A + (ε₀ * μ₀) • dt φ) = 0 :=
  box_C_eq_zero_of_continuity hε hA hφ hρ hJ wave_φ wave_A continuity

/-- **Seed phys-em-32 (tier 3, restate `Maxwell.lorenzScalar_eq_zero`).** No-go theorem for
scalar radiation: if the source conserves charge, `C = div A + ε₀μ₀ ∂φ/∂t` has bounded
spatial support on bounded time intervals, and `C`, `∂C/∂t` vanish at some instant, then
`C ≡ 0` for all time (uniqueness for the homogeneous wave equation, energy method). -/
theorem seed_lorenzScalar_eq_zero {ε₀ μ₀ : ℝ} (hε : 0 < ε₀) (hμ : 0 < μ₀) {A J : VectorField}
    {φ ρ : ScalarField} (hA : A.ContDiff 3) (hφ : _root_.ContDiff ℝ 3 φ)
    (hρ : Differentiable ℝ ρ) (hJ : J.ContDiff 1)
    (wave_φ : box (ε₀ * μ₀) φ = (1 / ε₀) • ρ) (wave_A : boxV (ε₀ * μ₀) A = μ₀ • J)
    (continuity : dt ρ + div J = 0)
    (hsupp : BoundedSpatialSupport (div A + (ε₀ * μ₀) • dt φ)) (t₀ : ℝ)
    (h0 : ∀ x, (div A + (ε₀ * μ₀) • dt φ) (t₀, x) = 0)
    (h1 : ∀ x, dt (div A + (ε₀ * μ₀) • dt φ) (t₀, x) = 0) :
    div A + (ε₀ * μ₀) • dt φ = 0 :=
  lorenzScalar_eq_zero hε hμ hA hφ hρ hJ wave_φ wave_A continuity hsupp t₀ h0 h1

/-- **Seed phys-em-33 (tier 3, restate `Maxwell.lorenzScalar_stays_zero`).** Physical form of
the no-go: a charge-conserving source that was off before some instant `t₀` cannot radiate
the scalar mode of extended electrodynamics — `C` stays zero forever. -/
theorem seed_lorenzScalar_stays_zero {ε₀ μ₀ : ℝ} (hε : 0 < ε₀) (hμ : 0 < μ₀) {A J : VectorField}
    {φ ρ : ScalarField} (hA : A.ContDiff 3) (hφ : _root_.ContDiff ℝ 3 φ)
    (hρ : Differentiable ℝ ρ) (hJ : J.ContDiff 1)
    (wave_φ : box (ε₀ * μ₀) φ = (1 / ε₀) • ρ) (wave_A : boxV (ε₀ * μ₀) A = μ₀ • J)
    (continuity : dt ρ + div J = 0)
    (hsupp : BoundedSpatialSupport (div A + (ε₀ * μ₀) • dt φ)) (t₀ : ℝ)
    (hpast : ∀ t x, t < t₀ → (div A + (ε₀ * μ₀) • dt φ) (t, x) = 0) :
    div A + (ε₀ * μ₀) • dt φ = 0 :=
  lorenzScalar_stays_zero hε hμ hA hφ hρ hJ wave_φ wave_A continuity hsupp t₀ hpast

/-- **Seed phys-em-34 (tier 2, restate `Maxwell.scalarEnergy_indefinite`).** The scalar mode
carries indefinite Noether energy: for `μ₀ > 0`, `k ≠ 0` the scalar energy density takes
strictly negative and strictly positive values, so it is not bounded by a positive form. -/
theorem seed_scalarEnergy_indefinite {k μ₀ : ℝ} (hk : k ≠ 0) (hμ : 0 < μ₀) :
    scalarEnergy k μ₀ 0 1 < 0 ∧ 0 < scalarEnergy k μ₀ 1 0 :=
  scalarEnergy_indefinite hk hμ

/-! ## Non-vacuity -/

/-- **Seed phys-em-35 (tier 1, restate from `MaxwellLean.Examples`).** Non-vacuity: the
field-free state is a model of the corrected (1873) system at rest with `μ = k = 1 ≠ 0`, so
the hypotheses of the main theorems are jointly satisfiable. -/
theorem seed_vacuum_witness :
    Maxwell1873.vacuum.v = 0 ∧ Maxwell1873.vacuum.μ ≠ 0 ∧ Maxwell1873.vacuum.k ≠ 0 :=
  ⟨rfl, one_ne_zero, one_ne_zero⟩

/-- **Seed phys-em-36 (tier 2, new).** In the field-free state of the corrected system,
Gauss's law holds trivially: `div D = 0` and `e = 0`. -/
theorem seed_vacuum_gauss :
    div (Maxwell1873.vacuum.D) = 0 ∧ Maxwell1873.vacuum.e = 0 := by
  have h := Maxwell1873.eqG'_vec Maxwell1873.vacuum
  have he : Maxwell1873.vacuum.e = 0 := rfl
  constructor
  · rw [← he]; exact h.symm
  · exact he

end PhysicsSeed