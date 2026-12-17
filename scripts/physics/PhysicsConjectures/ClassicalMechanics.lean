import Physlib.ClassicalMechanics.HamiltonianMechanics.PoissonBracket

/-!
# CONJECTURES — classical mechanics

**This file is NOT training data.** The theorem here is an OPEN formalisation item and
carries `sorry`. It lives in the `PhysicsConjectures` library, deliberately separate from
the training-safe `PhysicsSeed` library.

Physlib's `Physlib/ClassicalMechanics/HamiltonianMechanics/PoissonBracket.lean` carries
the in-code TODO (line 78 of commit 3a61c790): *"Add the Jacobi identity for
`poissonBracket`."* The Jacobi identity is the last of the three axioms defining a Lie
algebra structure on phase-space observables (antisymmetry and the Leibniz rule are
already compiled in Physlib — seed phys-cm-01 and phys-cm-05). The hypotheses below are
the differentiability assumptions used by the compiled Leibniz lemma
`ClassicalMechanics.poissonBracket_mul_left`.
-/

noncomputable section

namespace PhysicsConjectures

variable {X : Type} [NormedAddCommGroup X] [InnerProductSpace ℝ X] [CompleteSpace X]

/-- `[CONJECTURE — open item, Physlib TODO]` Jacobi identity for the Poisson bracket:
`{f, {g, h}} + {g, {h, f}} + {h, {f, g}} = 0` for phase-space functions that are `C²` in
both arguments (stated via `Function.uncurry`, since `ContDiff` needs a normed-space
codomain). Open in Physlib (in-code TODO); expected to be a computation from the compiled
Leibniz and homogeneity lemmas (seed phys-cm-04/05), whose pointwise differentiability
hypotheses `C²` supplies locally. -/
theorem poissonBracket_jacobi (f g h : X → X → ℝ) (p q : X)
    (hf : ContDiff ℝ 2 (Function.uncurry f))
    (hg : ContDiff ℝ 2 (Function.uncurry g))
    (hh : ContDiff ℝ 2 (Function.uncurry h)) :
    ClassicalMechanics.poissonBracket f (ClassicalMechanics.poissonBracket g h) p q
    + ClassicalMechanics.poissonBracket g (ClassicalMechanics.poissonBracket h f) p q
    + ClassicalMechanics.poissonBracket h (ClassicalMechanics.poissonBracket f g) p q = 0 := by
  sorry

end PhysicsConjectures