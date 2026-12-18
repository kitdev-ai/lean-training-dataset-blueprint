# eval_dedup lane — evaluation sets, dedup/decontamination, metrics, harness

Lane owner: worker `stargazer` (session 645a6db1), task `task_a51842a36039`.
Date: 2026-12-17. Toolchain for all Lean checks: `leanprover/lean4:v4.36.0`
via `ELAN_HOME=../maxwell-lean/.elan`.

Every number below comes from a command shown in this file or from a cited
source. Things I could not verify are marked **UNVERIFIED**.

Deliverables produced by this lane:

```
schemas/sample.schema.json            record schema (provenance REQUIRED, fail-closed)
scripts/dedup/lean_stmt.py            extraction/normalisation/hashing/MinHash library
scripts/dedup/test_lean_stmt.py       unit tests (42 checks, all pass)
scripts/dedup/extract_eval.py         builds all eval manifests + physics split
scripts/dedup/dedup_report.py         exact/squash/near duplicate report
scripts/dedup/decontaminate.py        train-vs-eval decontamination (rules R1–R6)
scripts/dedup/selftest_decontaminate.py  fixture self-test: every rule fires
scripts/dedup/validate_records.py     JSON-schema validation of all records
scripts/dedup/make_samples.py         Lean-verified sample candidate generator
scripts/dedup/make_pooled_overlaps.py PutnamBench<->ProofNet pooled-overlap file
scripts/eval/harness_verify.py        Lean verification harness (append mode) + self-check
data/eval/*.jsonl                     eval manifests (1,900 records) + 356 reference proofs + split + report
data/eval/pooled_overlaps.json        12 shared Putnam problems (count-once-when-pooling list)
data/eval/harness/                    self_check.json (faithfulness run results)
data/samples/                         34 candidate records + verification log
docs/eval_dedup.md                    this file
```

---

## (a) Held-out evaluation sets

### Selection and splits

| eval_set | source (repo @ commit) | licence | upstream toolchain | records | split definition |
|---|---|---|---|---|---|
| `miniF2F-test` | [google-deepmind/miniF2F](https://github.com/google-deepmind/miniF2F) @ `f0a20e14c1eeccd859d51bb4c2b3ee487889c303` | Apache-2.0 (`LICENSE`) | v4.27.0 | **244** | upstream frozen `test` split (`MiniF2F/Test.lean`), used as-is |
| `miniF2F-valid` | same | Apache-2.0 | v4.27.0 | **256** | upstream `valid` split (`MiniF2F/Valid.lean`); dev/early-stopping use only, decontaminated against like test |
| `putnambench-lean4` | [trishullab/PutnamBench](https://github.com/trishullab/PutnamBench) @ `5fb50bbcdc24954889e571005dee91c199384360` (`lean4/`) | Apache-2.0 (`lean4/LICENSE`) | v4.33.1 | **672** | no upstream split — the whole set is held out (one file per problem, years 1962–2025) |
| `proofnet-lean4` | [rahul3613/ProofNet-lean4](https://github.com/rahul3613/ProofNet-lean4) @ `6deae98b38954dadf732746d023e8be65c56f246` | MIT (`LICENSE`) | v4.20.0 | **372** of 374 JSONL lines | no upstream split — whole set held out; 2 lines malformed upstream (below) |
| `physics-eval` | local checkouts: [leanprover-community/physlib](https://github.com/leanprover-community/physlib) @ `3a61c790632fbb863b1a9a0f42cb9ff83a46af4f` (tag `v4.36.0-183`, Apache-2.0) + [kitdev-ai/maxwell-1865-lean](https://github.com/kitdev-ai/maxwell-1865-lean) @ `646f7b91f8cd43c621903f5249804e76947c8c6b` (Apache-2.0) | Apache-2.0 | v4.36.0 | **356** decls in 8 files | **file-level holdout** (rule below) |

Counts are from `python3 scripts/dedup/extract_eval.py` (stdout is the JSON
stats; re-run to reproduce). Cross-checks against upstream claims:

- miniF2F-test: 244 = the 244 Lean statements claimed in the
  [openai/miniF2F README](https://github.com/openai/miniF2F) (v1 frozen Aug
  2021) and Table 1 of arXiv:2109.00110. ✓
- PutnamBench: 672 Lean files = README's "Lean 4 | 672". ✓ (paper
  arXiv:2407.11214 reported 640 at submission time; problems were added
  since — the repo is the source of truth.)
- ProofNet: original Lean 3 set is 371 examples
  ([zhangir-azerbayev/ProofNet](https://github.com/zhangir-azerbayev/ProofNet),
  MIT, arXiv:2302.12433); its README says to use a Lean 4 port. The port we
  use has 374 JSONL lines; 372 parse; **2 lines are malformed upstream**:
  `Ireland_Rosen_exercise_2_4` and `Ireland_Rosen_exercise_4_11` (binder
  text truncated, e.g. `(f_a := sorry` with no type). Listed by
  `extract_eval.py` under `unparsed`. **UNVERIFIED**: whether the DeepSeek
  port inside deepseek-ai/DeepSeek-Prover-V1.5 has these fixed (not checked;
  repo not cloned).

### Physics eval: file-level holdout rule (mechanical, no cherry-picking)

`scripts/dedup/extract_eval.py` applies:

- **Physlib**: for each domain in {ClassicalMechanics, QuantumMechanics,
  Electromagnetism, Relativity, Cosmology}, hold out the file with the most
  parsed declarations (ties: lexicographically first path).
- **MaxwellLean**: hold out the top 3 files by parsed declarations (ties:
  lexicographic).

Resulting held-out files (from `data/eval/physics_split.json`):

```
MaxwellLean/Maxwell1865Full.lean                            28 decls
MaxwellLean/PhyslibBridge.lean                              58 decls
MaxwellLean/VectorIdentities.lean                           28 decls
Physlib/ClassicalMechanics/DampedHarmonicOscillator/Basic.lean  55
Physlib/Cosmology/FLRW/Basic.lean                           24
Physlib/Electromagnetism/Kinematics/EMPotential.lean        40
Physlib/QuantumMechanics/Operators/SpectralTheory/Basic.lean 60
Physlib/Relativity/Tensors/Basic.lean                       64
```

One parsed declaration is skipped as eval-incompatible:
`Physlib/Relativity/Tensors/Basic.lean::actionP` is an
`instance actionP : MulAction G (Pure S c) where smul g p := ...` — the
`where`-clause is proof syntax that the lexical extractor cannot split from
the statement (reported under `skipped_where_syntax`). Hence 357 parsed − 1
skipped = **356** eval records. The same rule applies to training samples
(`make_samples.py`), which is why the BoltzmannConstant sample pair is
`positiveRealUnitCore_val`/`val_pos` instead.

**Import isolation.** A training candidate file must not *transitively
import* any held-out file (otherwise its proofs could use held-out
definitions/lemmas — lemma leakage). The extractor computes the import DAG
(`lean_stmt.transitive_imports`, static `import` scan — no Lean process) and
excluded **6 MaxwellLean files** from the training-candidate pool:
`Examples.lean`, `ExtendedElectrodynamics.lean`, `Gauge.lean`,
`Heaviside.lean`, `ScalarNoGo.lean`, `SignAssignments.lean` (each imports at
least one held-out file; full list in `physics_split.json` →
`import_violations_excluded`). Remaining training-candidate pool: **787
files**. No Physlib file was excluded by this rule (the held-out Physlib
files are not imported by other Physlib files in the pool — plausible since
they are leaf result files; the check ran and found nothing).

Statement-level decontamination (§b) is applied *on top of* file-level
isolation; the two are independent layers.

### Known cross-benchmark overlap (real, measured — CORRECTED to 12)

The first lane run reported **3** PutnamBench↔ProofNet overlaps, found by
full-statement jaccard ≥ 0.75. That was an **undercount**: PutnamBench and
ProofNet formalise the *same* Putnam problem with different binder names and
equivalent-but-distinct Lean encodings, which depresses text jaccard below
the bar. The robust key is the problem identity itself — PutnamBench names
decls `putnam_YYYY_xN`, ProofNet names theirs `Putnam_exercise_YYYY_xN` —
and every shared id was additionally verified to have matching natural-language
statements (informal cross-check, 2026-12-18).

`data/eval/pooled_overlaps.json` (generated by
`python3 scripts/dedup/make_pooled_overlaps.py`) lists **all 12 shared
problems**:

```
1998_a3 (exact stmt-hash match)   1998_b6   1999_b4   2000_a2
2001_a5   2010_a4   2014_a5   2017_b3   2018_a5   2018_b2   2018_b4   2020_b5
```

ProofNet contains exactly 12 Putnam problems; all 12 are in PutnamBench
(0 ProofNet Putnam ids absent from PutnamBench). Type-only jaccard ranges
0.52–1.00; only 1998_a3 has an equal full-statement hash.

Consequence: per-set scores on PutnamBench and ProofNet are **not
independent**. **Decision (coordinator, 2026-12-18): keep the overlaps in
both benchmarks, but count each problem only once when pooling scores across
the two sets, and list them in a pooled-overlap file.** That file is
`data/eval/pooled_overlaps.json`; the pooled scoring routine must
de-duplicate on it. (The coordinator's decision referenced "the 3 overlaps";
the verified count is 12 — the file and this section carry the correction and
the evidence. This is also why neither set may be used as training data.)

### HARD RULE — PutnamBench is eval-only

**PutnamBench is evaluation-only. Never write or publish a formal proof for
any PutnamBench problem, and the RL lane must exclude PutnamBench statements
from all training/reward data.** This is the benchmark's own rules of
engagement (their README asks contributors not to write proofs for their
problems to avoid contamination) made binding for this dataset. Concretely:

- No SFT/RL sample, reward signal, or generated proof may be derived from a
  `putnambench-lean4` statement (the 672 `putnam_*` decls). Decontamination
  (R2–R5) already quarantines any training record whose statement matches a
  PutnamBench statement; this rule additionally forbids *creating* such
  records in the first place.
- The 12 PutnamBench↔ProofNet overlaps above must not be used to launder a
  PutnamBench problem into training via ProofNet either — they are held out
  on both sides.
- If a future lane needs Putnam-style competition proofs for training, it
  must source them from a different benchmark and document the separation.

---

## (b) Dedup & decontamination

### Pipeline

```
lean source / JSONL
   │  scripts/dedup/lean_stmt.py        lexical decl extraction (comments
   │                                    stripped, string-aware, depth-tracked)
   ▼
records {binders, type_text, informal, provenance{...}, hashes{...}}
   │  scripts/dedup/extract_eval.py     → data/eval/*.jsonl (+physics_split.json)
   │  scripts/dedup/make_samples.py     → data/samples/*.jsonl (Lean-verified)
   ▼
   ├─ scripts/dedup/dedup_report.py     within/across-set duplicate report
   ├─ scripts/dedup/decontaminate.py    train-vs-eval quarantine (R1–R6)
   └─ scripts/dedup/validate_records.py schema validation
```

### Hashing design (and one real bug it caught)

Normalisation: Unicode NFC, comments removed, whitespace collapsed, ASCII
lowercased. Per record:

- `type_sha256` — normalised statement **type** only.
- `stmt_sha256` — normalised **binders + type** (the statement minus its
  name). **This is the auto-removal key.**
- `*_squash` variants — same with all whitespace removed (formatting-only
  variants).
- `decl_sha256` — name + binders + type (exact "same declaration").

Near-duplicates: token shingles (k=3; tokens = ASCII alnum runs plus every
other non-whitespace character, so operators `+ - =` are tokens) with exact
Jaccard/containment at this corpus size, and a deterministic pure-stdlib
MinHash (128 permutations, `sha256(i‖shingle)`, no Python `hash()`) for
scale. Thresholds: Jaccard ≥ 0.75 quarantine; containment ≥ 0.90 **only if**
the smaller shingle set has ≥ 8 shingles (tiny fragments inside big
statements are review-only noise).

**Why stmt-level, not type-level:** the first run of this pipeline hashed
type-only and reported 27 "exact duplicate" groups. Inspection showed most
were false positives: distinct theorems sharing a conclusion — e.g.
PutnamBench `putnam_2012_a2` (cancellation in a commutative semigroup) and
Physlib `eq_of_val_eq` (equality of electromagnetic potentials) both have
type `a = b` after case-folding. ProofNet's `Shakarchi_exercise_1_13a/b/c`
(three distinct problems) all conclude `f a = f b`. Type-only hashing was
demoted to a review signal (`same_type_only_review`, 26 groups); the
auto-removal key became `stmt_sha256` (binders + type). Binder *names* still
participate, so a restatement with renamed hypotheses slips past R2 — that
is what the near-duplicate layer is for (documented trade-off; pairs are
always reported, never silently dropped).

### Measured results (commands + numbers)

Corpus-wide duplicate report (all 5 eval manifests + 17 SFT samples):

```
python3 scripts/dedup/dedup_report.py \
  data/eval/miniF2F-test.jsonl data/eval/miniF2F-valid.jsonl \
  data/eval/putnambench-lean4.jsonl data/eval/proofnet-lean4.jsonl \
  data/eval/physics-eval.jsonl data/samples/sft_candidates_physlib.jsonl \
  --out data/eval/dedup_report_all.json
```

→ **1,917 records: 1 exact-duplicate group (2 records), 0 squash groups,
26 same-type-only review groups, 63 near-duplicate pairs.** The single exact
duplicate is `putnam_1998_a3` ≡ `Putnam_exercise_1998_a3` (§a). Notable
near pairs inside `physics-eval`: `eqG_vec`/`eqG'_vec`
(`M.e + div M.D = 0` vs `M.e = div M.D` — algebraically equivalent
rearrangements of the same law, jaccard 0.75) and
`VectorField.ContDiff.add`/`.sub` (identical up to `+`/`-`, jaccard ≈ 0.9
with operator tokens). Inside ProofNet: consecutive textbook exercises
(`Shakarchi_exercise_1_13a`/`13b` jaccard 0.903; `Artin_exercise_6_4_2`/`3`
0.878). **train-vs-eval near pairs: 0.**

Decontamination of the lane's sample candidates:

```
python3 scripts/dedup/decontaminate.py \
  --train data/samples/sft_candidates_physlib.jsonl data/samples/rl_candidates_physlib.jsonl \
  --eval data/eval/miniF2F-test.jsonl data/eval/miniF2F-valid.jsonl \
         data/eval/putnambench-lean4.jsonl data/eval/proofnet-lean4.jsonl \
         data/eval/physics-eval.jsonl \
  --check-imports \
  --out-clean data/samples/clean/candidates_clean.jsonl \
  --out-quarantine data/samples/clean/quarantine.jsonl \
  --out-report data/samples/clean/decontam_report.json
```

→ **34 training records (17 SFT + 17 RL), 0 quarantined, all 34 clean**
against 1,900 eval records, with import isolation enforced (R5). Within-train
redundancy (report-only, not leakage): all 17 exact "duplicate" groups are
`sft:X` ↔ `rl:X` pairs (same declaration intentionally in both pools);
within-pool near-duplicate pairs: 2 per pool —
`spectralRadiance_pos`/`spectralRadiance_nonneg` (jaccard 0.902) and
`adiabatic_relation_log`/`adiabatic_relation_UaUbVaVb` (0.805). SFT
packaging should collapse these (recommendation for the data lane).

Quarantine rules (all six verified to fire by
`python3 scripts/dedup/selftest_decontaminate.py`, fixtures synthetic and
clearly marked, never committed to data/sft|data/rl):

| rule | fires on |
|---|---|
| R1 `missing_provenance` | any of source_repo/source_commit/source_file/decl_name/license missing or empty (fail-closed) |
| R2 `exact_stmt_hash` | stmt_sha256 equals an eval record |
| R3 `squash_stmt_hash` | whitespace-squashed stmt hash equals an eval record |
| R4 `near_duplicate` | Jaccard ≥ 0.75 or (containment ≥ 0.90 and ≥ 8 shingles) |
| R5 `import_isolation` | source file is held out, or transitively imports a held-out file |
| R6 `hash_mismatch` / `no_parseable_statement` | stored hashes disagree with recomputed; or statement unparseable |

Self-test output (real, 11 checks): R2 fires on an exact copy of
`mathd_algebra_478`; R3 on a whitespace-mangled copy; R4 on a one-constant
change (jaccard 0.935); R1 on stripped provenance; R6 on a tampered hash; R5
on a record claiming a held-out file; a clean control passes; counts add up.

### Provenance & schema

Every record carries `provenance.{source_repo, source_commit, source_file,
decl_name, license}` (required — R1), plus `upstream_toolchain`,
`compiled_with`, `verified_by`, `verified`, `extracted_by`, `extracted_at`,
and the five hashes. Schema: `schemas/sample.schema.json` (draft-07).
Validation run:

```
python3 scripts/dedup/validate_records.py data/eval/*.jsonl data/samples/*.jsonl
→ mode=jsonschema total=1934 records_with_errors=0
```

(1,934 = 1,900 eval + 34 samples; `physics-eval-reference-proofs.jsonl` and
dedup reports are not schema records.)

**maxwell-lean licence — RESOLVED by the owner (coordinator, 2026-12-18).**
maxwell-lean is **Apache-2.0** and is published as
[github.com/kitdev-ai/maxwell-1865-lean](https://github.com/kitdev-ai/maxwell-1865-lean)
with an Apache-2.0 LICENSE. Records derived from it may be published under
Apache-2.0 with attribution. The extractor and sample generator now stamp
`source_repo: https://github.com/kitdev-ai/maxwell-1865-lean` and
`license: Apache-2.0` on those records; the manifests/samples were regenerated
accordingly. (The local checkout at the time of the first lane run had no
LICENSE file; that is superseded by the owner's decision.)

### Sample records are Lean-verified

`scripts/dedup/make_samples.py` selected 9 source files by a mechanical rule
(first train-candidate file per domain with ≥ 3 declarations, first 2 decls;
MaxwellLean: first file, 1 decl) and verified **each file in place** with
`lake env lean <file>` inside its checkout (one Lean process at a time, per
the RAM rule):

```
python3 scripts/dedup/make_samples.py
→ sft_records: 17, rl_records: 17, files_checked: 9, files_ok: 9,
  fidelity_ok: 17, fidelity_total: 17
```

A file exiting 0 proves every declaration in it — including the extracted
proof text — compiles under v4.36.0 against the prebuilt Mathlib/Physlib.
Additionally each record's stored statement was byte-checked against its
source span (fidelity 17/17). Log: `data/samples/verification_log.json`
(per-file exit codes and wall times). Selection picks 8 Physlib domains +
MaxwellLean/Calculus.lean; full pick list in the same log.

### Real bugs the self-check caught (kept in the record)

**Bug 1 — proof-end boundary swallowed following declarations.** The first
full harness self-check run (357 reference proofs substituted back into the
generated problem files) failed on declarations followed by `def`s before the
next lemma — e.g. MaxwellLean `pt_eq`. Root cause: the original
proof-end heuristic took "next `theorem`/`lemma` keyword" as the proof
boundary, so a proof's text region swallowed any `def`s, docstrings and
`@[attr]` lines sitting between two lemmas; substituting such a "proof" then
deleted those definitions from the problem file (observed error:
`Unknown identifier sorryNESS`, `Function expected at toPV`). Fix:
`lean_stmt.find_proof_end` now scans for the first **depth-0 command
boundary** (reserved command keywords, `@[`, `#`, with whole-word guards,
string-aware) instead of the next declaration; `find_decl_proof_slot` exposes
the raw proof slot for the harness.

**Bug 2 — `--` line comments were not stripped.** The same run still failed
on Maxwell1865Full (`E_rest` + `E_contDiff`): `error: unknown tactic` with
the substituted proof glued to the next lemma (`ringlemma ...`). Root cause:
`strip_comments_with_map` removed only `/- -/` block comments, so Lean `--`
line comments — including the harness's own `-- @HARNESS-TARGET` markers —
remained in the "clean" text and corrupted the proof-slot boundary
computation. This was also a latent correctness risk for any proof containing
a line comment that mentions `lemma`/`def` (false proof-end boundary). Fix:
the stripper now removes `--` line comments too (string-aware, newline
preserved).

Regression tests added for all of these (`test_lean_stmt.py`: pt_eq case,
line-comment cases, `@[simp]`-boundary case). 

**Bug 3 — `@[attr]` boundary rejected by the whole-word guard.** After bug 2's
fix, a full self-check still failed: reference proofs of declarations followed
by an `@[simp]`-annotated declaration contained the attribute text (e.g.
`action_val`'s "proof" was `rfl\n\n@[simp]`; 5 of 17 sample proofs were
similarly contaminated). Cause: `find_proof_end`'s whole-word guard (added to
avoid matching `def` inside `definition`) also rejected the legitimate `@[`
boundary because `@[simp]` continues with an identifier char. Fix: the guard
applies to word keywords only; `@[` and `#` are exempt. Regression test
added.

**Bug 4 — sorry-ing proofs distorts later elaboration → harness redesign.**
Even with bugs 1–3 fixed, the all-sorry problem files failed as a class:
Physlib's `EMPotential.lean` has `lemma action_val ... := rfl` whose
*definitional* truth is needed by the `MulAction` instance elaborated right
below it (`simp [mul_smul]` in the instance fields). Replacing `action_val`'s
proof with `sorry` made the whole file fail (`simp made no progress`,
`declaration has metavariables`) — isolated to that one replacement by
bisection (40 single-decl variants + boundary scan). This is not fixable by
better slot machinery: any design that removes a proof from the file risks
changing how the *rest* of the file elaborates. Redesign: **append mode**
(above) — the original file is kept verbatim and the candidate is checked as
an extra declaration inserted right after the target. Verified on the exact
previously-failing case: `action_val` + reference proof `rfl` now PASSES
(15.2 s) and a wrong proof (`by simp`) correctly FAILS. The sorry-era
artifacts (`build_problem_files.py`, generated problem files) were removed.

**Bug 5 — Unicode declaration names truncated, suffix leaked into binders.**
The append-mode self-check failed 8/356. Six of the eight had declaration
names with Unicode suffixes (`freeSpace_ε₀`,
`discriminant_eq_four_mul_m_sq_mul_decayRate_sq_sub_ω_sq`, …): the name regex
`[A-Za-z_][A-Za-z0-9_.!']*` stopped at the first non-ASCII char, so the name
was truncated (`freeSpace_`) and the suffix (`ε₀`) leaked into the extracted
*binders* — the appended harness declaration then had a bogus `ε₀` binder and
failed with `inferBinderTypeFailed`. Fix: the name character class now
includes non-ASCII identifier characters (with an operator-trim guard for
pathological captures). Regression test added. After the fix, the 6 cases
re-run individually: **all PASS**.

The remaining **2 of 356 failures (0.6%) are unresolved harness edge cases**
where the reference proof does not re-elaborate in the appended position even
though the original declaration compiles in place:
`contDiff_ofElectromagneticField@422` (EMPotential.lean — `Matrix.⨯₃`
notation elaboration differs in the appended copy) and
`resolventSet_isOpen@690` (SpectralTheory/Basic.lean — an identifier in the
proof resolves differently in the appended copy). Both are documented, not
fixed; if these two problems matter for scoring, they should be dropped from
the physics-eval set or investigated further (open question).

After all fixes: regenerated manifests + reference proofs + samples;
heuristic re-scan shows 0/356 reference proofs and 0/34 sample proofs contain
stray top-level `def`/`lemma`/`theorem`/`@[` text; declaration counts:
physics-eval 357 parsed − 1 where-syntax skip = 356 records. This sequence
is the concrete reason the design mandates a faithfulness self-check (and
negative controls) before trusting any harness.



### Limitations (honest list)

1. **Algebraic equivalence is invisible**: `eqG_vec` vs `eqG'_vec` are the
   same physical law rearranged; text dedup cannot know that. Only
   jaccard-0.75 near-flag caught this instance. A CAS/prover-based
   equivalence check is out of scope here.
2. **Binder-name sensitivity**: renamed hypotheses change `stmt_sha256`;
   caught only by the near layer (thresholds above).
3. **Lexical extraction, not a Lean parser**: `lean_stmt.py` is
   comment/string/depth-aware but not a full elaborator. It parsed 100% of
   miniF2F (500/500), PutnamBench (672/672) and Physlib/MaxwellLean eval
   files (357/357); ProofNet lost 2/374 lines that are malformed *upstream*.
   `def`/`example` declarations are intentionally not extracted.
4. **Squash-hash known merge case**: whitespace removal could in principle
   merge `f x` with identifier `fx` (unit-tested, documented); pairs are
   always reported so a human sees them.
5. **No semantic/embedding dedup** — MinHash over token shingles misses
   paraphrased statements (e.g. different but logically equivalent
   formulations). Embedding-based near-dup search is a future option
   (UNVERIFIED: would need an embedding model run; not attempted due to RAM
   limits with other agents running).
6. Cross-set dedup is O(n²) pairwise with a shared-shingle prefilter —
   fine at ~2k records (measured: 8.2 s wall for the full 1,917-record
   corpus, `time python3 scripts/dedup/dedup_report.py ...`). For
   Mathlib-scale (10^5–10^6) corpora, block by MinHash LSH bands first
   (design note only, not implemented).

---

## (c) Metrics & reproducible eval harness

### Metrics

**Primary: pass@k with Lean-kernel verification.** A problem is *solved* iff
the candidate proof file compiles with `lake env lean` (exit 0, no error
lines) under the pinned toolchain — no LLM judging, no string matching.
pass@k uses the unbiased estimator from the Codex paper (Chen et al. 2021,
[arXiv:2107.03374](https://arxiv.org/abs/2107.03374), §"Pass@k"):

```
pass@k = E[ 1 - C(n-c, k) / C(n, k) ]
```

where n samples are drawn per problem and c pass verification (the
implementation follows the standard unbiased estimator; cite the paper in
any report). Report per eval set and pooled, with the 3-problem
PutnamBench↔ProofNet overlap noted (§a).

**Secondary metrics** (definitions, no numbers yet — model not run):
solve-rate at timeout (fraction solved within the per-problem budget),
mean verification wall-time, and for premise-selection/repair tasks (other
lanes) accuracy against the same manifests.

**Time budgets (design choices, not cited results):**

- per-attempt Lean verification timeout: **300 s** wall clock. Basis:
  measured verification of physics-eval problems with reference proofs takes
  ~2.8 s each on this machine (self-check below, §harness); 300 s leaves
  ~100× headroom for harder Mathlib-heavy proofs while bounding a stuck
  process. LeanDojo's REPL defaults to a 600 s per-interaction timeout
  ([LeanDojo dojo.py](https://github.com/lean-dojo/LeanDojo/blob/main/src/lean_dojo/interaction/dojo.py),
  `timeout: int = 600`) — our batch budget is deliberately tighter because
  batch verification is single-shot.
- samples per problem: n = 8 (pass@1 and pass@8 reported; k ≤ n).
- one Lean process at a time (RAM rule in AGENTS.md; ~11 GB free observed at
  run time via `free -g`).

### Harness design (two modes)

**Batch mode (implemented: `scripts/eval/harness_verify.py`, APPEND mode).**
Deterministic final verifier. For a candidate (problem id from
`data/eval/physics-eval.jsonl`, proof text):

1. The ORIGINAL held-out source file is used verbatim (it is known to
   compile — each of the 9 sample files was checked with `lake env lean`;
   the 8 eval files get the same treatment via the self-check below).
2. The candidate proof is inserted as an EXTRA declaration immediately after
   the target declaration:
   `<mods> <kind> <decl_name>_eval_harness <binders> : <type> := <proof>`.
   Insertion right after the target keeps the same namespace/section/variable
   scope; the harness declaration carries no attributes, so it cannot join
   the simp set or instance cache and perturb other declarations; the model
   never sees the file (it only gets the statement from the manifest), so the
   reference proof remaining in the file is not a leak.
3. `lake env lean <tmpfile>` runs inside the owning checkout (Physlib or
   MaxwellLean, v4.36.0 elan) under the wall-clock timeout. Pass iff exit 0
   and no `: error` lines; a `sorry` token in the candidate is an automatic
   fail.
4. Results are written per run (`data/eval/harness/self_check.json` for the
   faithfulness run) with wall times; manifests, commits and toolchain are
   recorded → reproducible.

Why append mode and not "replace proofs with sorry" (the first design, two
bugs deep — see the bug section below): Physlib code exists where a later
declaration's *elaboration* depends on an earlier declaration's proof being
definitionally true (`EMPotential.lean`'s `action_val := rfl` is required by
the `MulAction` instance below it). Sorry-ing such proofs makes the whole
file fail to elaborate even though no statement changed — the eval context
itself gets distorted. Append mode keeps the context exactly the original,
which compiles.

For miniF2F/PutnamBench/ProofNet the upstream files already are problem
files (statements with `sorry`); the same append verifier applies once a
lake project per benchmark exists (miniF2F Lean4 repo and PutnamBench
`lean4/` are lake projects — **UNVERIFIED**: they build cleanly on v4.36.0;
their pinned toolchains are v4.27.0/v4.33.1 and their `lake exe cache get`
would pull multi-GB Mathlib builds, which the >2 GB rule forbids. Planned
alternative: append-mode problem files restating each benchmark statement
inside our own Mathlib-pinned project; the statement text is already
extracted in the manifests).

**REPL mode (design, for agentic/interactive proving — not implemented here).**
A persistent Lean server per eval session so a model can iterate
(tactic → proof state → next tactic) instead of resubmitting whole files.
Reference implementations to reuse rather than rebuild:

- **LeanDojo** (MIT, [github.com/lean-dojo/LeanDojo](https://github.com/lean-dojo/LeanDojo)):
  its `Dojo` class drives Lean via a modified file + `lake env lean
  --threads=N --memory=MB` under pexpect, giving tactic-level
  initialize/run_tac with error states and timeouts. The original LeanDojo
  is deprecated in favour of **LeanDojo-v2** (MIT,
  [github.com/lean-dojo/LeanDojo-v2](https://github.com/lean-dojo/LeanDojo-v2)),
  which uses a Pantograph-based Lean RPC server for proof search and
  sorry-filling.
- Recommendation: batch mode for final scores (deterministic, cheap,
  parallelisable); REPL mode only if we run agentic test-time search, and
  then via LeanDojo-v2/Pantograph pinned to a commit, with the same
  300 s-per-attempt budget and one server per worker.

### Faithfulness self-check (real numbers)

The harness is only trustworthy if (a) every reference proof, appended back
into its original file, compiles, and (b) wrong proofs are rejected.
`harness_verify.py --self-check` does (a) for all 356 physics-eval
declarations (one Lean process at a time, 300 s timeout):

```
python3 scripts/eval/harness_verify.py --self-check --timeout 300
→ results in data/eval/harness/self_check.json
```

**Results (real, append mode, FULL run after the final Unicode-name fix,
2026-12-18):**

```
checked: 356   passed: 354   failed: 2   total: 1091.7 s (~3.1 s/problem mean)
```

The 2 failures are the documented unresolved edge cases (below):
`contDiff_ofElectromagneticField@422` and `resolventSet_isOpen@690`. The
earlier 348/356 run (pre-Unicode-fix) had 8 failures; 6 of those were the
Unicode-name bug (now fixed and passing in this run) and 2 are these same
residuals. **Effective faithfulness: 354/356 = 99.4%.**

Negative control (append mode, EMPotential `action_val@255`): reference proof
`rfl` → PASS (15.2 s); wrong proof `by simp` → FAIL (7.9 s). The 300 s
budget is ~20–100× the observed per-problem verification time on this
machine.

---

## Reproduction cheat-sheet

```sh
export ELAN_HOME=../maxwell-lean/.elan
export PATH=$ELAN_HOME/bin:$PATH
cd <this repo>

# 1. clone eval sources (small; no Mathlib re-download)
mkdir -p data/external   # gitignored
git clone --depth 1 https://github.com/google-deepmind/miniF2F data/external/miniF2F-lean4
git clone --depth 1 --filter=blob:none --sparse https://github.com/trishullab/PutnamBench data/external/PutnamBench
git -C data/external/PutnamBench sparse-checkout set lean4
git clone --depth 1 https://github.com/rahul3613/ProofNet-lean4 data/external/ProofNet-lean4

# 2. manifests + physics split
python3 scripts/dedup/extract_eval.py

# 3. tests + self-tests
python3 scripts/dedup/test_lean_stmt.py
python3 scripts/dedup/selftest_decontaminate.py

# 4. samples (Lean-verified; ~1 min for 9 files)
python3 scripts/dedup/make_samples.py

# 5. duplicate report + decontamination
python3 scripts/dedup/dedup_report.py data/eval/*.jsonl data/samples/sft_candidates_physlib.jsonl --out data/eval/dedup_report_all.json
python3 scripts/dedup/decontaminate.py --train data/samples/*.jsonl \
  --eval data/eval/miniF2F-test.jsonl data/eval/miniF2F-valid.jsonl \
         data/eval/putnambench-lean4.jsonl data/eval/proofnet-lean4.jsonl \
         data/eval/physics-eval.jsonl --check-imports \
  --out-clean data/samples/clean/candidates_clean.jsonl \
  --out-quarantine data/samples/clean/quarantine.jsonl \
  --out-report data/samples/clean/decontam_report.json

# 6. schema validation
python3 scripts/dedup/validate_records.py data/eval/*.jsonl data/samples/*.jsonl

# 6b. pooled PutnamBench<->ProofNet overlap file (count-once-when-pooling list)
python3 scripts/dedup/make_pooled_overlaps.py

# 7. harness: full faithfulness self-check (append mode; ~40-90 min, 1 Lean proc at a time)
python3 scripts/eval/harness_verify.py --self-check --timeout 300
# negative control (should FAIL): wrong proof for a known problem
python3 scripts/eval/harness_verify.py \
  --eval-id "physics-eval:Physlib/Electromagnetism/Kinematics/EMPotential.lean::action_val@255" \
  --proof "by simp"   # expect exit 1
```

---

## UNVERIFIED list

- DeepSeek-Prover-V1.5's ProofNet Lean 4 port: whether the 2 malformed
  Ireland/Rosen lines are fixed there (repo not cloned).
- miniF2F Lean4 / PutnamBench `lean4/` building on toolchain v4.36.0 (their
  pinned toolchains are v4.27.0 / v4.33.1; building them would require
  multi-GB Mathlib artifact downloads — not attempted per the >2 GB rule).
- Whether Physlib's prebuilt `.lake` artifacts in the checkout correspond
  exactly to commit `3a61c790` (in-place `lake env lean` checks passed for
  all 9 sampled files; the append-mode self-check re-compiles each of the 8
  eval files' contexts as part of every problem run; a full-tree `lake
  build` freshness check was not run to respect RAM/time).
- **Append-mode faithfulness**: COMPLETE — full 356-declaration run after the
  Unicode-name fix: 354 passed / 2 failed (1,091.7 s), committed in
  `data/eval/harness/self_check.json`. The 2 failures are the documented
  unresolved edge cases (`contDiff_ofElectromagneticField@422`,
  `resolventSet_isOpen@690`): if they matter for scoring, drop them from
  physics-eval or investigate further.
- PutnamBench leaderboard norms (e.g. whether other groups' harnesses use
  different timeouts) — not surveyed.
- minhash/LSH scaling behaviour beyond ~10^4 records (not stress-tested).

## Coordinator decisions (all 5 questions RESOLVED, 2026-12-18)

1. **maxwell-lean licence — RESOLVED.** Apache-2.0, decided by the owner and
   published as [github.com/kitdev-ai/maxwell-1865-lean](https://github.com/kitdev-ai/maxwell-1865-lean)
   with an Apache-2.0 LICENSE. Records derived from it may be published under
   Apache-2.0 with attribution. Applied in `extract_eval.py` /
   `make_samples.py` (source_repo + licence fields) and the manifests
   regenerated.
2. **PutnamBench rules of engagement — RESOLVED: eval-only, hard rule.**
   Never write or publish proofs for PutnamBench problems; the RL lane must
   exclude its statements. Recorded as a HARD RULE in §a above.
3. **Physics-eval curation — RESOLVED: keep the mechanical holdout.** Any
   curated challenge set must be a separate, clearly-labelled manifest (not a
   silent re-pick).
4. **miniF2F-valid — RESOLVED: stays held out**, decontaminated-against like
   test; no RL reward shaping on it.
5. **PutnamBench↔ProofNet overlaps — RESOLVED: keep in both, count once when
   pooling**, listed in `data/eval/pooled_overlaps.json`. NOTE: the verified
   overlap count is **12**, not the 3 reported when the question was asked —
   see the corrected "Known cross-benchmark overlap" section in §a for the
   evidence (Putnam year+number id matching + informal-statement
   cross-check).
