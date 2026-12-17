import MaxwellLean

/-!
# CONJECTURES AND OPEN FORMALISATION GAPS — electromagnetism

**This file is NOT training data.** Every theorem here is an OPEN problem or an open
formalisation gap and carries `sorry`. It lives in the `PhysicsConjectures` library,
deliberately separate from the training-safe `PhysicsSeed` library.

## 1. Poincaré lemma on space-time (open formalisation gap)

`MaxwellLean` (commit 646f7b9) needs two classical facts about smooth fields on space-time
`ℝ × ℝ³`, which are true but **not in Mathlib**; the library therefore assumes them as
hypotheses (`Maxwell.PoincareDiv`, `Maxwell.PoincareCurl` in `MaxwellLean/Heaviside.lean`,
whose docstring says: "These are true on ℝ × ℝ³ (homotopy formula with time as a smooth
parameter) but not available in Mathlib"). They are used in
`Maxwell1873.exists_of_heaviside` (Heaviside's equations ⟹ corrected system) and
`Maxwell1873.potentials_unique_mod_gauge` (potentials unique modulo gauge). Closing these
gaps would make those theorems unconditional. Physlib has the *spatial* versions compiled
(`Space.exists_curl_of_div_zero`, `Space.exists_grad_of_curl_zero` — see seed
phys-sp-16/17), so the missing content is the time-direction integration of the homotopy
formula.

## 2. Conservation laws of Maxwell's equations in media (open physics problem)

Established (compiled, no `sorry`): energy conservation for a homogeneous medium at rest
with constant `μ ≠ 0`, `k ≠ 0` — Poynting's theorem `MaxwellAF.poynting` (seed
phys-em-20), including the conducting-medium Joule term `MaxwellAF.poynting_joule` (seed
phys-em-21).

Open (target 3 of an internal, unpublished scoping study dated
2026-12-17; the "expected answer" below is that study's inference and is **UNVERIFIED**):
for source-free Maxwell equations in a homogeneous, lossless, linear medium with constant
symmetric positive-definite permittivity ε and permeability μ, determine every
translation-invariant conserved quantity that is quadratic in the fields with a density
polynomial in derivatives — equivalently, all polynomial matrix symbols S(k) for which
`∫ û(k)† S(k) û(k) dk` is constant on solutions. Expected answer: for a generic
anisotropic medium the laws are the energy law and its "polynomial in the Maxwell
operator" generalisations (the zilch and optical-chirality family), with extra
helicity-type laws exactly when ε is proportional to μ. Anco and Pohjanpelto classified
all local conservation laws for *vacuum* in flat spacetime (arXiv:math-ph/0108017);
 searches found no extension to anisotropic, bianisotropic or inhomogeneous media, only
case studies such as optical chirality in gyrotropic media (arXiv:1608.02722). Absence
from two searches is weak evidence; an expert check is needed
before claiming novelty. No faithful Lean statement exists yet: the problem needs a
Fourier-symbol algebra for systems of PDEs that neither Mathlib, Physlib nor MaxwellLean
provides, so it is recorded here with its citations rather than as a `sorry` theorem.
-/

namespace PhysicsConjectures

open scoped ContDiff

/-- `[CONJECTURE — open formalisation gap]` Poincaré lemma on space-time, divergence form:
every smooth divergence-free vector field on `ℝ × ℝ × ℝ × ℝ` is the curl of a smooth
vector field. True classically; not in Mathlib; assumed as hypothesis `Maxwell.PoincareDiv`
in MaxwellLean. -/
theorem spacetime_poincare_div : Maxwell.PoincareDiv := by
  sorry

/-- `[CONJECTURE — open formalisation gap]` Poincaré lemma on space-time, curl form: every
smooth curl-free vector field on `ℝ × ℝ × ℝ × ℝ` is the gradient of a smooth scalar. True
classically; not in Mathlib; assumed as hypothesis `Maxwell.PoincareCurl` in MaxwellLean. -/
theorem spacetime_poincare_curl : Maxwell.PoincareCurl := by
  sorry

/-- `[CONSEQUENCE — once the two gaps above are closed]` Unconditional uniqueness of
potentials modulo gauge: this is `Maxwell1873.potentials_unique_mod_gauge` with the
Poincaré-lemma hypothesis discharged. Stated here to mark the dependency; proved from the
(conjectured) lemmas above. -/
theorem potentials_unique_mod_gauge_unconditional (M M' : Maxwell.Maxwell1873)
    (hrest : M.v = 0) (hrest' : M'.v = 0) (hA : M.A.ContDiff ∞) (hA' : M'.A.ContDiff ∞)
    (hB : M'.B = M.B) (hE : M'.E = M.E) :
    ∃ χ : Maxwell.ScalarField, _root_.ContDiff ℝ ∞ χ ∧ M'.A = M.A + Maxwell.grad χ ∧
      Maxwell.grad (M'.Ψ - (M.Ψ - Maxwell.dt χ)) = 0 :=
  Maxwell.Maxwell1873.potentials_unique_mod_gauge spacetime_poincare_curl M M' hrest hrest'
    hA hA' hB hE

end PhysicsConjectures