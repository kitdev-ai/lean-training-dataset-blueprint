import MaxwellLean

/-!
# Physics seed set — vector-calculus identities for electrodynamics

Task family: `vector-calculus-identities`.

Every theorem in this file is a **seed sample for the training dataset**: the statement
compiles with a complete proof (no `sorry`, verified by `lake build PhysicsSeed`).
Results marked "restate" re-export a compiled theorem of `MaxwellLean`
(commit 646f7b9, this team's Maxwell-1865 formalisation, built on Physlib 3a61c790 and
Mathlib v4.36.0); results marked "new" are short new proofs written for this seed set.

Definitions (from `MaxwellLean.Calculus` / `MaxwellLean.VectorCalculus`):
`Spacetime = ℝ × ℝ × ℝ × ℝ` with point `(t, x, y, z)`, `ScalarField = Spacetime → ℝ`,
`VectorField` a triple of scalar fields, `pd v f = fderiv ℝ f · v`, and
`dx, dy, dz, dt` the partial derivatives along `eX, eY, eZ, eT`.
-/

noncomputable section

namespace PhysicsSeed

open Maxwell

/-! ## Tier 1 — definitions and elementary algebra -/

/-- **Seed phys-vc-01 (tier 1, new).** The curl of the zero vector field is zero.
Informal: `∇ × 0 = 0`. -/
theorem seed_curl_zero : curl (0 : VectorField) = 0 := by
  ext1 <;> simp [curl, dx, dy, dz]

/-- **Seed phys-vc-02 (tier 1, new).** The divergence of the zero vector field is zero.
Informal: `∇ · 0 = 0`. -/
theorem seed_div_zero : div (0 : VectorField) = 0 := by
  funext p
  simp [div, dx, dy, dz]

/-- **Seed phys-vc-03 (tier 1, new).** The time derivative of the zero vector field is zero.
Informal: `∂0/∂t = 0`. -/
theorem seed_dtV_zero : dtV (0 : VectorField) = 0 := by
  ext1 <;> simp [dtV, dt]

/-- **Seed phys-vc-04 (tier 1, new).** A vector field is orthogonal to itself under the cross
product: `u × u = 0`. -/
theorem seed_cross_self (u : VectorField) : cross u u = 0 := by
  ext1 <;> simp [cross] <;> ring

/-- **Seed phys-vc-05 (tier 1, new).** The pointwise squared norm `u · u` is non-negative.
Informal: `u(p) · u(p) ≥ 0` for every space-time point `p`. -/
theorem seed_dot_self_nonneg (u : VectorField) : ∀ p, 0 ≤ dot u u p := by
  intro p
  have h1 : 0 ≤ u.x p * u.x p := mul_self_nonneg _
  have h2 : 0 ≤ u.y p * u.y p := mul_self_nonneg _
  have h3 : 0 ≤ u.z p * u.z p := mul_self_nonneg _
  simp only [dot, Pi.mul_apply, Pi.add_apply]
  linarith

/-- **Seed phys-vc-06 (tier 1, new).** The gradient of a constant scalar field vanishes.
Informal: `∇c = 0` for constant `c`. -/
theorem seed_grad_const (c : ℝ) : grad (fun _ => c) = 0 := by
  ext1 <;> funext p <;> simp [grad, dx, dy, dz, pd]

/-- **Seed phys-vc-07 (tier 1, restate `Maxwell.pd_mul`).** Product rule for the time
derivative: `∂(fg)/∂t = f ∂g/∂t + g ∂f/∂t`. -/
theorem seed_pd_mul_dt {f g : ScalarField} (hf : Differentiable ℝ f) (hg : Differentiable ℝ g) :
    dt (f * g) = f * dt g + g * dt f :=
  pd_mul hf hg

/-- **Seed phys-vc-08 (tier 1, restate `Maxwell.div_add`).** Divergence is additive:
`div (A + B) = div A + div B` for `C¹` fields. -/
theorem seed_div_add {A B : VectorField} (hA : A.ContDiff 1) (hB : B.ContDiff 1) :
    div (A + B) = div A + div B :=
  div_add hA hB

/-- **Seed phys-vc-09 (tier 1, restate `Maxwell.div_smul`).** Divergence is linear in the
scalar: `div (c • A) = c • div A`. -/
theorem seed_div_smul (c : ℝ) {A : VectorField} (hA : A.ContDiff 1) :
    div (c • A) = c • div A :=
  div_smul c hA

/-- **Seed phys-vc-10 (tier 1, restate `Maxwell.curl_add`).** Curl is additive:
`curl (A + B) = curl A + curl B` for `C¹` fields. -/
theorem seed_curl_add {A B : VectorField} (hA : A.ContDiff 1) (hB : B.ContDiff 1) :
    curl (A + B) = curl A + curl B :=
  curl_add hA hB

/-- **Seed phys-vc-11 (tier 1, restate `Maxwell.curl_smul`).** Curl is linear in the scalar:
`curl (c • A) = c • curl A`. -/
theorem seed_curl_smul (c : ℝ) {A : VectorField} (hA : A.ContDiff 1) :
    curl (c • A) = c • curl A :=
  curl_smul c hA

/-- **Seed phys-vc-12 (tier 1, restate `Maxwell.curl_sub`).** `curl (A − B) = curl A − curl B`. -/
theorem seed_curl_sub {A B : VectorField} (hA : A.ContDiff 1) (hB : B.ContDiff 1) :
    curl (A - B) = curl A - curl B :=
  curl_sub hA hB

/-- **Seed phys-vc-13 (tier 1, restate `Maxwell.dtV_add`).** `∂(A + B)/∂t = ∂A/∂t + ∂B/∂t`. -/
theorem seed_dtV_add {A B : VectorField} (hA : A.ContDiff 1) (hB : B.ContDiff 1) :
    dtV (A + B) = dtV A + dtV B :=
  dtV_add hA hB

/-- **Seed phys-vc-14 (tier 1, restate `Maxwell.dtV_smul`).** `∂(c • A)/∂t = c • ∂A/∂t`. -/
theorem seed_dtV_smul (c : ℝ) {A : VectorField} (hA : A.ContDiff 1) :
    dtV (c • A) = c • dtV A :=
  dtV_smul c hA

/-- **Seed phys-vc-15 (tier 1, restate `Maxwell.dtV_grad`).** Time derivative commutes with
gradient for `C²` scalars: `∂(∇χ)/∂t = ∇(∂χ/∂t)`. -/
theorem seed_dtV_grad {χ : ScalarField} (h : _root_.ContDiff ℝ 2 χ) :
    dtV (grad χ) = grad (dt χ) :=
  dtV_grad h

/-- **Seed phys-vc-16 (tier 1, restate `Maxwell.grad_sub`).** `∇(f − g) = ∇f − ∇g`. -/
theorem seed_grad_sub {f g : ScalarField} (hf : Differentiable ℝ f) (hg : Differentiable ℝ g) :
    grad (f - g) = grad f - grad g :=
  grad_sub hf hg

/-! ## Tier 2 — the standard identities -/

/-- **Seed phys-vc-17 (tier 2, restate `Maxwell.div_curl`).** Divergence of a curl vanishes
(no source of vorticity): `div (curl A) = 0` for `C²` fields. -/
theorem seed_div_curl {A : VectorField} (hA : A.ContDiff 2) : div (curl A) = 0 :=
  div_curl hA

/-- **Seed phys-vc-18 (tier 2, restate `Maxwell.curl_grad`).** Curl of a gradient vanishes
(irrotational forces): `curl (grad Ψ) = 0` for `C²` potentials. -/
theorem seed_curl_grad {Ψ : ScalarField} (hΨ : _root_.ContDiff ℝ 2 Ψ) :
    curl (grad Ψ) = 0 :=
  curl_grad hΨ

/-- **Seed phys-vc-19 (tier 2, restate `Maxwell.curl_dtV`).** Time derivative commutes with
curl: `curl (∂A/∂t) = ∂(curl A)/∂t` for `C²` fields. -/
theorem seed_curl_dtV {A : VectorField} (hA : A.ContDiff 2) :
    curl (dtV A) = dtV (curl A) :=
  curl_dtV hA

/-- **Seed phys-vc-20 (tier 2, restate `Maxwell.div_dtV`).** Time derivative commutes with
divergence: `div (∂D/∂t) = ∂(div D)/∂t` for `C²` fields. -/
theorem seed_div_dtV {D : VectorField} (hD : D.ContDiff 2) :
    div (dtV D) = dt (div D) :=
  div_dtV hD

/-- **Seed phys-vc-21 (tier 2, restate `Maxwell.div_cross`).** Divergence of a cross product:
`div (u × w) = w · curl u − u · curl w` for `C¹` fields. -/
theorem seed_div_cross {u w : VectorField} (hu : u.ContDiff 1) (hw : w.ContDiff 1) :
    div (cross u w) = dot w (curl u) - dot u (curl w) :=
  div_cross hu hw

/-- **Seed phys-vc-22 (tier 2, restate `Maxwell.dt_dot_self`).** `∂(u · u)/∂t = 2 u · ∂u/∂t`
for `C¹` fields (energy-rate identity used in Poynting's theorem). -/
theorem seed_dt_dot_self {u : VectorField} (hu : u.ContDiff 1) :
    dt (dot u u) = (2 : ℝ) • dot u (dtV u) :=
  dt_dot_self hu

/-- **Seed phys-vc-23 (tier 2, restate `Maxwell.curl_curl`).** Vector-calculus identity
`curl (curl A) = grad (div A) − ∇²A` for `C²` fields, where `∇²` is the componentwise
Laplacian. -/
theorem seed_curl_curl {A : VectorField} (hA : A.ContDiff 2) :
    curl (curl A) = grad (div A) - lapV A :=
  curl_curl hA

end PhysicsSeed