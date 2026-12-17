import Physlib.SpaceAndTime.Space.Derivatives.Curl

/-!
# Physics seed set — vector calculus on `Space 3` (Physlib side)

Task family: `vector-calculus-identities` (Physlib formulation).

Source: Physlib (commit 3a61c790, Apache-2.0), module
`Physlib/SpaceAndTime/Space/Derivatives/Curl.lean` and friends. Physlib works with
`Space d` (a structure, default `d = 3`) and `EuclideanSpace ℝ (Fin 3)`-valued fields;
`∇ ⬝` is `Space.div`, `∇ ⨯` is `Space.curl`, `∇` is `Space.grad`, `Δᵥ` is the
vector Laplacian. All results are compiled with no `sorry`.
-/

noncomputable section

namespace PhysicsSeed

open scoped Space Matrix

variable {f f₁ f₂ g : Space 3 → EuclideanSpace ℝ (Fin 3)}
  {φ φ₁ φ₂ : Space 3 → ℝ}

/-- **Seed phys-sp-01 (tier 1, restate `Space.div_zero`).** The divergence of the zero
field vanishes: `∇ · 0 = 0`. -/
theorem seed_space_div_zero : ∇ ⬝ (0 : Space 3 → EuclideanSpace ℝ (Fin 3)) = 0 :=
  Space.div_zero

/-- **Seed phys-sp-02 (tier 1, restate `Space.div_const`).** The divergence of a constant
field vanishes. -/
theorem seed_space_div_const (v : EuclideanSpace ℝ (Fin 3)) :
    ∇ ⬝ (fun _ : Space 3 => v) = 0 :=
  Space.div_const

/-- **Seed phys-sp-03 (tier 1, restate `Space.div_add`).** Divergence is additive on
differentiable fields: `∇ · (f₁ + f₂) = ∇ · f₁ + ∇ · f₂`. -/
theorem seed_space_div_add (hf₁ : Differentiable ℝ f₁) (hf₂ : Differentiable ℝ f₂) :
    ∇ ⬝ (f₁ + f₂) = ∇ ⬝ f₁ + ∇ ⬝ f₂ :=
  Space.div_add f₁ f₂ hf₁ hf₂

/-- **Seed phys-sp-04 (tier 1, restate `Space.div_smul`).** `∇ · (k • f) = k • (∇ · f)`. -/
theorem seed_space_div_smul (k : ℝ) (hf : Differentiable ℝ f) :
    ∇ ⬝ (k • f) = k • ∇ ⬝ f :=
  Space.div_smul f k hf

/-- **Seed phys-sp-05 (tier 1, restate `Space.grad_zero`).** `∇ 0 = 0`. -/
theorem seed_space_grad_zero : ∇ (0 : Space 3 → ℝ) = 0 :=
  Space.grad_zero

/-- **Seed phys-sp-06 (tier 1, restate `Space.grad_const`).** The gradient of a constant
vanishes. -/
theorem seed_space_grad_const (c : ℝ) : ∇ (fun _ : Space 3 => c) = 0 :=
  Space.grad_const

/-- **Seed phys-sp-07 (tier 1, restate `Space.grad_add`).** Gradient is additive:
`∇ (φ₁ + φ₂) = ∇ φ₁ + ∇ φ₂`. -/
theorem seed_space_grad_add (hf₁ : Differentiable ℝ φ₁) (hf₂ : Differentiable ℝ φ₂) :
    ∇ (φ₁ + φ₂) = ∇ φ₁ + ∇ φ₂ :=
  Space.grad_add φ₁ φ₂ hf₁ hf₂

/-- **Seed phys-sp-08 (tier 1, restate `Space.curl_zero`).** `∇ × 0 = 0`. -/
theorem seed_space_curl_zero :
    ∇ ⨯ (0 : Space 3 → EuclideanSpace ℝ (Fin 3)) = 0 :=
  Space.curl_zero

/-- **Seed phys-sp-09 (tier 1, restate `Space.curl_const`).** The curl of a constant field
vanishes. -/
theorem seed_space_curl_const (v : EuclideanSpace ℝ (Fin 3)) :
    ∇ ⨯ (fun _ : Space 3 => v) = 0 :=
  Space.curl_const

/-- **Seed phys-sp-10 (tier 1, restate `Space.curl_add`).** Curl is additive. -/
theorem seed_space_curl_add (hf₁ : Differentiable ℝ f₁) (hf₂ : Differentiable ℝ f₂) :
    ∇ ⨯ (f₁ + f₂) = ∇ ⨯ f₁ + ∇ ⨯ f₂ :=
  Space.curl_add f₁ f₂ hf₁ hf₂

/-- **Seed phys-sp-11 (tier 1, restate `Space.curl_smul`).** `∇ × (k • f) = k • (∇ × f)`. -/
theorem seed_space_curl_smul (k : ℝ) (hf : Differentiable ℝ f) :
    ∇ ⨯ (k • f) = k • ∇ ⨯ f :=
  Space.curl_smul f k hf

/-- **Seed phys-sp-12 (tier 2, restate `Space.div_of_curl_eq_zero`).** Divergence of a curl
vanishes for `C²` fields: `∇ · (∇ × f) = 0`. -/
theorem seed_space_div_of_curl_eq_zero (hf : ContDiff ℝ 2 f) : ∇ ⬝ (∇ ⨯ f) = 0 :=
  Space.div_of_curl_eq_zero f hf

/-- **Seed phys-sp-13 (tier 2, restate `Space.curl_of_grad_eq_zero`).** Curl of a gradient
vanishes for `C²` potentials: `∇ × (∇φ) = 0`. -/
theorem seed_space_curl_of_grad_eq_zero (hf : ContDiff ℝ 2 φ) : ∇ ⨯ (∇ φ) = 0 :=
  Space.curl_of_grad_eq_zero φ hf

/-- **Seed phys-sp-14 (tier 2, restate `Space.curl_of_curl`).** Vector identity
`∇ × (∇ × f) = ∇(∇ · f) − Δᵥ f` for `C²` fields. -/
theorem seed_space_curl_of_curl (hf : ContDiff ℝ 2 f) :
    ∇ ⨯ (∇ ⨯ f) = ∇ (∇ ⬝ f) - Δᵥ f :=
  Space.curl_of_curl f hf

/-- **Seed phys-sp-15 (tier 2, restate `Space.div_cross`).** Divergence of a cross product:
`∇ · (f × g) = ⟨g, ∇ × f⟩ − ⟨f, ∇ × g⟩` pointwise, for differentiable fields. -/
theorem seed_space_div_cross (hf : Differentiable ℝ f) (hg : Differentiable ℝ g)
    (x : Space 3) :
    (∇ ⬝ (fun y => f y ⨯ₑ₃ g y)) x =
      inner ℝ (g x) ((∇ ⨯ f) x) - inner ℝ (f x) ((∇ ⨯ g) x) :=
  Space.div_cross f g hf hg x

/-- **Seed phys-sp-16 (tier 3, restate `Space.exists_curl_of_div_zero`).** Poincaré lemma
(divergence-free ⇒ vector potential): a `C¹` divergence-free field on `Space 3` is the curl
of a differentiable field. -/
theorem seed_space_exists_curl_of_div_zero (hf : ContDiff ℝ 1 f) (hdiv : ∇ ⬝ f = 0) :
    ∃ g : Space 3 → EuclideanSpace ℝ (Fin 3), f = Space.curl g ∧ Differentiable ℝ g :=
  Space.exists_curl_of_div_zero f hf hdiv

/-- **Seed phys-sp-17 (tier 3, restate `Space.exists_grad_of_curl_zero`).** A curl-free
differentiable field on `Space 3` is the gradient of a differentiable scalar. -/
theorem seed_space_exists_grad_of_curl_zero (hf : Differentiable ℝ f)
    (hcurl : Space.curl f = 0) :
    ∃ g : Space 3 → ℝ, f = Space.grad g ∧ Differentiable ℝ g :=
  Space.exists_grad_of_curl_zero f hf hcurl

end PhysicsSeed