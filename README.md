# Lean training dataset blueprint

A research blueprint for a Lean 4 theorem-proving and physics-reasoning dataset: task
formats, JSON schemas, a source audit of existing open datasets, a small set of
Lean-verified sample records, and a physics seed library built on
[Physlib](https://github.com/leanprover-community/physlib) and MaxwellLean.

**This is not a dataset release and not a model.** No model was trained or fine-tuned.
The repository contains schemas, scripts, documentation and *small* hand-checked samples
that show what a full dataset would look like and how to reproduce it. The intended
consumer is a locally served Qwen4-35B-A3B (FP8, vLLM, one 96 GB-class GPU); the training
part (`docs/sft_rl.md` §7) is a plan only.

## Status: done vs. plan

| Item | Status | Where |
|---|---|---|
| Audit of 33 open Lean 4 datasets, benchmarks and tools (versions, licences, sizes) | done | `docs/audit.md`, `schemas/sources.yaml`, `docs/evidence/` |
| Task formats + JSON schemas (theorem proving, next tactic, premise selection, proof repair, autoformalisation, physics, RL task, eval) | done | `schemas/*.json` (8 schemas), `docs/sft_rl.md` |
| Small verified sample records | done | `data/sft`, `data/rl`, `data/eval`, `data/samples` |
| Lean check files for every sample (21 checks, incl. 11 expected-failure files) | done, passing | `scripts/verify/`, `logs/verify/` |
| Physics seed library (101 compiled theorems, no `sorry`) + conjecture area | done | `scripts/physics/` |
| RL verifier / reward design, conjecture-generation pipeline | design only | `docs/sft_rl.md` §4–6 |
| Extraction from MaxwellLean, physics library, Physlib (partial); Mathlib-scale build | partial; Mathlib-scale plan only | `docs/audit.md`, `docs/sft_rl.md` |
| SFT / RL training on one GPU | plan only (not run) | `docs/sft_rl.md` §7 |

## Current statistics (all from files in this repository)

| Content | Count | Source file(s) |
|---|---|---|
| SFT example records | 19 (theorem proving 4, next tactic 2, premise selection 4, proof repair 4, autoformalisation 3, physics 2) | `data/sft/examples/*.json` |
| RL task records | 3 (conjecture generation) | `data/rl/examples/*.json` |
| Eval records | 1 | `data/eval/examples/*.json` |
| Physics records | 110: 101 proven, 6 conjecture (`sorry`), 3 open problem (no Lean statement) | `data/samples/physics.jsonl` |
| of which proven, restating upstream lemmas | 92 (MaxwellLean 50, Physlib 42) | `upstream` field in `physics.jsonl` |
| of which proven with a new proof | 9 | `proof_kind: "new"` |
| Audited external sources | 33 | `schemas/sources.yaml` |

Reproduce the counts: `python3 scripts/validate_samples.py` (schema + consistency checks)
and the counter snippet in `docs/physics.md` §5.

SFT, RL and eval data are kept in separate directories. Every record carries provenance
(source kind, repository, commit, file, declaration) and a licence (`license_spdx:
"Apache-2.0"` for all records; upstream licences of restated declarations are recorded
alongside).

## Evaluation hygiene and extraction (added 2026-12-18)

- **Held-out eval manifests** (`data/eval/`): miniF2F-test (244), miniF2F-valid (256),
  PutnamBench (672, eval-only by its maintainers' request: no proofs written or published),
  ProofNet-lean4 (372), and a file-level physics holdout from Physlib/MaxwellLean (356
  declarations). PutnamBench and ProofNet share 12 Putnam problems; they are listed in
  `data/eval/pooled_overlaps.json` so pooled scores count each once.
- **Dedup and decontamination** (`scripts/dedup/`): normalised plus MinHash dedup and
  quarantine rules, with self-tests. 0 train-vs-eval contamination found in the compiled
  samples. Details: [`docs/eval_dedup.md`](docs/eval_dedup.md).
- **Lean verification harness** (`scripts/eval/harness_verify.py`): reproduces 354 of 356
  reference proofs (2 documented edge cases).
- **Extraction** (`scripts/extract/`): a custom Lean 4.36 extractor (existing tools do not
  run on 4.36). From MaxwellLean, the physics library and 656 of 872 Physlib files it
  extracted 9,435 declarations, all Lean-verified, with 442,179 tactic-level goal states and
  0 `sorry`. Raw data is not committed (reproduce with `make`); a 200-record sample is in
  `data/samples/`. Details and the Mathlib-scale source options: [`docs/extraction.md`](docs/extraction.md).

## What is proved

All proofs are checked by Lean 4 `v4.36.0` with Mathlib `v4.36.0`.

- **Sample records** (`data/`): each record's Lean statement and gold proof are compiled by
  the check file named in its `verification.check_file` (`scripts/verify/*.lean`). Examples:
  `sample_odd_sq_odd`, `sample_prime_dvd_mul` (restates Mathlib `Nat.Prime.dvd_mul`),
  `sample_ph001_div_B_eq_zero` (restates MaxwellLean `Maxwell1865.div_magneticInduction`),
  `sample_ph002_harmonicWaveX_isExtrema` (restates Physlib
  `Electromagnetism.ElectromagneticPotential.harmonicWaveX_isExtrema`).
- **Physics seed library** (`scripts/physics/PhysicsSeed/`, namespace `PhysicsSeed`):
  101 theorems across 7 files (classical mechanics, dimensional analysis, Maxwell 1865
  electromagnetism, Physlib electromagnetism, Physlib space calculus, quantum information,
  vector calculus). The full list of Lean names, each with the upstream declaration it
  restates, is in [`docs/STATEMENTS.md`](docs/STATEMENTS.md). Headline restated results
  include `PhysicsSeed.seed_poynting` (MaxwellLean `MaxwellAF.poynting`),
  `PhysicsSeed.seed_charge_frozen` (`Maxwell1865Full.charge_frozen`),
  `PhysicsSeed.seed_curl_curl` and `PhysicsSeed.seed_sandwiched_renyi_DPI` (Physlib).
  The 9 new proofs are elementary: `seed_curl_zero`, `seed_div_zero`, `seed_dtV_zero`,
  `seed_cross_self`, `seed_dot_self_nonneg`, `seed_grad_const`,
  `seed_energy_density_nonneg`, `seed_vacuum_gauss`, `seed_wave_speed`.
- **Conjecture area** (`scripts/physics/PhysicsConjectures/`): 6 statements left as `sorry`
  (Poisson-bracket Jacobi identity, space-time Poincaré lemma for div and curl,
  unconditional uniqueness of potentials modulo gauge, Δ(54) and A4 three-Higgs-doublet
  bounded-from-below conjectures). These are **not proved** and are excluded from training
  data by policy and by CI.

### Assumptions and caveats

- Axioms: the axiom check run on six representative seed theorems reports only
  `propext`, `Classical.choice`, `Quot.sound` (`docs/physics.md` §0). It was not run on
  every theorem.
- The physics statements are only as faithful as the upstream definitions in Physlib and
  MaxwellLean. MaxwellLean's own caveat applies: Maxwell's 1865 component equations were
  transcribed from the Wikisource text; see that project's README for the sign check.
- Several hypotheses are explicit (smoothness `ContDiff 2`, `μ ≠ 0`, `k ≠ 0`, fields at
  rest); read each statement in `docs/STATEMENTS.md` / `physics.jsonl` before reuse.
- The autoformalisation samples' informal↔formal fidelity was judged by the authoring
  agent, not by a human reviewer (`fidelity.semantic_check: "llm_judged"`).
- Some literature claims in `docs/physics.md` come from an internal, unpublished scoping
  study and are marked as such (UNVERIFIED where not re-checked).

## Build and reproduce

Requirements: [elan](https://github.com/leanprover/elan) (installs Lean `v4.36.0` from
`scripts/physics/lean-toolchain`), git, Python 3 with `jsonschema`.

```sh
cd scripts/physics
lake exe cache get              # download the Mathlib build cache
lake build                      # PhysicsSeed (training-safe library)
lake build PhysicsConjectures   # conjecture area; `sorry` warnings are expected
./check-no-sorry.sh             # separation policy
cd ../..
python3 scripts/ci/check_no_sorry.py           # no sorry/admit in PhysicsSeed (comments ignored)
bash scripts/verify/verify.sh                  # compile all sample checks (one Lean process at a time)
python3 scripts/make_examples.py               # regenerate data/{sft,rl,eval}/examples
python3 scripts/physics/make-samples.py        # regenerate data/samples/physics.jsonl
python3 scripts/validate_samples.py            # validate every record against schemas/
```

Optional local speed-up: if you already have built checkouts of Physlib and MaxwellLean
at the pinned commits, `PHYSLIB=... MAXWELL=... scripts/physics/setup-packages.sh` symlinks
them into `.lake/packages` so nothing is downloaded or rebuilt.

CI (`.github/workflows/build.yml`) runs the `sorry` check, schema validation, `lake build`
via `leanprover/lean-action`, the conjecture build and `verify.sh`.

## Versions

| Component | Version | Licence |
|---|---|---|
| Lean | `leanprover/lean4:v4.36.0` | Apache-2.0 |
| Mathlib | `v4.36.0` (`fc4f59e577feb1a4956671bc04ac18aaaf8cd842`) | Apache-2.0 |
| Physlib | `3a61c790632fbb863b1a9a0f42cb9ff83a46af4f` | Apache-2.0 |
| MaxwellLean | https://github.com/kitdev-ai/maxwell-1865-lean (pin pending; samples built against pre-release snapshot `646f7b91`) | Apache-2.0 |

## Novelty and prior work

The task formats, verifier design and audit build directly on existing work, which this
repository does not replace: LeanDojo / LeanDojo-v2 (tracing, premise selection),
DeepSeek-Prover V1–V2, Goedel-Prover V1–V2, Kimina-Prover, Lean Workbook, LeanConjecturer
(conjecture generation), miniF2F, ProofNet, PutnamBench, FormalMATH, Herald, VeriSoftBench,
LPBench. See `docs/audit.md` for URLs, versions and licences, and `docs/sft_rl.md` §8 for
paper citations. What is specific to this repository is small: a physics-oriented seed
set on top of Physlib and MaxwellLean (mostly restatements of upstream lemmas), a
conjecture area kept out of training data, and schemas that carry per-record provenance,
licence and compiler evidence. The physics mathematics itself is the work of the Physlib
and MaxwellLean authors.

## Licence

Apache-2.0 (see [`LICENSE`](LICENSE)); third-party attributions in [`NOTICE`](NOTICE).
Restated statements from Mathlib, Physlib and MaxwellLean (all Apache-2.0) keep their
upstream provenance in each record.

## Citation

If you use this blueprint, please cite the upstream projects (Mathlib, Physlib,
MaxwellLean and the works listed above) and this repository:

```bibtex
@misc{lean_training_dataset_blueprint_2026,
  title  = {Lean training dataset blueprint: schemas, verified samples and a physics seed set for Lean 4},
  author = {{The authors}},
  year   = {2026},
  note   = {Research blueprint; no trained model. Lean 4 v4.36.0, Mathlib v4.36.0, Physlib 3a61c790},
  howpublished = {GitHub repository}
}
```

## Contributing

See [`AGENTS.md`](AGENTS.md) for the project rules (no fabricated numbers, every proof
compiled, provenance and licence on every record, SFT/RL/eval kept separate).
