import Physlib.ClassicalMechanics.HamiltonianMechanics.PoissonBracket
import Physlib.ClassicalMechanics.HamiltonianMechanics.HamiltonsEquations

/-!
# Physics seed set — Hamiltonian mechanics and Poisson brackets (Physlib)

Task family: `classical-mechanics`.

Source: Physlib (commit 3a61c790, Apache-2.0), modules
`Physlib/ClassicalMechanics/HamiltonianMechanics/{PoissonBracket,HamiltonsEquations}.lean`.
Phase space is `X × X` (positions and momenta in a real inner product space `X`);
`ClassicalMechanics.poissonBracket f g p q` is `{f, g}(p, q)`. All results are compiled
with no `sorry`.
-/

noncomputable section

namespace PhysicsSeed

open scoped ContDiff

variable {X : Type} [NormedAddCommGroup X] [InnerProductSpace ℝ X] [CompleteSpace X]

/-- **Seed phys-cm-01 (tier 1, restate `ClassicalMechanics.poissonBracket_antisymm`).**
Antisymmetry of the Poisson bracket: `{f, g} = −{g, f}`. -/
theorem seed_poissonBracket_antisymm (f g : X → X → ℝ) (p q : X) :
    ClassicalMechanics.poissonBracket f g p q =
      -ClassicalMechanics.poissonBracket g f p q :=
  ClassicalMechanics.poissonBracket_antisymm f g p q

/-- **Seed phys-cm-02 (tier 1, restate `ClassicalMechanics.poissonBracket_self`).**
Alternating: `{f, f} = 0`. -/
theorem seed_poissonBracket_self (f : X → X → ℝ) (p q : X) :
    ClassicalMechanics.poissonBracket f f p q = 0 :=
  ClassicalMechanics.poissonBracket_self f p q

/-- **Seed phys-cm-03 (tier 2, restate `ClassicalMechanics.poissonBracket_add_left`).**
Additivity in the first argument: `{f₁ + f₂, g} = {f₁, g} + {f₂, g}` (pointwise sum, for
functions differentiable in both phase-space directions). -/
theorem seed_poissonBracket_add_left (f₁ f₂ g : X → X → ℝ) (p q : X)
    (hf₁p : DifferentiableAt ℝ (fun p' => f₁ p' q) p)
    (hf₂p : DifferentiableAt ℝ (fun p' => f₂ p' q) p)
    (hf₁q : DifferentiableAt ℝ (fun q' => f₁ p q') q)
    (hf₂q : DifferentiableAt ℝ (fun q' => f₂ p q') q) :
    ClassicalMechanics.poissonBracket (fun p' q' => f₁ p' q' + f₂ p' q') g p q =
      ClassicalMechanics.poissonBracket f₁ g p q +
        ClassicalMechanics.poissonBracket f₂ g p q :=
  ClassicalMechanics.poissonBracket_add_left f₁ f₂ g p q hf₁p hf₂p hf₁q hf₂q

/-- **Seed phys-cm-04 (tier 2, restate
`ClassicalMechanics.poissonBracket_const_mul_left`).** Homogeneity in the first argument:
`{c • f, g} = c • {f, g}`. -/
theorem seed_poissonBracket_const_mul_left (c : ℝ) (f g : X → X → ℝ) (p q : X)
    (hfp : DifferentiableAt ℝ (fun p' => f p' q) p)
    (hfq : DifferentiableAt ℝ (fun q' => f p q') q) :
    ClassicalMechanics.poissonBracket (fun p' q' => c * f p' q') g p q =
      c * ClassicalMechanics.poissonBracket f g p q :=
  ClassicalMechanics.poissonBracket_const_mul_left c f g p q hfp hfq

/-- **Seed phys-cm-05 (tier 2, restate `ClassicalMechanics.poissonBracket_mul_left`).**
Leibniz rule in the first argument: `{f₁ * f₂, g} = {f₁, g} * f₂ + f₁ * {f₂, g}`. -/
theorem seed_poissonBracket_mul_left (f₁ f₂ g : X → X → ℝ) (p q : X)
    (hf₁p : DifferentiableAt ℝ (fun p' => f₁ p' q) p)
    (hf₂p : DifferentiableAt ℝ (fun p' => f₂ p' q) p)
    (hf₁q : DifferentiableAt ℝ (fun q' => f₁ p q') q)
    (hf₂q : DifferentiableAt ℝ (fun q' => f₂ p q') q) :
    ClassicalMechanics.poissonBracket (fun p' q' => f₁ p' q' * f₂ p' q') g p q =
      ClassicalMechanics.poissonBracket f₁ g p q * f₂ p q +
        f₁ p q * ClassicalMechanics.poissonBracket f₂ g p q :=
  ClassicalMechanics.poissonBracket_mul_left f₁ f₂ g p q hf₁p hf₂p hf₁q hf₂q

/-- **Seed phys-cm-06 (tier 2, restate
`ClassicalMechanics.poissonBracket_position_momentum`).** Canonical relation: the Poisson
bracket of position coordinate `q i` with momentum coordinate `p j` is the Kronecker delta
`δ[i,j]`. -/
theorem seed_poissonBracket_position_momentum {ι : Type*} [Fintype ι] [DecidableEq ι]
    (i j : ι) (p q : EuclideanSpace ℝ ι) :
    ClassicalMechanics.poissonBracket (fun _ q => q i) (fun p _ => p j) p q = δ[i,j] :=
  ClassicalMechanics.poissonBracket_position_momentum i j p q

/-- **Seed phys-cm-07 (tier 2, restate `ClassicalMechanics.poissonBracket_position_position`).**
Positions commute: `{q i, q j} = 0`. -/
theorem seed_poissonBracket_position_position {ι : Type*} [Fintype ι] (i j : ι)
    (p q : EuclideanSpace ℝ ι) :
    ClassicalMechanics.poissonBracket (fun _ q => q i) (fun _ q => q j) p q = 0 :=
  ClassicalMechanics.poissonBracket_position_position i j p q

/-- **Seed phys-cm-08 (tier 2, restate `ClassicalMechanics.poissonBracket_momentum_momentum`).**
Momenta commute: `{p i, p j} = 0`. -/
theorem seed_poissonBracket_momentum_momentum {ι : Type*} [Fintype ι] (i j : ι)
    (p q : EuclideanSpace ℝ ι) :
    ClassicalMechanics.poissonBracket (fun p _ => p i) (fun p _ => p j) p q = 0 :=
  ClassicalMechanics.poissonBracket_momentum_momentum i j p q

/-- **Seed phys-cm-09 (tier 3, restate
`ClassicalMechanics.deriv_comp_eq_poissonBracket`).** Time evolution as a Poisson bracket:
along a solution of Hamilton's equations (`hamiltonEqOp H p q = 0`), the time derivative of
an observable `f (p t) (q t)` equals `{f, H t}(p t, q t)`. -/
theorem seed_deriv_comp_eq_poissonBracket (H : Time → X → X → ℝ) (p q : Time → X)
    (f : X → X → ℝ) (t : Time)
    (hH : ClassicalMechanics.hamiltonEqOp H p q = 0)
    (hp : DifferentiableAt ℝ p t) (hq : DifferentiableAt ℝ q t)
    (hf : DifferentiableAt ℝ (Function.uncurry f) (p t, q t)) :
    Time.deriv (fun t => f (p t) (q t)) t =
      ClassicalMechanics.poissonBracket f (H t) (p t) (q t) :=
  ClassicalMechanics.deriv_comp_eq_poissonBracket H p q f t hH hp hq hf

/-- **Seed phys-cm-10 (tier 3, restate
`ClassicalMechanics.hamiltons_equations_varGradient`).** Hamilton's equations in variational
form: the variational gradient of `⟨q̇, pq⟩ − H` along a `C^∞` phase-space path equals the
Hamilton equation operator applied to the coordinate functions. -/
theorem seed_hamiltons_equations_varGradient (H : Time → X → X → ℝ) (pq : Time → X × X)
    (hpq : ContDiff ℝ ∞ pq)
    (hH : ContDiff ℝ ∞ ↿H) :
    varGradient
        (fun pq' t => inner ℝ (pq' t).1 (Time.deriv (Prod.snd ∘ pq') t) - H t (pq' t).1 (pq' t).2) pq =
      fun t => ClassicalMechanics.hamiltonEqOp H (fun t => (pq t).1) (fun t => (pq t).2) t :=
  ClassicalMechanics.hamiltons_equations_varGradient H pq hpq hH

end PhysicsSeed