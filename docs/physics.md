# Physics lane report — Lean 4 training dataset for Qwen4-35B-A3B

Lane: physics (specialisation and discovery tasks). Date: 2026-12-17.
Rules followed: repo `AGENTS.md` (no training; no fabrication; every proof compiled with Lean;
one Lean process at a time; no Mathlib re-download; no modification of the `physlib`/`maxwell-lean`
checkouts).

## 0. What this lane produced

| Artifact | Path | Contents |
|---|---|---|
| Lean seed library (training-safe, **no `sorry`**) | `scripts/physics/PhysicsSeed/` (+ root `PhysicsSeed.lean`) | 101 compiled theorem statements, 7 files, 10 task families |
| Conjecture library (**`sorry` allowed, NOT training data**) | `scripts/physics/PhysicsConjectures/` (+ root) | 6 `sorry` theorems + documented open problems |
| Sample records | `data/samples/physics.jsonl` | 110 records (101 proven, 6 conjecture, 3 open-problem), with provenance |
| Sample generator | `scripts/physics/make-samples.py` | reproducible regeneration of the jsonl from the Lean files |
| No-sorry gate | `scripts/physics/check-no-sorry.sh` | fails the build policy if a proof hole enters `PhysicsSeed/` |
| Build scaffolding | `scripts/physics/lakefile.toml`, `lake-manifest.json`, `lean-toolchain`, `setup-packages.sh` | self-contained Lake project; Physlib and MaxwellLean are pinned git dependencies; `setup-packages.sh` is an optional local speed-up that symlinks existing Physlib/Mathlib builds |

Build (verified, one process, ~minutes). On a fresh machine `lake exe cache get` fetches the
Mathlib build cache and `lake build` clones the pinned dependencies; locally we used the
optional `setup-packages.sh` to reuse existing builds, so nothing was downloaded:

```sh
cd scripts/physics
lake exe cache get           # or (optional) PHYSLIB=... MAXWELL=... ./setup-packages.sh
lake build                   # "Build completed successfully (18666 jobs)"
./check-no-sorry.sh          # "OK: PhysicsSeed/ contains no proof holes"
python3 ../make-samples.py   # regenerate data/samples/physics.jsonl
```

Axiom check on six representative seed theorems (Poynting, charge-frozen, continuity,
curl-curl, sandwiched-Rényi DPI, spatial Poincaré lemma):

```
'PhysicsSeed.seed_poynting' depends on axioms: [propext, Classical.choice, Quot.sound]
'PhysicsSeed.seed_charge_frozen' depends on axioms: [propext, Classical.choice, Quot.sound]
'PhysicsSeed.seed_continuity' depends on axioms: [propext, Classical.choice, Quot.sound]
'PhysicsSeed.seed_curl_curl' depends on axioms: [propext, Classical.choice, Quot.sound]
'PhysicsSeed.seed_sandwiched_renyi_DPI' depends on axioms: [propext, Classical.choice, Quot.sound]
'PhysicsSeed.seed_space_exists_curl_of_div_zero' depends on axioms: [propext, Classical.choice, Quot.sound]
```

No `sorryAx`, no extra axioms — matches the claim in the MaxwellLean README.

## 1. Survey: what physics exists in Lean locally

Versions verified 2026-12-17 with the commands in §5.

### 1.1 Physlib — `https://github.com/leanprover-community/physlib`

- Commit `3a61c790632fbb863b1a9a0f42cb9ff83a46af4f`, `git describe` → `v4.36.0-183-g3a61c790`.
  Licence: **Apache-2.0** (`LICENSE` in the checkout). Toolchain `leanprover/lean4:v4.36.0`
  (`lean-toolchain`), Mathlib `v4.36.0` (rev `fc4f59e577feb1a4956671bc04ac18aaaf8cd842`,
  from `lake-manifest.json`).
- Three libraries in one repo:
  - `Physlib/` — core curated library: **789** `.lean` files. Areas: ClassicalFieldTheory
    (GaugeTheory/GlobalGaugeGroup, GreenOperator, KleinGordon, Local), ClassicalMechanics
    (EulerLagrange, HamiltonianMechanics, HarmonicOscillator, Lagrangian, OrbitalMechanics,
    Pendulum, RigidBody, Scattering, WaveEquation, …), CondensedMatter, Cosmology,
    Electromagnetism (Basic, Charge, Current, Dynamics, Kinematics, PointParticle,
    ThreeDimension/MaxwellEquations, Vacuum/IsPlaneWave+HarmonicWave, …), FluidDynamics,
    LatticeQFT, Mathematics (Calculus, CStarAlgebra, Distribution, LeviCivita, Tensors,
    VariationalCalculus, …), Optics, Particles (incl. `BeyondTheStandardModel/TwoHDM`),
    ProbabilisticTheory, QFT (AnomalyCancellation, QED), QuantumMechanics, Relativity,
    SpaceAndTime (Space/Derivatives: div/curl/grad/Laplacian + Poincaré lemma),
    StatisticalMechanics, StringTheory, Thermodynamics, Units (dimensionful quantities).
  - `PhyslibAlpha/` — rapid-development mirror with lighter review: **957** `.lean` files.
  - `QuantumInfo/` — quantum information library: **81** `.lean` files (Capacity, Channels,
    ClassicalInfo, Entropy, Measurements, Operators, ResourceTheory, States).
- Proof-hole status (raw `grep -rn` counts; see §5): `sorry` — **0** in `Physlib`, **0** in
  `PhyslibAlpha`, **6** mentions in `QuantumInfo`, all inside comments or docstrings
  (checked individually; the two tactic-looking ones are inside a `/- -/` block comment in
  `QuantumInfo/ForMathlib/Misc.lean`). Placeholders: **49** `informal_lemma`, **36**
  `informal_definition`, **348** `TODO` (raw grep incl. comments; the scoping study
  `threehdm-stability/SCOPING.md` reports the more careful counts 46/33/131 at the same
  commit — the difference is comment mentions; both numbers are reported, mine are the
  reproducible ones).
- The whole library is prebuilt locally: `physlib/.lake/build/lib` contains **872** `.olean`
  files (`find ... -name '*.olean' | wc -l`).

Notable compiled results relevant to this lane (all without `sorry`):

- **Maxwell's equations in 3D** derived from the covariant extremality condition:
  `Electromagnetism.ThreeDimension.{gaussLawElectric, gaussLawMagnetic, ampereLaw, faradayLaw}`
  (`Physlib/Electromagnetism/ThreeDimension/MaxwellEquations.lean`).
- **Vacuum plane waves / harmonic waves**: `Electromagnetism/Vacuum/{IsPlaneWave,HarmonicWave}.lean`
  (field–potential relations, uniqueness, derivative identities; NOT yet seeded — extension candidate).
- **Vector calculus on `Space 3`**: `Space.{div,curl,grad}` with linearity lemmas,
  `div_of_curl_eq_zero`, `curl_of_grad_eq_zero`, `curl_of_curl`, `div_cross`, and the
  **spatial Poincaré lemma** `exists_curl_of_div_zero` / `exists_grad_of_curl_zero`
  (`Physlib/SpaceAndTime/Space/Derivatives/{Div,Curl,Grad,Laplacian}.lean`).
- **Hamiltonian mechanics**: Poisson bracket (antisymmetry, Leibniz, canonical relations
  `{q_i,p_j} = δ_ij`) and Hamilton's equations in variational form
  (`Physlib/ClassicalMechanics/HamiltonianMechanics/`). In-code TODO: Jacobi identity
  (see §4.2).
- **Units / dimensional analysis**: `Physlib/Units` (`WithDim`, `IsDimensionallyCorrect`,
  `LTMCTUnitChoices`) with worked examples `E = mc²`, `F = ma`, `s = d/t` and a
  *negative* example `E = mc` (not dimensionally correct).
- **QuantumInfo**: von Neumann entropy facts (`Sᵥₙ_nonneg`, `Sᵥₙ_le_log_d`,
  `Sᵥₙ_of_pure_zero`), **sandwiched Rényi data-processing inequality**
  (`sandwichedRenyiEntropy_DPI`, following Frank–Lieb and Leditzky–Rouzé–Datta), and the
  **generalized quantum Stein's lemma** (`QuantumInfo/ResourceTheory/SteinsLemma.lean`,
  2,123 lines per SCOPING.md — not re-verified here) following Hayashi–Yamasaki.
- **2HDM vacuum stability counterexample**: `forall_reduced_exists_not_potentialIsStable`
  in `Physlib/Particles/BeyondTheStandardModel/TwoHDM/Potential.lean:887` — the compiled
  counterexample to a claimed necessary-and-sufficient stability condition (Tooby-Smith,
  arXiv:2603.08139; per SCOPING.md the first non-trivial error in a physics paper found by
  formalisation). **There is no three-Higgs-doublet model anywhere in Physlib** — verified
  directly: `grep -ril "threehdm\|3hdm\|three-Higgs\|three Higgs" Physlib PhyslibAlpha
  QuantumInfo` returns exactly one file, and its only hit is the unrelated docstring phrase
  "three Higgs generators" (a Standard Model gauge-generator comment,
  `PhyslibAlpha/.../MassWeight/GaugeWeight.lean:278`).

### 1.2 MaxwellLean — `maxwell-lean` (this team's project, https://github.com/kitdev-ai/maxwell-1865-lean)

- Commit `646f7b91f8cd43c621903f5249804e76947c8c6b`, 6 commits, toolchain `v4.36.0`,
  depends on Physlib `3a61c790` by path.
- **Licence: Apache-2.0**, declared by its owner for the public release (at research time the
  checkout had no `LICENSE` file). Recorded in `physics.jsonl` provenance.
- Content: formalisation of J. C. Maxwell, *A Dynamical Theory of the Electromagnetic Field*
  (1865), Part III, in Maxwell's component notation — all twenty general equations, groups
  (A)–(H), plus the corrected (1873-sign) system and its equivalence with Heaviside's four
  equations. **167** `theorem`/`lemma` declarations
  (`grep -c "^theorem\|^lemma" MaxwellLean/*.lean` summed). README claims no `sorry`, no new
  axioms; my axiom checks on the seeded theorems agree (§0). Source caveat from the README:
  the 1865 component equations are transcribed from the Wikisource text and **not yet
  checked against the Phil. Trans. scan** (affects signs in (F)/(G)).
- Main compiled results (full table in the MaxwellLean README): `div B = 0`; Faraday
  (rest + moving + component form); 1865-sign charge freezing `Maxwell1865Full.charge_frozen`;
  1873-sign continuity theorem `Maxwell1873.continuity`; gauge invariance (`curl_gauge`,
  `emf_gauge_invariant`, gauge actions on all four structures); Poynting's theorem
  `MaxwellAF.poynting` and the Joule-sign result `poynting_joule`; wave equation `wave_H`;
  Heaviside equivalence both ways (converse conditional on Poincaré lemma hypotheses);
  potentials unique modulo gauge (conditional); 32-sign-assignment dichotomy
  (`card_consistent`, `sign_dichotomy`); extended-electrodynamics scalar-mode no-go
  (`lorenzScalar_eq_zero`, `lorenzScalar_stays_zero`, `scalarEnergy_indefinite`);
  non-vacuity (`Examples.lean`).

### 1.3 lean-physics-lib — local, unpublished (this team's project)

- Toolchain `v4.36.0`. Contains exactly one compiled theorem:
  `PhysicsLib.kineticEnergy_nonneg` (`PhysicsLib/Basic.lean`, kinetic energy `mv²/2 ≥ 0`),
  catalogued in its `CATALOG.md`. **Licence: not declared** (no LICENSE file). Essentially
  empty; an available growth area, not a seed source yet.

### 1.4 threehdm-stability — internal, unpublished scoping study (citation source)

- `SCOPING.md` (2026-12-17) ranks research targets and collects the 3HDM conjecture
  citations used in §4.2 below. Its evidence tags ([source read]/[abstract]/[snippet]/
  [unverified]) are preserved in my citations; I did not re-verify its literature claims.

## 2. Task families (the seed set's coverage)

Concrete families, with seed counts from `data/samples/physics.jsonl`
(`python3 - <<'EOF' ... Counter ... EOF`, §5):

| Family | Seeds | Representative statements |
|---|---|---|
| `vector-calculus-identities` | 40 | `div curl = 0`, `curl grad = 0`, `curl curl A = grad div A − ∇²A`, `div(u×w) = w·curl u − u·curl w`, `∂(u·u)/∂t = 2u·∂u/∂t`, product rule, linearity; Physlib `Space` versions + spatial Poincaré lemma |
| `maxwell-1865-vs-modern` | 18+4 | Maxwell's (A)–(H) component and vector forms; `B = curl A`; `E = v×B − ∂A/∂t − ∇Ψ`; 1865 vs 1873 sign in (G); Physlib's covariant-derived 3D Maxwell equations |
| `charge-conservation` | 7 | 1865 signs freeze charge (`div J = 0 ∧ ∂e/∂t = 0`); 1873 sign ⇒ continuity theorem; component continuity; sign dichotomy; 16-of-32 consistent sign assignments |
| `poynting-energy` | 3 | Poynting's theorem; Joule-sign anomaly (`poynting_joule`); energy density non-negativity (new) |
| `wave-equations` | 2 | `∇²H = (4πμ/k) ∂²H/∂t²` in non-conducting media; Maxwell's wave speed `V² = k/4πμ` (new corollary via `Real.sq_sqrt`) |
| `gauge-theory` | 6 | `curl(A+∇χ) = curl A`; Art. 616 shift; full gauge invariance of (D); fields gauge-invariant; Heaviside descends to gauge classes; uniqueness mod gauge (conditional) |
| `scalar-field-no-go` | 4 | `□C = μ₀(∂ρ/∂t + div J)` anomaly equation; uniqueness (energy method); "antennas cannot radiate the scalar mode"; indefinite scalar energy |
| `classical-mechanics` | 10 | Poisson bracket algebra; canonical relations; evolution as Poisson bracket; Hamilton's equations (variational form) |
| `quantum-info` | 5 | von Neumann entropy nonnegativity / bounds / pure-state vanishing; sandwiched Rényi DPI |
| `dimensional-analysis` | 6 | `E=mc²`, `F=ma`, `s=d/t` dimensionally correct; `E=mc` not; SI instance with `c = 299792458`; unit-system independence |

Difficulty grading (from the seed docstrings; counts via the jsonl): **tier 1** (definitions,
elementary algebra): 34; **tier 2** (standard textbook identities and derived laws): 49;
**tier 3** (research-level, long compiled proofs referenced): 18. Of the 101 proven seeds,
**9 are new proofs written for this lane** (e.g. `seed_wave_speed`, `seed_energy_density_nonneg`,
`seed_vacuum_gauss`, the six tier-1 vector-calculus basics) and **92 are restatements** of
compiled MaxwellLean/Physlib theorems (each carries its upstream declaration name and
provenance in the jsonl). All 101 type-check with `lake build PhysicsSeed`; the task minimum
was 50 statements with ≥10 fully compiled proofs.

## 3. Training / eval separation (hard policy)

- `PhysicsSeed/` (training-safe): no `sorry`, no `admit`, no `native_decide` — enforced by
  `scripts/physics/check-no-sorry.sh` (patterns target proof terms, not docstring prose).
- `PhysicsConjectures/` (NOT training data): every file carries the header "This file is NOT
  training data"; every `sorry` theorem is tagged `[CONJECTURE — OPEN]` or
  `[OPEN — formalisation gap]` in its docstring. The checker requires that marker.
- `data/samples/physics.jsonl` marks every record with `split_hint`: proven records → `sft`
  (downstream lanes decide SFT/RL/eval splits); conjecture/open records →
  `conjecture-generation (NEVER data/sft)`.

## 4. Established results vs. open conjectures

### 4.1 Established (compiled, axiom-clean)

Everything in `PhysicsSeed/`. Headlines:

1. **Maxwell 1865 vs modern**: from the 1865 component equations — `div B = 0`, Faraday
   (rest/moving/component), `B = curl A`, `E = v×B − ∂A/∂t − ∇Ψ`; the 1865 charge signs are
   *inconsistent* (they freeze charge: `div J = 0`, `∂e/∂t = 0`), while the 1873 sign
   `e = div D` makes continuity a theorem; exactly 16 of 32 sign assignments are
   charge-consistent; corrected system ⟺ Heaviside's four equations (converse conditional
   on Poincaré-lemma hypotheses). Source: MaxwellLean @ `646f7b9` (licence UNVERIFIED, §1.2;
   primary source: Maxwell 1865, Wikisource transcription — scan not yet checked).
2. **Vector-calculus identities** in both the Maxwell-component and Physlib `Space 3`
   formulations, including the spatial Poincaré lemma (div-free ⇒ curl of a potential;
   curl-free ⇒ gradient). Source: MaxwellLean + Physlib @ `3a61c790` (Apache-2.0).
3. **Gauge invariance**: `A ↦ A + ∇χ`, `Ψ ↦ Ψ − ∂χ/∂t` leaves all physical fields fixed;
   potentials unique modulo gauge (conditional). Source: MaxwellLean `Gauge.lean`,
   `Heaviside.lean`.
4. **Poynting/energy + waves + scalar no-go** (§2 rows). Source: MaxwellLean.
5. **Quantum info**: von Neumann entropy basic facts; sandwiched Rényi DPI; (context: the
   generalized quantum Stein's lemma is fully formalised in Physlib QuantumInfo).
   Source: Physlib/QuantumInfo @ `3a61c790` (Apache-2.0).
6. **2HDM stability counterexample** (established, in Physlib, not re-seeded):
   `forall_reduced_exists_not_potentialIsStable` — Tooby-Smith, arXiv:2603.08139
   (per SCOPING.md [abstract]; the Lean lemma verified present at
   `Physlib/Particles/BeyondTheStandardModel/TwoHDM/Potential.lean:887`).

### 4.2 Open conjectures and gaps (with citations; all marked in `PhysicsConjectures/`)

1. **Δ(54) 3HDM bounded-from-below** — Jurčiukonis & Lavoura, arXiv:2605.07651 (submitted
   8 May 2026; Phys. Lett. B 880 (2026) 140760 per INSPIRE, as reported in SCOPING.md
   [source read]): "we conjecture necessary and sufficient conditions for the potential to
   be bounded from below". Schema formalisation in
   `PhysicsConjectures/ThreeHDM.lean` (`delta54_bfb_conjecture`, `sorry`); the potential
   formula `V₄ = λ₁N² + λ₂(R−Q) + 2λ₃(Re P − R) + λ₄Q + 2√3 λ₅ Im P` is transcribed there,
   but the paper's invariant maps and the eight `λ̂` functionals are deliberately NOT
   reproduced (fidelity risk) — the Lean statement takes them as parameters.
2. **A4 3HDM** — Lavoura & Milagre, arXiv:2611.05475 (3 Nov 2026): necessity proved,
   sufficiency conjectured. Schema in the same file (`a4_bfb_conjecture`, `sorry`).
   Related field-free target: A4-vs-S4 equivalence at Λ₄ = 0 (numerically checked in the
   paper only).
3. **Z2×Z2 3HDM** — arXiv:2603.23590 (SciPost Phys. Core 9, 041 (2026)): no necessary and
   sufficient conditions known; arXiv:2612.04443 claims an algorithmic criterion whose
   checks "do not constitute a formal proof or an independent mathematical review".
   Recorded as an open-problem record (no faithful Lean statement possible yet).
   Error history motivating formal checks: arXiv:1907.01963, arXiv:2006.00036 (JHEP 11
   (2020) 104), arXiv:2104.11428 (all via SCOPING.md [snippet]).
4. **Maxwell conservation laws in media** — open physics problem (SCOPING.md target 3):
   classify translation-invariant conserved quantities quadratic in the fields for
   source-free Maxwell in a homogeneous lossless linear medium with constant symmetric
   positive-definite ε, μ. Expected answer (energy + "polynomial in the Maxwell operator"
   laws — zilch/optical-chirality family; extra helicity laws iff ε ∝ μ) is an
   **UNVERIFIED inference** of the scoping study. Vacuum classification exists: Anco &
   Pohjanpelto, arXiv:math-ph/0108017 [snippet via SCOPING.md]; no anisotropic extension
   found in two searches [weak evidence; expert check needed].
   Established special case that IS compiled: Poynting energy balance in a homogeneous
   conducting medium at rest (seed phys-em-20/21).
5. **Poincaré lemma on space-time `ℝ × ℝ³`** — open *formalisation* gap: true classically
   (homotopy formula with time as parameter) but not in Mathlib; MaxwellLean assumes it as
   `PoincareDiv`/`PoincareCurl` (docstring of `Heaviside.lean`). Stated as
   `spacetime_poincare_div`/`spacetime_poincare_curl` (`sorry`) in
   `PhysicsConjectures/MaxwellMedia.lean`, with the conditional uniqueness theorem
   `potentials_unique_mod_gauge_unconditional` marked as its consequence. The *spatial*
   versions are compiled in Physlib (seed phys-sp-16/17).
6. **Jacobi identity for Physlib's Poisson bracket** — open in-code TODO
   (`PoissonBracket.lean:78` @ `3a61c790`: "Add the Jacobi identity for `poissonBracket`").
   Stated as `poissonBracket_jacobi` (`sorry`) in `PhysicsConjectures/ClassicalMechanics.lean`.
7. **Second law of quantum resource theories** — open: optimal asymptotic conversion rate
   equals the ratio of regularised relative entropies of resource (Theorem 2 of
   Hayashi–Yamasaki, arXiv:2408.02722; wording = SCOPING.md paraphrase). The generalized
   Stein's lemma is formalised (Physlib QuantumInfo); the second law is listed as future
   work there (arXiv:2510.08672 [abstract via SCOPING.md]); the 2010 proof had a gap found
   in 2022 (arXiv:2205.02813 [snippet]). Recorded as an open-problem record; no faithful
   Lean statement without the missing QRT machinery (asymptotically non-generating
   operations, robustness measures — per SCOPING.md).

## 5. Commands run (for every number in this report)

Run 2026-12-17 from the repo root unless noted.

```sh
# versions / commits / licences
cat <physlib>/lean-toolchain          # leanprover/lean4:v4.36.0
git -C <physlib> log -1 --format='%H %cd'
  # 3a61c790632fbb863b1a9a0f42cb9ff83a46af4f Thu Dec 17 10:39:42 2026 +0000
git -C <physlib> describe --tags     # v4.36.0-183-g3a61c790
git -C <maxwell-lean> log -1 --format='%H %cd'
  # 646f7b91f8cd43c621903f5249804e76947c8c6b Thu Dec 17 20:25:45 2026 +0530
git -C <maxwell-lean> log --oneline | wc -l   # 6
head -1 scripts/physics/lake-manifest.json
  # mathlib rev fc4f59e577feb1a4956671bc04ac18aaaf8cd842, inputRev v4.36.0
ls <physlib>/LICENSE                 # Apache-2.0 text
ls <maxwell-lean>/LICENSE*           # (none at research time; owner later declared Apache-2.0)
ls <lean-physics-lib>/LICENSE*       # (none — UNVERIFIED)

# file / hole counts
find <physlib>/Physlib -name '*.lean' | wc -l          # 789
find <physlib>/PhyslibAlpha -name '*.lean' | wc -l     # 957
find <physlib>/QuantumInfo -name '*.lean' | wc -l      # 81
grep -rn 'sorry' Physlib --include='*.lean' | wc -l                          # 0
grep -rn 'sorry' PhyslibAlpha --include='*.lean' | wc -l                     # 0
grep -rn 'sorry' QuantumInfo --include='*.lean'                              # 6, all in comments
grep -rn 'informal_lemma' Physlib PhyslibAlpha QuantumInfo --include='*.lean' | wc -l   # 49
grep -rn 'informal_definition' ... | wc -l                                   # 36
grep -rn 'TODO' ... | wc -l                                                  # 348
find <physlib>/.lake/build/lib -name '*.olean' | wc -l # 872
grep -c '^lemma\|^theorem' <physlib>/Physlib/Electromagnetism/Vacuum/{IsPlaneWave,HarmonicWave,Constant}.lean  # 20 / 23 / 8
grep -ril "threehdm\|3hdm\|three-Higgs\|three Higgs" Physlib PhyslibAlpha QuantumInfo  # one file, one unrelated docstring hit
grep -c "^theorem\|^lemma" <maxwell-lean>/MaxwellLean/*.lean  # summed: 167

# builds and checks (in scripts/physics)
./setup-packages.sh && lake build          # "Build completed successfully (18666 jobs)"
./check-no-sorry.sh                        # OK
# axiom check via a scratch file run with `lake env lean` (output in §0)

# jsonl statistics
python3 scripts/physics/make-samples.py    # "110 records (101 proven, 9 conjecture/open)"
python3 - <<'EOF'  # tier / family / new-vs-restate counters over the jsonl
import json, collections
recs = [json.loads(l) for l in open('data/samples/physics.jsonl')][1:]
prov = [r for r in recs if r['status']=='proven']
print(collections.Counter(r['difficulty_tier'] for r in prov))   # {1:34, 2:49, 3:18}
print(collections.Counter(r['proof_kind'] for r in prov))        # {new:9, restate:92}
print(collections.Counter(r['family'] for r in prov))            # table in §2
EOF
```

## 6. UNVERIFIED items

- **MaxwellLean licence**: resolved for the public release (Apache-2.0, per its owner).
- **Maxwell 1865 transcription**: component equations transcribed from Wikisource, not
  checked against the Phil. Trans. scan (MaxwellLean README's own caveat; affects signs in
  (F)/(G), which drive `charge_frozen`/`poynting_joule` interpretations).
- **3HDM/A4/Z2×Z2 citation details** (journal refs, quotes, INSPIRE counts): taken from
  `threehdm-stability/SCOPING.md` with its evidence tags; I did not re-fetch the papers.
- **Anco–Pohjanpelto coverage claim** ("no anisotropic extension found"): two searches only,
  via SCOPING.md; weak evidence, expert check needed.
- **QRT second-law wording**: paraphrase of Hayashi–Yamasaki Thm 2 via SCOPING.md.
- **Stein's lemma line count (2,123)**: cited from SCOPING.md, not re-measured.
- The `informal_lemma`/`TODO` counts differ from SCOPING.md's (49/36/348 raw vs 46/33/131
  careful); both reported, raw grep is the reproducible number.

## 7. Open questions for the coordinator

1. **Licence for MaxwellLean/lean-physics-lib**: MaxwellLean is now Apache-2.0 (owner
   decision for the public release); 50 of the 101 proven seeds restate it directly and the
   9 new proofs also live in its framework. lean-physics-lib is unpublished and unused.
2. **Split policy**: proven seeds are tagged `split_hint: sft`; conjecture/open records
   `conjecture-generation (NEVER data/sft)`. Should conjecture-generation samples also get
   an RL/eval variant (e.g. statement → generate conjecture), or stay out of all splits?
3. **Plane waves**: Physlib's `Electromagnetism/Vacuum/{IsPlaneWave,HarmonicWave,Constant}.lean`
   carry 20 + 23 + 8 = 51 `lemma`/`theorem` declarations
   (`grep -c '^lemma\|^theorem'` on each file at `3a61c790`) — a ready source of more
   compiled seeds (uniqueness of wave decomposition, dispersion relations, static fields);
   not seeded in this lane's time budget. Want a follow-up?
4. **Δ(54) formalisation**: the scoping study estimates 2–3 person-weeks to turn the
   Δ(54) conjecture into a theorem, with a Lean probe already done. If the dataset team
   wants a *proved* (not conjectured) 3HDM sample, that is the highest-value target —
   but it is research work beyond this lane's brief.
5. **PhyslibAlpha**: I did not seed from `PhyslibAlpha` (lighter-review mirror; 957 files).
   If the dataset wants volume over curation, it is the largest remaining local source.

## 8. Reproducibility notes

- The `scripts/physics` project pins Physlib (`3a61c790…`) and MaxwellLean (`646f7b91…`)
  as **git dependencies** (`lakefile.toml`, `lake-manifest.json`); a fresh machine runs
  `lake exe cache get && lake build`. The research builds used local checkouts at the same
  commits; `setup-packages.sh` (optional) reproduces that by symlinking existing builds.
- `SCOPING.md` (threehdm-stability) and lean-physics-lib are internal, unpublished sources;
  claims taken from them are marked as such and are not independently verified here.
- `data/samples/physics.jsonl` is regenerated deterministically by
  `python3 scripts/physics/make-samples.py` (the `_meta` line carries toolchain,
  upstream commits and the build command).
- Known lean-toolchain wrinkle discovered while building: the `∞` notation for
  `ContDiff`/`WithTop` needs `open scoped ContDiff` (and `⨯ₑ₃` needs `open scoped Matrix`)
  in downstream files — recorded here so later lanes don't lose time on it.