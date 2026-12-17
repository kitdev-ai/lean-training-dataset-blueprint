import Mathlib

/-!
# CONJECTURES — vacuum stability of symmetric three-Higgs-doublet models

**This file is NOT training data.** Every theorem here is an OPEN problem and carries
`sorry`. It lives in the `PhysicsConjectures` library, deliberately separate from the
training-safe `PhysicsSeed` library.

Status of these conjectures (surveyed 2026-12-17; details and evidence tags in
`docs/physics.md`, which itself draws on an internal, unpublished scoping study
of 2026-12-17):

1. **Δ(54).** Jurčiukonis & Lavoura, arXiv:2605.07651 (submitted 8 May 2026; published as
   Phys. Lett. B 880 (2026) 140760 per INSPIRE): *"we conjecture necessary and sufficient
   conditions for the potential to be bounded from below; brute-force minimization of a
   large number of potentials affirms the accuracy of our conjecture."* OPEN.
2. **A4.** Lavoura & Milagre, arXiv:2611.05475 (3 November 2026): necessity of conditions
   (43)–(47) is proved; *"We therefore conjecture that our necessary conditions for BnessFB
   are, in fact, necessary and sufficient."* OPEN.
3. **Z2×Z2.** Jurčiukonis, Lavoura & Milagre, arXiv:2603.23590 (SciPost Phys. Core 9, 041
   (2026)): no necessary and sufficient conditions are known. arXiv:2612.04443 (2 December
   2026) claims an exact finite criterion as an algorithm with at most 30 candidate points,
   and states its checks "do not constitute a formal proof or an independent mathematical
   review". OPEN.

Error history that makes machine checking valuable: Faro & Ivanov (arXiv:1907.01963) showed
conditions checked only along neutral directions can miss unbounded charge-breaking
directions; Ivanov & Vazão (arXiv:2006.00036, JHEP 11 (2020) 104) showed published
conditions stop being sufficient once soft symmetry breaking is added; Buskin & Ivanov
(arXiv:2104.11428) note earlier papers used conflicting A4 conditions. And the two-doublet
analogue is already settled in Lean: Tooby-Smith (arXiv:2603.08139) found a counterexample
to a claimed necessary-and-sufficient 2HDM condition (Maniatis et al. 2006); the compiled
lemma `forall_reduced_exists_not_potentialIsStable` is in Physlib's
`Physlib/Particles/BeyondTheStandardModel/TwoHDM/Potential.lean`.

**Fidelity note.** The Δ(54) invariant maps `(Φ₁, Φ₂, Φ₃) ↦ (N, Q, R, P)` and the eight
explicit linear functionals `λ̂₁,…,λ̂₈` of the couplings are defined in arXiv:2605.07651.
They are deliberately NOT reproduced in this file: transcribing them without the paper's
conventions would risk an unfaithful statement. The conjecture below is a *schema* whose
two parameters stand for those paper objects; the full formalisation replaces them by the
paper's definitions. The potential formula itself (`delta54Potential` below) is transcribed
verbatim from the scoping study's reading of the paper's TeX source.
-/

noncomputable section

namespace PhysicsConjectures

/-- The Δ(54)-symmetric 3HDM quartic potential, per arXiv:2605.07651:

`V₄ = λ₁ N² + λ₂ (R − Q) + 2 λ₃ (Complex.re P − R) + λ₄ Q + 2√3 λ₅ Complex.im P`,

with `λ = (λ₁, …, λ₅)` the quartic couplings (`Fin 5 → ℝ`, 0-based) and `N, Q, R : ℝ`,
`P : ℂ` the Δ(54) invariants of three Higgs doublets. -/
def delta54Potential (lam : Fin 5 → ℝ) (N Q R : ℝ) (P : ℂ) : ℝ :=
  lam 0 * N ^ 2 + lam 1 * (R - Q) + 2 * lam 2 * (Complex.re P - R) + lam 3 * Q +
    2 * Real.sqrt 3 * lam 4 * Complex.im P

/-- `[CONJECTURE — OPEN]` **Δ(54) 3HDM bounded-from-below** (arXiv:2605.07651).

`delta54Reachable` stands for the set of reachable values `(N, Q, R, P)` of the Δ(54)
invariants as the three doublets Φ₁, Φ₂, Φ₃ range over ℂ² × ℂ² × ℂ², and
`delta54LambdaHat` for the paper's eight explicit linear combinations of the couplings.
The paper conjectures: `V₄ ≥ 0` for all field values **iff** all eight combinations are
non-negative. Necessity is the hard analytic direction; the scoping study derives the
paper's ratio bounds (x ≤ 0 Cauchy–Schwarz; x ≥ −1/4 via det G ≤ (tr G / 2)²; q ≤ 1/3 sum
of three squares; 3x + y + 3q ≥ 0 and the ω-triangle inequalities from |A₁₂ + ωᵏA₂₃ +
ω⁻ᵏA₃₁|² ≥ 0) and checks them numerically and in a Lean probe, but the full theorem is
open. UNVERIFIED as a machine-checked statement. -/
theorem delta54_bfb_conjecture
    (delta54Reachable : Set (ℝ × ℝ × ℝ × ℂ))
    (delta54LambdaHat : Fin 8 → (Fin 5 → ℝ) → ℝ) :
    ∀ lam : Fin 5 → ℝ,
      (∀ N Q R : ℝ, ∀ P : ℂ, (N, Q, R, P) ∈ delta54Reachable →
        0 ≤ delta54Potential lam N Q R P) ↔
      ∀ i : Fin 8, 0 ≤ delta54LambdaHat i lam := by
  sorry

/-- `[CONJECTURE — OPEN]` **A4 3HDM bounded-from-below** (arXiv:2611.05475).

For the A4-symmetric quartic potential with couplings Λ₀,…,Λ₄, the paper proves the
necessity of conditions (43)–(47) and conjectures sufficiency ("We therefore conjecture
that our necessary conditions for BnessFB are, in fact, necessary and sufficient";
evidence: 10⁶ random coupling sets compared against numerical minimisation).
`a4Potential`, `a4Reachable` and `a4Conditions` stand for the paper's potential, its
reachable invariant set and its conditions (43)–(47); none is reproduced here (see the
fidelity note above). The scoping study adds a fourth, field-free target: at Λ₄ = 0 the
A4 conditions and the S4 conditions of Ivanov and Vazão define the same set of couplings
(the A4 paper says only that the two methods "are in practice equivalent", numerically
checked). OPEN. -/
theorem a4_bfb_conjecture
    (a4Potential : (ℝ × ℝ × ℝ × ℝ × ℝ) → ℝ × ℝ × ℝ × ℂ → ℝ)
    (a4Reachable : Set (ℝ × ℝ × ℝ × ℂ))
    (a4Conditions : (ℝ × ℝ × ℝ × ℝ × ℝ) → Prop) :
    ∀ Λ : ℝ × ℝ × ℝ × ℝ × ℝ,
      (∀ pt ∈ a4Reachable, 0 ≤ a4Potential Λ pt) ↔ a4Conditions Λ := by
  sorry

/- `[OPEN PROBLEM — no faithful Lean statement yet]` **Z2×Z2 3HDM**: per arXiv:2603.23590
(SciPost Phys. Core 9, 041 (2026)) no necessary and sufficient BFB conditions are known;
the algorithmic criterion of arXiv:2612.04443 is explicitly not a formal proof. There is
nothing faithful to state until a criterion is fixed; this entry records the open problem
with its citations (see `docs/physics.md`). An unfaithful placeholder statement would be
worse than an honest citation, so there is no `sorry` theorem here. -/

end PhysicsConjectures