# scripts/physics — physics lane of the Lean training dataset

Lean 4 seed set for physics specialisation and discovery tasks
(target model: Qwen4-35B-A3B, FP8/vLLM; see the repository README).

## Layout

- `PhysicsSeed/` + `PhysicsSeed.lean` — **training-safe** seed library: 101 compiled
  theorem statements (no `sorry`; enforced by `check-no-sorry.sh`). 10 task families:
  vector-calculus-identities, maxwell-1865-vs-modern, charge-conservation,
  poynting-energy, wave-equations, gauge-theory, scalar-field-no-go,
  classical-mechanics, quantum-info, dimensional-analysis.
- `PhysicsConjectures/` + `PhysicsConjectures.lean` — **NOT training data**: open
  conjectures and formalisation gaps, `sorry` allowed, every file marked as such
  (3HDM vacuum stability, space-time Poincaré lemma, Poisson-bracket Jacobi identity).
- `make-samples.py` — regenerates `data/samples/physics.jsonl` from the Lean files.
- `check-no-sorry.sh` — the separation-policy gate.
- `setup-packages.sh` — OPTIONAL local speed-up: symlinks existing Physlib/Mathlib and
  MaxwellLean builds into `.lake/packages` so nothing is downloaded or rebuilt.

## Build

Requires [elan](https://github.com/leanprover/elan); the toolchain
(`leanprover/lean4:v4.36.0`) is picked up from `lean-toolchain`.

```sh
cd scripts/physics
lake exe cache get    # Mathlib build cache (avoids compiling Mathlib)
lake build            # PhysicsSeed (default target)
lake build PhysicsConjectures   # conjecture area; `sorry` warnings expected
./check-no-sorry.sh
```

Optional, if you already have built checkouts at the pinned commits:

```sh
PHYSLIB=/path/to/physlib MAXWELL=/path/to/maxwell-1865-lean ./setup-packages.sh
lake build
```

Dependencies (git, pinned in `lakefile.toml` / `lake-manifest.json`):

| Package | Source | Commit | Licence |
|---|---|---|---|
| Physlib | https://github.com/leanprover-community/physlib | `3a61c790632fbb863b1a9a0f42cb9ff83a46af4f` | Apache-2.0 |
| MaxwellLean | https://github.com/kitdev-ai/maxwell-1865-lean | `9e4533ed83b00f6dd12a44c47940892a81216342` (placeholder; samples built against pre-release snapshot `646f7b91`) | Apache-2.0 |
| Mathlib (via Physlib) | https://github.com/leanprover-community/mathlib4 | `fc4f59e577feb1a4956671bc04ac18aaaf8cd842` (v4.36.0) | Apache-2.0 |

Statements in `PhysicsSeed/` marked `restate` re-state theorems from Physlib or MaxwellLean
and are proved by applying the upstream lemma; each record in `data/samples/physics.jsonl`
names the upstream declaration, repository, commit and licence under `upstream`.

## Known Lean gotchas (cost time today, saved for later lanes)

- `∞` for `ContDiff`/`WithTop ℕ∞` needs `open scoped ContDiff`.
- The cross-product notation `⨯ₑ₃` needs `open scoped Matrix` (its body uses the
  scoped `⨯₃`).
- `π` for `Real.pi` needs `open Real`.
- `lake env lean <file>` only resolves this project's own modules after `lake build`;
  use `lake build` (or build the lib first) when files import each other.
- `λ` is a Lean keyword — use `lam` for identifiers.

Full lane report: `docs/physics.md`. Sample records: `data/samples/physics.jsonl`.