# Release notes — first public release (preparation)

Status: prepared on a local branch only. No GitHub repository was created, no remote was
added, nothing was pushed.

## Proposed repository

- **Name:** `lean-training-dataset-blueprint`
- **Description (one line):** Blueprint for a Lean 4 theorem-proving and physics dataset:
  schemas, Lean-verified sample records, a Physlib/MaxwellLean physics seed set and a
  source audit. No trained model.
- **Topics:** `lean4`, `mathlib`, `theorem-proving`, `formal-verification`, `dataset`,
  `autoformalization`, `premise-selection`, `physics`, `physlib`, `llm`
- **Licence:** Apache-2.0 (`LICENSE`, copyright "The authors"; attributions in `NOTICE`).

## Included

- `schemas/`: 8 JSON schemas and `sources.yaml` (33 audited sources).
- `data/`: 19 SFT, 3 RL and 1 eval example records plus `data/samples/physics.jsonl`
  (110 records). Every record has provenance and `license_spdx: "Apache-2.0"`.
  Restated upstream statements record the upstream repository, commit and licence.
- `scripts/`: sample generators, schema validator, Lean check files (`scripts/verify/`),
  the `scripts/physics` Lake project (PhysicsSeed, PhysicsConjectures), and
  `scripts/ci/check_no_sorry.py`.
- `logs/verify/`: compiler output used as evidence by the samples (regenerated in the
  portable project layout; paths are relative).
- `docs/`: lane reports (`audit.md`, `physics.md`, `sft_rl.md`), `STATEMENTS.md` (all
  seed theorem names), `docs/evidence/` (API metadata only, with an index).
- `.github/workflows/build.yml`: `sorry` check, schema validation, `lake build` with
  `leanprover/lean-action@v1.7.1` (runs `lake exe cache get`), conjecture build,
  `verify.sh`.

## Changed for the release

- `scripts/physics/lakefile.toml` + `lake-manifest.json`: Physlib is now a git dependency
  (`https://github.com/leanprover-community/physlib`, rev
  `3a61c790632fbb863b1a9a0f42cb9ff83a46af4f`); MaxwellLean is a git dependency on
  `https://github.com/kitdev-ai/maxwell-1865-lean` with the placeholder rev
  `PENDING-MAXWELL-REV` (see open questions). Toolchain stays `leanprover/lean4:v4.36.0`.
- `scripts/physics/setup-packages.sh` is now an optional local speed-up (symlinks existing
  builds); it is not needed for a normal build.
- `scripts/verify/verify.sh` runs every check inside `scripts/physics` instead of
  machine-specific checkouts, and now also runs `eval_sample.lean` (previously not run).
- All absolute local paths, session ids, branch names and host details (RAM, GPU
  occupancy by other jobs) were removed from docs, data, scripts and logs. `AGENTS.md`
  was rewritten without machine-specific setup.
- Record licences: hand-written and synthetic records changed from "no LICENSE file yet"
  to Apache-2.0; MaxwellLean-derived records changed from UNVERIFIED to Apache-2.0 (owner
  decision). MaxwellLean provenance keeps the pre-release commit
  `646f7b91f8cd43c621903f5249804e76947c8c6b` with a note that the public repo is squashed.

## Excluded / removed, and why

- `docs/evidence/readme_*.md` (16 files) and `docs/evidence/hfreadme_*.md` (7 files):
  verbatim copies of third-party READMEs and dataset cards. Their text belongs to the
  respective projects and several have no declared licence (e.g. Goedel-Prover-V2,
  Kimina-Prover-Preview, lp-bench, openai/miniF2F, PutnamBench: none detected by the GitHub
  API; DeepSeek-Prover-V2: NOASSERTION; Goedel-Pset-v1, Lean-STaR: no licence tag).
  Replaced by links in `docs/evidence/README.md`.
- `description` field of `docs/evidence/hf_*.json`: excerpt of the dataset card, replaced
  by a placeholder.
- No third-party dataset rows, proofs or files were ever committed (the audit's downloads
  were kept outside the repo); nothing further needed removing from `data/`.

## Verification done for this release (local)

- `lake build` (PhysicsSeed) and `lake build PhysicsConjectures` with the git lakefile at
  Physlib `3a61c790` and MaxwellLean `646f7b91` (local checkouts linked via
  `setup-packages.sh`, `GIT_ALLOW_PROTOCOL=file`, so nothing was downloaded):
  "Build completed successfully (18666 jobs)" / "(18546 jobs)".
- `bash scripts/verify/verify.sh`: 20 passed, 0 failed (before `eval_sample.lean` was
  added); `eval_sample.lean` compiled separately, exit 0.
- `python3 scripts/validate_samples.py`: "OK: all records valid, 167 checks run".
- `python3 scripts/ci/check_no_sorry.py`: 8 files, 0 hits; it does flag the 5 `sorry`
  lines in `PhysicsConjectures` (sanity check).
- The GitHub workflow itself has **not** been run (no remote).

## Open questions and risks for the owner

1. **MaxwellLean rev placeholder.** Replace `PENDING-MAXWELL-REV` in
   `scripts/physics/lakefile.toml` and `scripts/physics/lake-manifest.json` (both `rev`
   and `inputRev`) with the squashed commit of `kitdev-ai/maxwell-1865-lean`, then run
   `lake update MaxwellLean` or edit the manifest by hand. Until then CI's Lean job fails.
2. **MaxwellLean's own lakefile.** At `646f7b91` it requires Physlib by an absolute local
   path. The published MaxwellLean must require Physlib by git (same rev `3a61c790…`),
   otherwise this project cannot resolve it on CI.
3. **MaxwellLean content drift.** Samples cite `MaxwellLean/Maxwell1865.lean:112` and 50
   declaration names from the pre-release snapshot. If the published squash changes files,
   re-run `lake build` and `verify.sh` and regenerate the samples.
4. **Git history.** The existing history contains the removed README copies, absolute
   local paths, session ids and personal branch names. Publish from a fresh single
   squashed commit (e.g. an orphan branch), not from this history.
5. **Other lanes.** The extraction and eval lanes were still committing on other branches;
   anything merged later needs the same path/licence scan before publishing.
6. **Unpublished internal sources** are cited by name in `docs/physics.md` and two
   conjecture files (a threehdm-stability scoping study, the lean-physics-lib project).
   Claims from them are marked; decide whether to publish them or keep the mentions.
7. **Org name.** `kitdev-ai` (from the MaxwellLean URL) appears in lakefile, NOTICE,
   README and records; confirm it is the intended public owner.
8. **Copyright holder** is "The authors" as requested; add a CITATION.cff with real
   author names later if wanted.
9. During local verification Lake set an `origin` remote on the linked local
   maxwell-lean checkout (its URL did not match the manifest). It was removed again and
   that checkout's HEAD and working tree are unchanged; `setup-packages.sh` now warns
   about this.
