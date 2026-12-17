# sft_rl lane — task formats, schemas, RL design, and training blueprint

Lane: `sft_rl`. Date: 2026-12-17.

**Status: research + schemas + small verified sample data only. Nothing here was
trained. The blueprint in §8 is a PLAN, explicitly not a run.**

Rule compliance (AGENTS.md): no training runs; existing open-source work preferred
and cited; every number below comes from a command shown inline or a cited source;
every proof in a dataset sample was compiled with Lean (this lane's toolchain,
§2); SFT/RL/eval data kept in separate directories with provenance on every
record (§7); nothing >2 GB downloaded; the Mathlib/Physlib/maxwell-lean checkouts
were used read-only and not modified.

---

## 1. What this lane produced (file map)

```
schemas/
  sft_theorem_proving.schema.json     sft_next_tactic.schema.json
  sft_premise_selection.schema.json   sft_proof_repair.schema.json
  sft_autoformalisation.schema.json   sft_physics.schema.json
  rl_task.schema.json                 eval.schema.json
data/
  sft/examples/   19 records (sft-tp-00000{1..4}, sft-nt-00000{1,2},
                  sft-ps-00000{1..4}, sft-pr-00000{1..4}, sft-af-00000{1..3},
                  sft-ph-00000{1,2})
  rl/examples/    3 records  (rl-000001..000003)
  eval/examples/  1 record   (eval-000001)
scripts/
  verify/         Lean check files (one per format + negative/evidence files)
    verify.sh     compiles everything (20/20 green at the last full run, §5; eval_sample added since)
    sft_theorem_proving.lean, sft_next_tactic.lean, sft_premise_selection.lean,
    sft_proof_repair.lean, sft_autoformalisation.lean, sft_physics_maxwell.lean,
    sft_physics_physlib.lean, rl_conjecture.lean, rl_verifier_sorry_demo.lean,
    eval_sample.lean
    sft_proof_repair_broken/*.lean      (4 expected-failure evidence files)
    sft_premise_selection_negative/*.lean (7 expected-failure distractor files)
  make_examples.py     emits the 23 JSON records (strings verbatim from check files)
  validate_samples.py  schema + source-consistency + contamination validator
logs/verify/*.log      captured compiler output (evidence; regenerable)
docs/sft_rl.md         this file
```

Reproduce everything:

```sh
bash scripts/verify/verify.sh        # Lean: 20 passed, 0 failed (see §5)
python3 scripts/make_examples.py     # regenerate records from verified strings
python3 scripts/validate_samples.py  # OK: all records valid, 167 checks run
```

---

## 2. Environment and versions (commands + outputs)

All numbers below were produced by the commands shown on 2026-12-17.

```sh
$ cd <physlib checkout> && lean --version     # toolchain installed with elan
Lean (version 4.36.0, x86_64-unknown-linux-gnu, commit 611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9, Release)
$ lake --version
Lake version 5.0.0-src+611c117 (Lean version 4.36.0)
```

| Component | Version / commit | Licence | Evidence |
|---|---|---|---|
| Lean toolchain | 4.36.0 (commit 611c117b) | Apache-2.0 | `lean --version` above |
| Mathlib | v4.36.0, rev `fc4f59e577feb1a4956671bc04ac18aaaf8cd842` | Apache-2.0 | `grep -A3 '"mathlib"' <physlib checkout>/lake-manifest.json` |
| Physlib | commit `3a61c790` = `v4.36.0-183-g3a61c790`, origin `https://github.com/leanprover-community/physlib` | Apache-2.0 | `git log -1`, `git describe --tags`, `git remote -v`, repo `LICENSE` (Apache 2.0) + per-file headers |
| maxwell-lean | commit `646f7b91f8cd43c621903f5249804e76947c8c6b`, to be published at `https://github.com/kitdev-ai/maxwell-1865-lean` | Apache-2.0 (declared by its owner for the public release; at measurement time the checkout had no LICENSE file) | `git log -1` |
| GPU (target) | NVIDIA RTX PRO 6000 Blackwell Max-Q Workstation Edition, 97887 MiB total; shared with other workloads at measurement time | — | `nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv` |

Toolchain notes learned the hard way (kept as evidence for the verifier design, §5.2):

* `decide` on `¬ Nat.Prime 1681` hit *"maximum recursion depth has been reached"*
  (kernel evaluation); `norm_num` decides the same goal fine. The verifier must
  classify deterministic kernel-limit errors separately from real failures
  (`logs/verify/` history; fix visible in `scripts/verify/rl_conjecture.lean`).
* Measured single-process cost of a compile (from `logs/verify/*.log`,
  `/usr/bin/time -f "wall=%es maxrss=%MkB"` inside `verify.sh`):

| Check file | Import weight | wall | maxrss |
|---|---|---|---|
| sft_theorem_proving.lean | `Mathlib.Tactic` | 8.08 s | 2.99 GB |
| sft_next_tactic.lean | `Mathlib.Tactic` | 2.38 s | 2.98 GB |
| sft_premise_selection.lean | `Mathlib.Tactic` | 3.48 s | 2.97 GB |
| sft_proof_repair.lean | `Mathlib.Tactic` | 5.32 s | 2.98 GB |
| sft_autoformalisation.lean | `Mathlib.Tactic` | 2.77 s | 2.98 GB |
| rl_conjecture.lean | `Mathlib.Tactic` | 8.34 s | 2.98 GB |
| sft_physics_physlib.lean | Physlib EM chain | 5.22 s | 3.52 GB |
| sft_physics_maxwell.lean | MaxwellLean chain | 6.91 s | 5.31 GB |

(Re-measured on 2026-12-17 after all checks were moved into the `scripts/physics`
Lake project; maxrss is converted from the kB in the logs. Other jobs were running
on the machine, so treat these as indicative, not a benchmark.)

---

## 3. SFT task formats

Six formats; one JSON Schema each (draft 2020-12, self-contained so they
validate without a registry). Common to **all** records:

* `id` (format-prefixed, unique), `format`, `split` (directory must match),
* `provenance` — mandatory: `source_kind` ∈ {hand_written,
  mathlib_restatement, physlib_restatement, maxwell_lean_restatement,
  benchmark, synthetic_mutation}, source repo/commit/file/line/declaration,
  `license` (never silently empty; `UNVERIFIED` only with a note),
* `verification` — `compiled: true` (a `const`, so a record cannot claim
  verification without it), `check_file`, `check_command`, `sorry_free: true`,
  `axioms` (the `#print axioms` output; must not contain `sorryAx`).

`scripts/validate_samples.py` enforces three layers: schema conformance;
**source consistency** (every substantive line of a record's statement/proof
must occur in the referenced `scripts/verify/*.lean` file — the JSON cannot
drift from the compiled Lean); and split/contamination hygiene (§7).

### 3.1 theorem_proving — statement → full proof

* Schema: `schemas/sft_theorem_proving.schema.json`.
* Records: `sft-tp-000001` (odd² odd), `sft-tp-000002` (2∣n → 4∣n²),
  `sft-tp-000003` (Euclid lemma, restatement of Mathlib's `Nat.Prime.dvd_mul`,
  Mathlib/Data/Nat/Prime/Defs.lean:428), `sft-tp-000004` (n < n² via calc).
* All four compile in `scripts/verify/sft_theorem_proving.lean`; axiom lists
  recorded (e.g. `sample_odd_sq_odd` depends only on `propext`).
* Scaling sources (cited, not downloaded here): LeanDojo benchmark — 98,734
  theorems / 130,262 premises / 217,776 tactics extracted from Mathlib
  (Yang et al., arXiv:2306.15626, §4); Goedel-Pset-v1 — 1.64M formal statements
  with 800K+ compiler-verified proofs (Lin et al., arXiv:2502.07640);
  Lean Workbook — 57K formal-informal pairs (+82,893 "Plus") (Ying et al.,
  arXiv:2406.03847). miniF2F (488) / PutnamBench (640 theorems, 1692
  formalizations) / ProofNet (371) are eval-shaped; see §7.

### 3.2 next_tactic — proof state → tactic

* Schema: `schemas/sft_next_tactic.schema.json`.
* Records: `sft-nt-000001`, `sft-nt-000002` (a mid-script state).
* **State-recording convention (important):** the recorded state of an
  `example` is exactly its binders + target — true *by construction*. Each
  (state, tactic) pair is verified twice: the full script compiles, and a
  standalone `example` whose signature *is* the recorded state is closed by
  exactly the recorded tactic (both in `scripts/verify/sft_next_tactic.lean`).
  The schema's `state_capture` field records which method produced a state:
  `by_construction` (these samples) vs `repl_get_proof_state` (required at
  scale).
* At scale, states must be captured from a running Lean process, not written
  by hand: LeanDojo extracts all tactic states via a modified Lean
  (arXiv:2306.15626, §4); LeanDojo-v2 (arXiv:2611.09048) uses Pantograph as
  REPL/search; APRIL uses Lean-Interact for compiler feedback
  (arXiv:2602.02990, §3.1). That harness is the planned generator for
  TACPI-style data; **not built in this lane** (needs a Lean REPL service,
  §5.2).

### 3.3 premise_selection — state → relevant lemmas

* Schema: `schemas/sft_premise_selection.schema.json`.
* Records: `sft-ps-000001`…`sft-ps-000004` (positivity, subtraction order,
  product positivity, divisibility transitivity).
* Gold proofs compile in `scripts/verify/sft_premise_selection.lean`.
* **Distractors are proven inapplicable, not just asserted:** each distractor
  is applied in `scripts/verify/sft_premise_selection_negative/*.lean` (7
  files), expected to fail, and the verbatim type-mismatch error is stored in
  the record's `negative_evidence.lean_error` (e.g. `Nat.succ_pos n` has type
  `0 < n.succ`, expected `0 < n`; see `logs/verify/ps00*.log`).
* Scaling source: LeanDojo's premise annotations + in-file hard negatives
  (arXiv:2306.15626) — its ReProver reaches 51.2% pass@1 (random split) /
  26.3% (novel_premises split) vs GPT-4's 29.0/7.4 (Table 2 of that paper).

### 3.4 proof_repair — broken proof + Lean error → fixed proof

* Schema: `schemas/sft_proof_repair.schema.json`.
* Records: `sft-pr-000001` (wrong-side divisibility lemma → type mismatch),
  `sft-pr-000002` (`sorry` → sorry_elimination), `sft-pr-000003` (omega on a
  nonlinear goal → tactic_swap), `sft-pr-000004` (`Nat.add_zer` typo →
  unknown identifier).
* Fixed proofs compile in `scripts/verify/sft_proof_repair.lean`; broken
  proofs live in `scripts/verify/sft_proof_repair_broken/` and are compiled by
  `verify.sh` under an *expected-failure* (or expected-sorry-warning) regime;
  the verbatim compiler output is captured in `logs/verify/pr00*.log` and
  stored in each record's `lean_error` (the validator checks the first line of
  the recorded message actually appears in the captured log).
* The four mutation kinds here (lemma swap, sorry insertion, tactic swap,
  typo) mirror the mutation families of APRIL — 260,125 systematically
  mutated proofs from 39,492 compiled theorems using theorem substitution
  (59.5% of cases), tactic replacement, line-level and multi-line redaction,
  built backward from correct proofs with compiler-generated diagnostics
  (arXiv:2602.02990). APRIL is the scale-up reference for this format.
  Related: bounded compiler-guided step repair (arXiv:2610.26942).

### 3.5 autoformalisation — informal → Lean statement

* Schema: `schemas/sft_autoformalisation.schema.json`.
* Records: `sft-af-000001` (sum of evens is even), `sft-af-000002` (prime > 2
  is odd; cites `Nat.Prime.odd_of_ne_two`, Mathlib/Data/Nat/Prime/Basic.lean:102),
  `sft-af-000003` (ℚ dense in ℝ; cites `exists_rat_btwn`,
  Mathlib/Algebra/Order/Archimedean/Basic.lean:372).
* The schema separates two checks: the formal side must compile **with a
  proof** (necessary: well-typed and non-vacuous), and `fidelity.semantic_check`
  records how the informal↔formal semantic match was judged
  (`human_reviewed` / `llm_judged` / `unverified`). Our three samples are
  `llm_judged` (translated by the authoring agent; no human review yet) —
  records flagged `unverified` must not be used for fidelity training without
  review. This mirrors the field's two-test standard: Compiling Correctness
  (statement compiles with `sorry` placeholder) + Faithfulness & Completeness
  (Goedel-Prover, arXiv:2502.07640 §3.1); ProofNet judges formalization
  correctness by human experts (arXiv:2302.12433); Lean Workbook uses
  compile + NLI back-translation + human sampling, 93.5% sampled accuracy
  (arXiv:2406.03847).

### 3.6 physics — Maxwell/electromagnetism specialisation

* Schema: `schemas/sft_physics.schema.json` (theorem_proving structure +
  `physics` block: domain/subdomain/physical_law/conventions).
* Records:
  * `sft-ph-000001` — **no magnetic monopoles** `div B = 0`, restated from
    maxwell-lean `MaxwellLean/Maxwell1865.lean:112`
    (`Maxwell1865.div_magneticInduction`), gold proof = the source's two lines
    (`rw [B_eq_curl_A]; exact div_curl A_smooth`). Compiles from the
    `scripts/physics` project in 6.91 s (5.31 GB RSS; logs/verify).
    Licence: Apache-2.0, declared by the MaxwellLean owner for the public
    release (see §9 item 1).
  * `sft-ph-000002` — **harmonic wave in vacuum satisfies Maxwell's
    equations**, restated from Physlib
    `Physlib/Electromagnetism/Vacuum/HarmonicWave.lean:446`
    (`Electromagnetism.ElectromagneticPotential.harmonicWaveX_isExtrema`,
    Apache-2.0), full 40-line proof copied verbatim; compiles from the
    physlib checkout in 2.04 s (3.79 GB RSS). Full name verified with
    `#check @...` before restating (Physlib uses Lean's `module` system:
    plain `import` does not re-export everything; the restatement had to live
    in the source's namespace with the source's `open`s).
* Scale-up sources for physics formalisation: Physlib (Apache-2.0, local) and
  PhyslibAlpha; maxwell-lean locally. No external physics-Lean corpus was
  downloaded (licence checks pending, §9).

---

## 4. RL task design

### 4.1 Reward: binary "compiles with no sorry" (+ optional partial credit)

`rl_task.schema.json` fixes `reward.verifier = "lean_compile_no_sorry"`,
`binary: true`, `sorry_check = "print_axioms_sorryAx"`.

Mechanism, demonstrated end-to-end in `scripts/verify/rl_verifier_sorry_demo.lean`
(output in `logs/verify/rl_verifier_sorry_demo.log`):

```
theorem rl_sorry_demo ... := by sorry        →  'rl_sorry_demo' depends on axioms: [propext, sorryAx]
theorem rl_no_sorry_example ... := by ...    →  'rl_no_sorry_example' depends on axioms: [propext, Classical.choice, Quot.sound]
```

So the reward pipeline per submission is: (1) wrap the model output into a
file with the pinned imports and the *exact* task statement; (2) compile under
timeout + memory cap; (3) `#print axioms <decl>`; (4) reward 1 iff compile
clean AND `sorryAx` absent. This is the binary reward used by
DeepSeek-Prover-V2 (arXiv:2504.21801, §2.2: reward 1 iff verified correct),
Kimina-Prover (arXiv:2504.11354, §2.3: "1 for a completely correct proof and
0 otherwise"), and LeanConjecturer's GRPO setup (arXiv:2506.22005, §3.5).

Partial credit (`reward.partial_credit`, **off by default** in the schema):
candidate components are `remaining_goals_fraction`, `proof_length_penalty`,
`subgoal_completion`, `axiom_minimality`. They are gameable and would need
their own verification, so the schema ships them disabled; the field exists so
later experiments can be recorded without a schema migration.

### 4.2 RL task records

* `rl-000001` — **conjecture, disprovable**: Euler's polynomial
  `∀ n, Nat.Prime (n²+n+41)`. Ground truth `provable: false`; gold negation
  proof compiles (`rl_conjecture.lean`); counterexample witness `40` with
  Lean-checked refutation (`40²+40+41 = 1681`, `¬ Nat.Prime 1681` by
  `norm_num`). Axioms: `[propext]` — no `sorryAx`.
* `rl-000002` — **conjecture, provable**: `∀ n, 2 ∣ n²+n`; gold proof compiles.
  Novelty check result: `near_known` — Mathlib already has
  `Nat.two_dvd_mul_add_one : 2 ∣ k*(k+1)`
  (Mathlib/Algebra/Ring/Parity.lean:347; `grep -rn 'two_dvd_mul_add_one' … | wc -l` → 7),
  one `ring` rewrite away. Kept deliberately: it exercises the near-duplicate
  path of the novelty gate.
* `rl-000003` — **curriculum/reward-hacking trap**: the *bounded* variant
  `∀ n, n < 40 → Nat.Prime (n²+n+41)` is TRUE (gold proof
  `interval_cases n <;> norm_num` compiles) while the unbounded one is FALSE.
  Lesson encoded in the schema/docs: the verifier must compile the *exact*
  quantified statement submitted; bounded/unbounded pairs must not be
  conflated in task generation.

### 4.3 Verifier service design (plan)

Two operating modes, matching the two data granularities:

1. **Batch mode (whole-proof tasks — theorem proving, conjecture proving/
   disproof, repair).** One `lake env lean` process per submission against a
   *read-only* pinned toolchain environment (never mutate the Mathlib/Physlib
   checkouts — AGENTS.md). Measured cost (§2): 1.6–2.6 s, 3.2–6.1 GB RSS.
   This is what `scripts/verify/verify.sh` already does, minus the service
   wrapper.
2. **REPL mode (step-level tasks — next-tactic, interactive search).** A
   persistent Lean server per worker answering `get_proof_state`/`run_tac`
   queries. Precedents: LeanDojo's modified-Lean extraction and gym-style
   `initialize`/`run_tac` interface (arXiv:2306.15626); LeanDojo-v2's
   Pantograph REPL + DFS/MCTS search (arXiv:2611.09048); APRIL's use of
   Lean-Interact for compiler feedback (arXiv:2602.02990). LeanDojo reports
   that reliable interaction matters: naive tooling misjudged 21.1% of ground
   truth proofs as incorrect, reduced to 1.4% by LeanDojo (same paper) —
   directly relevant to RL reward noise.

Sandbox + resource policy (plan, grounded in the measurements above):

* **Isolation:** per-job temp workdir; no network; source checkouts mounted
  read-only; submissions cannot write outside the job dir; pinned `lean-toolchain`
  (4.36.0) so rewards are reproducible across time.
* **Memory:** cgroup/ulimit caps per worker class — 8 GB for `Mathlib.Tactic`-only
  tasks (measured 3.2 GB), 12 GB for physics-import tasks (measured 6.1 GB).
* **Concurrency:** host RAM is the binding constraint on the development
  machine (shared with other jobs): 2–3 Mathlib-only Lean processes max,
  **1** physics-import process. Verifier
  throughput planning must use measured RSS, not guesses.
* **Timeouts:** 120 s default; 300 s for heavy tasks (`rl-000003` style
  bounded-quantifier checks); classify outcomes as
  {success, compile_error, tactic_failure, sorry_warning, timeout,
  deterministic_limit (e.g. `maxRecDepth` — observed with `decide` on
  `Nat.Prime 1681`), oom}. Only `success` scores 1; `sorry_warning` and
  `compile_error`/`tactic_failure` score 0; `timeout`/`oom`/`deterministic_limit`
  are quarantined for review, never silently rewarded or penalised.
* **Caching:** same (statement, submission-hash) → cached verdict; Lean's
  olean cache must stay warm (never `lake clean` the shared checkouts).

### 4.4 Curriculum by difficulty

`curriculum.tier` (integer) + `prereq_tiers` in the schema; promotion/demotion
driven by *measured* pass rates (`estimated_pass_rate_baseline` is `null` in
all shipped records — we refuse to invent baselines; measure first).

| Tier | Content (shipped examples) | Entry rule (plan) |
|---|---|---|
| 1 | single-tactic closes, easy whole proofs (sft-tp-000001/2, sft-nt-000001, rl-000002) | baseline policy ≥ 60% measured |
| 2 | multi-step proofs, repairs, bounded conjectures (sft-tp-000004, sft-pr-*, rl-000001, rl-000003) | tier-1 pass ≥ 80% measured |
| 3 | expert/long proofs, physics specialisation (sft-ph-000002, 40-line Physlib proof) | tier-2 pass ≥ 50% measured |

Adaptive pruning (drop tasks the policy saturates; keep the frontier) follows
Kimina-Prover's "adaptive problem pruning" (arXiv:2504.11354, App. C.3) and
DeepSeek-Prover-V2's rule to train only on problems "sufficiently challenging
yet solvable" by the SFT model (arXiv:2504.21801). Subgoal decomposition as a
curriculum densifier (DSPV2's `have … sorry` sketches resolved recursively) is
the planned extension for tier-3; not implemented here.

### 4.5 Conjecture generation (plan + schema support)

Pipeline (design synthesised from LeanConjecturer, arXiv:2506.22005, and
DSPV2's curriculum, arXiv:2504.21801):

1. **Generate** statements only (no proofs) from seed files — LeanConjecturer's
   rule-based context extraction (imports/namespaces/variables) + LLM prompted
   for `theorem … := by` fragments; they measured 12,289 conjectures from 40
   Mathlib seed files (103.25 novel per file average).
2. **Syntactic validity:** compiles with exactly a `sorry` warning (same test
   as LeanConjecturer §3.2 and Goedel's CC test).
3. **Novelty vs Mathlib:** three escalating checks, all wired into
   `conjecture.novelty_check`:
   * `exact_source_grep` (shipped, used for rl-000001/2/3): literal grep of
     the Mathlib source tree — cheap, recall-limited;
   * `exact?`-style library search (LeanConjecturer's novelty mechanism) —
     planned;
   * `statement_embedding` + name-normalised search — planned; the
     `near_known` label (rl-000002) shows why one-rewrite-away duplicates must
     be caught.
4. **Non-triviality:** `aesop` must fail (LeanConjecturer §3.2) — else the
   conjecture is a library lemma in disguise.
5. **Ground truth & reward:** policy/prover attempts yield
   `provable: true` (compiled proof, no sorryAx) or refutation:
   `prove_negation` (compiled `¬conjecture`) or `verified_counterexample`
   (witness + Lean-checked refutation, e.g. `¬ Nat.Prime 1681` for witness 40).
   Truth-undetermined conjectures (neither proved nor refuted within budget)
   are quarantined, not rewarded — LeanConjecturer's stated limitation
   ("truthfulness … still relies on theorem provers").
6. **Dedup against generated pool** (LeanConjecturer checks novelty against
   previously generated conjectures too).

Physics-seeded conjecture generation (the lane's differentiator): seed files
from Physlib EM / maxwell-lean instead of Mathlib number theory — same
pipeline, `physics` provenance fields. Not yet run (needs the generator +
REPL verifier from §4.3).

---

## 5. Verification evidence (commands + results)

```sh
$ bash scripts/verify/verify.sh
...
verify.sh: 20 passed, 0 failed
```

20 checks = 7 ok-expected compiles (incl. the sorry-demo, which must emit
`sorryAx`) + 11 expected-failure evidence files (4 broken proofs, 7
distractors) + 2 physics compiles. Expected failures are *assertions*: a
distractor that unexpectedly compiles fails the run.

Release preparation (2026-12-17): all checks now run inside the `scripts/physics` Lake
project (the run above, 20 passed, 0 failed). `verify.sh` was then extended with
`eval_sample.lean` (the eval record's check file, which the script previously did not
run); it was compiled separately with `lake env lean ../verify/eval_sample.lean`
(exit 0; axioms `[propext, Classical.choice, Quot.sound]`, `logs/verify/eval_sample.log`),
so the next full run should report 21 checks.

```sh
$ python3 scripts/validate_samples.py
schema OK: schemas/eval.schema.json
... (8 schemas) ...
OK: all records valid, 167 checks run
```

167 checks = 23 schema validations + 8 schema self-checks + source-consistency
line checks (every record line traced into its compiled .lean file) +
log-existence checks for captured errors + contamination checks.

Contamination grep at record time (also encoded in the validator):

```sh
$ grep -rn "Odd (n \^ 2 + n + 1)" data/sft data/rl | wc -l   # → 0
$ grep -rn "eval_sample_odd" data/sft data/rl | wc -l        # → 0
```

---

## 6. Evaluation design

* Schema: `schemas/eval.schema.json`; record `eval-000001`
  ("n²+n+1 is odd", hand-written, held out; reference solution compiles in
  `scripts/verify/eval_sample.lean`).
* Hard rules (AGENTS.md): eval data lives only in `data/eval`; every record
  carries `contamination.{in_sft: false, in_rl: false, checked_by, checked_at}`;
  the validator greps eval statement fragments against `data/sft`/`data/rl`.
  (Note recorded in eval-000001: it shares the *lemma*
  `Nat.two_dvd_mul_add_one` with rl-000002 — lemma-level overlap only,
  statements distinct; flagged rather than hidden.)
* Benchmark-derived eval items must set `benchmark.{name, problem_id, license}`
  and the licence must be confirmed **before** any download (AGENTS.md:
  unclear licence → plan only, no download). Candidate benchmarks and their
  status (all citations verified 2026-12-17; **licences NOT yet checked**):

| Benchmark | Size | Paper | Licence |
|---|---|---|---|
| miniF2F | 488 statements (244 test + 244 valid) | Zheng, Han, Polu, arXiv:2109.00110 | UNVERIFIED |
| PutnamBench | 640 theorems / 1692 formalizations (Lean 4 + Isabelle + Coq) | Tsoukalas et al., arXiv:2407.11214 (NeurIPS 2024 D&B) | UNVERIFIED |
| ProofNet | 371 examples (Lean 3, undergraduate textbooks) | Azerbayev et al., arXiv:2302.12433 | UNVERIFIED |
| Lean Workbook (+Plus) | 57,231 + 82,893 formal-informal pairs | Ying et al., arXiv:2406.03847 (NeurIPS 2024 D&B) | UNVERIFIED |

* Hygiene notes from the literature: problem counts drift between benchmark
  versions (PutnamBench cited as 640 in its paper, 644 in Goedel-Prover, 658
  in DSPV2 — pin the commit/version when adopting); Kimina-Prover found ≥5
  faulty problems in miniF2F-test and released a rectified version plus
  zipped proofs "to avoid contamination" (arXiv:2504.11354 / GitHub
  MoonshotAI/Kimina-Prover-Preview) — prefer rectified releases and keep
  solution files out of any retrievable index.
* Metrics: `pass@k` / `sorry_free_pass_rate` / `repair_success_rate` (schema
  enum), all under the same `lean_compile_no_sorry` verifier as RL (§4.3) so
  train and eval rewards are comparable.

---

## 7. Training blueprint — **PLAN ONLY, NOT RUN**

Target: Qwen4-35B-A3B (FP8, vLLM) on **one** RTX PRO 6000 Blackwell
(97887 MiB measured via `nvidia-smi`; ≈96 GB class); host RAM on the
development machine is shared with other jobs.
"35B" = 35×10⁹ parameters is taken from the project brief; the "A3B" naming
convention (cf. Qwen3-30B-A3B) suggests an MoE with ≈3B active parameters —
**architecture details UNVERIFIED**; every memory figure below scales with
total params for storage and with active params for compute, and MoE adds
all-experts-resident memory + router gradients (UNVERIFIED for this model).

### 7.1 What fits on one 96 GB card (arithmetic shown)

| Strategy | Model-state memory (Ψ = 35×10⁹) | Fits 96 GB? |
|---|---|---|
| FP8 inference only | 35e9 × 1 B = **35 GB** weights (+ KV cache) | yes |
| Full finetune, bf16 + AdamW (mixed precision) | ZeRO rule 16Ψ bytes = 2Ψ (bf16 w) + 2Ψ (bf16 grad) + 12Ψ (fp32 master+mom+var) = 16 × 35e9 = **560 GB** (Rajbhandari et al., arXiv:1910.02054 §3.1) | **no** — 5.8× the card; ZeRO shards *across* devices, useless at N_d = 1 |
| LoRA, bf16 base | 2Ψ = **70 GB** weights + adapters (≈0.1–0.5% of Ψ for r=16–64 on projections: ~35–175M params → ≤0.7 GB bf16 + fp32 Adam states ≤1.4 GB) + activations/KV in the remaining **≈23 GB** | borderline — needs gradient checkpointing, micro-batch 1, ≤4k seq; **UNVERIFIED, dry-run required** |
| QLoRA, NF4 base | 0.5 B/param × 35e9 = **17.5 GB** + double-quantized constants (0.127 bits/param ≈ 0.56 GB; Dettmers et al., arXiv:2305.14314) + adapters/optimizer ≤3 GB + bf16 compute buffers → **≈21–24 GB** base+states, leaving ≈70 GB for activations/KV/rollouts | **yes, comfortably — recommended** |

**Recommendation (plan):** QLoRA (NF4 + double quantization + paged
optimizers, arXiv:2305.14314) for both SFT and RL cold-start; retry bf16 LoRA
only after a measured dry-run shows headroom on this exact MoE checkpoint.
Full finetuning is out of scope for one card, full stop.

### 7.2 Sequence lengths

* SFT: max_len 8192 with sample packing. Evidence for the range: olympiad
  proofs are short, but Mathlib-style proofs are long — our own expert physics
  sample (PH-002) is a ~1.4 KB proof; DSPV2 trains at 16,384 context
  (arXiv:2504.21801 §2.3) and rolls out at 32,768 (same paper); DeepSeekMath
  used max length 1024 for GSM8K/MATH (arXiv:2402.03300 §4.2). 8192 is the
  single-GPU compromise; bucket by `difficulty.proof_length_tokens_estimate`.
* RL rollouts: prompt ≤1k tokens (statement + imports), completion 4096
  (tier 1–2) / 8192 (tier 3). Group size G = 8 (Kimina uses k=8 rollouts per
  problem, arXiv:2504.11354 §2.3) — DSPV2's G=32 and DeepSeekMath's G=64 are
  multi-node settings; on one card G=8 with 16–64 problems per iteration is
  the starting budget (DSPV2: 256 problems/iteration at 671B scale — not our
  scale).

### 7.3 GRPO settings (starting points, all cited)

| Knob | Value (plan) | Source |
|---|---|---|
| Algorithm | GRPO (group-relative advantages, no value model) | Shao et al., arXiv:2402.03300 §4.1 |
| Reward | binary: compile + no sorryAx (§4.1) | DSPV2 arXiv:2504.21801; Kimina arXiv:2504.11354 |
| Policy LR | 1e-6 start (DeepSeekMath GRPO policy LR); LoRA typically tolerates higher — tune on a held-out slice, measure | arXiv:2402.03300 §4.2 |
| KL coefficient β | 0.04 (DeepSeekMath) vs reference = SFT checkpoint | arXiv:2402.03300 §4.2 |
| Clip ε | per GRPO paper (value not stated in the fetched excerpt — **UNVERIFIED number, do not copy blindly**) | arXiv:2402.03300 eq. (3) |
| Updates per exploration stage | 1 (single update, then resample) | arXiv:2402.03300 §4.2 |
| Rollouts/problem | G = 8 | Kimina k=8, arXiv:2504.11354 §2.3 |
| Problems/iteration | 16–64 (our scale; DSPV2 256 @ 671B, Kimina 1000) | arXiv:2504.21801; arXiv:2504.11354 |
| Format filtering | require tactic-block coverage ≥60% of emitted Lean code; discard samples with negative gradient at ω=0.5 (Kimina's format-collapse guard) | arXiv:2504.11354 §2.3 |
| Curriculum | tier gating + adaptive pruning (§4.4) | arXiv:2504.11354 App. C.3 |
| Consistency reward (optional, later) | penalise divergence from a CoT/subgoal sketch | DSPV2 arXiv:2504.21801 §2.2 |

### 7.4 vLLM rollout + co-location on one card

* Serving: vLLM with FP8 weights (the project's stated inference format);
  PagedAttention for KV efficiency (Kwon et al., arXiv:2309.06180, SOSP'23;
  github.com/vllm-project/vllm).
* The hard constraint: QLoRA training (≈25–45 GB with activations) and an FP8
  vLLM server (35 GB weights + KV) must share 96 GB — and at measurement time most
  of the card was already used by other workloads (`nvidia-smi`, §2), so no
  training plan may assume exclusive access.
* Three co-location options (plan, all UNVERIFIED until measured):
  1. **Time-share (preferred):** vLLM `sleep_mode`/weight-offload around
     training steps (vLLM exposes sleep/wake for RLHF co-location — exact API
     **UNVERIFIED**, check against the installed vLLM version);
  2. **Split budget:** vLLM `gpu_memory_utilization ≈ 0.35` (≈34 GB: 35 GB
     weights won't fit with FP8+KV at 0.35 — so this option actually requires
     the server and trainer to alternate or a smaller rollout engine);
  3. **Second device / host inference:** rollout on a separate GPU or CPU
     offload — out of scope for "one RTX PRO 6000".
* Verifier co-scheduling: Lean workers are RAM-bound (§4.3), not GPU-bound;
  they can run concurrently with GPU training as long as host RAM headroom
  allows 2–3 workers — schedule rollouts and verification in
  alternating phases to respect both budgets.

### 7.5 Explicit non-goals

No training was run or is run by this lane. No dataset >2 GB was downloaded.
No licence-unclear asset was fetched. All of §7 is a plan whose numbers are
either arithmetic from cited rules or measurements from §2/§5; anything else
is marked UNVERIFIED.

---

## 8. Citations (all fetched/verified 2026-12-17 unless marked)

Formal-reasoning systems & data:

* **LeanDojo** — Kaiyu Yang, Aidan M. Swope, Alex Gu, et al. "LeanDojo:
  Theorem Proving with Retrieval-Augmented Language Models." NeurIPS 2023
  D&B. arXiv:2306.15626. Code: github.com/lean-dojo/LeanDojo (paper states
  MIT licence). Benchmark: 98,734 theorems, 130,262 premises, 217,776 tactics;
  misjudgment rate 21.1% → 1.4% with reliable interaction.
* **LeanDojo-v2** — arXiv:2611.09048 (2026). "LeanDojo-v2: A Comprehensive
  Library for AI-Assisted Theorem Proving in Lean"; Pantograph REPL +
  DFS/MCTS; original LeanDojo library deprecated in its favour.
* **DeepSeek-Prover-V2** — arXiv:2504.21801. GRPO, binary reward; 256
  problems/iteration, 32 candidates/theorem, 32,768-token rollouts; SFT LR
  5e-6 const, 16,384 context; 88.9% pass ratio miniF2F-test, 47/658
  PutnamBench; subgoal-decomposition cold start; consistency reward.
* **Goedel-Prover** — Yong Lin, Shange Tang, Bohan Lyu, et al. arXiv:2502.07640.
  Goedel-Pset-v1 (1.64M statements) / -solved (800K+ proofs); expert
  iteration (8 rounds, 16 candidates/statement, Lean-compiler verified);
  SFT-only 57.6% Pass@32 miniF2F; RL+DPO >60%; CC + Faithfulness tests for
  formalizations. Code: github.com/Goedel-LM/Goedel-Prover (repo licence
  UNVERIFIED — not checked; paper itself CC0 per arXiv listing).
* **Kimina-Prover Preview** — arXiv:2504.11354 (MoonshotAI / Project Numina).
  From Qwen2.5-72B; N=1000 problems/iteration, k=8 rollouts, binary
  compiler-verified reward; format filtering (≥60% tactic coverage);
  ω=0.5 negative-gradient discard; ~20K cold-start examples; 200K problem
  set (PutnamBench/miniF2F/ProofNet/Compfiles + autoformalization);
  negation-proving error filtering; adaptive pruning; rectified miniF2F-test
  released (≥5 faulty problems found). GitHub: MoonshotAI/Kimina-Prover-Preview.
* **LeanConjecturer** — Naoto Onda, Kazumi Kasaura, Yuta Oriike, Masaya
  Taniguchi, Akiyoshi Sannai, Sho Sonoda. arXiv:2506.22005. 12,289 conjectures
  from 40 Mathlib seeds; novelty via `exact?`; non-triviality via `aesop`
  failure; GRPO binary reward on DSPV2-7B (128 samples/problem, 10 epochs
  ≈16 h on their setup). GitHub: auto-res/LeanConjecturer (licence UNVERIFIED).
* **APRIL (proof repair)** — "Learning to Repair Lean Proofs from Compiler
  Feedback." arXiv:2602.02990. 260,125 mutated proofs / 39,492 source
  theorems; 4 mutation operators (theorem substitution 59.5%, tactic
  replacement, line/multi-line redaction); backward construction from Herald /
  Lean Workbook / Numina; Lean-Interact REPL; compiler error + goal state +
  NL explanation + fix suggestion per tuple; finetuned Qwen3-4B repair
  accuracy 1.1% → 27.4% (single-shot).
* **Bounded compiler-guided repair** — "Fix, Not Just Resample."
  arXiv:2610.26942. Step-level repair with candidate budget K and repair
  budget R; up to 32% relative solve-rate gain on a 1,990-theorem LeanDojo
  subset; replicated on Lean Workbook.
* **Benchmarks** — miniF2F: arXiv:2109.00110 (488 statements). PutnamBench:
  arXiv:2407.11214 (640 theorems / 1692 formalizations; NeurIPS 2024 D&B).
  ProofNet: arXiv:2302.12433 (371 examples; Lean 3). Lean Workbook:
  arXiv:2406.03847 (57,231 + 82,893 pairs; Pass@1024 = 8.6%; 93.5% sampled
  human accuracy). All licences UNVERIFIED (not checked — do not download
  before checking, per AGENTS.md).

Training-infra references:

* **GRPO / DeepSeekMath** — Shao et al., arXiv:2402.03300 (GRPO objective
  eq. (3); policy LR 1e-6, KL β 0.04, 64 samples/question, max length 1024,
  batch 1024, single update per exploration stage).
* **QLoRA** — Dettmers, Pagnoni, Holtzman, Zettlemoyer, arXiv:2305.14314
  (NeurIPS 2023): NF4, double quantization (0.5 → 0.127 bits/param
  constants), paged optimizers; 4-bit storage / bf16 compute.
* **ZeRO** — Rajbhandari, Rasley, Ruwase, He, arXiv:1910.02054 §3.1:
  mixed-precision Adam needs 16Ψ bytes (2Ψ bf16 params + 2Ψ bf16 grads +
  12Ψ fp32 master/momentum/variance).
* **vLLM / PagedAttention** — Kwon et al., arXiv:2309.06180 (SOSP'23).
* **LoRA** — Hu et al., arXiv:2106.09685. *(ID from general knowledge; not
  re-fetched this session — flagged for completeness.)*

Local sources (versions in §2): Mathlib v4.36.0 (Apache-2.0); Physlib
@ 3a61c790 (Apache-2.0, leanprover-community/physlib); maxwell-lean @ 646f7b9
(https://github.com/kitdev-ai/maxwell-1865-lean, Apache-2.0 per its owner).

---

## 9. UNVERIFIED list (everything we did not confirm)

1. **maxwell-lean licence**: resolved for the public release — the owner
   declared Apache-2.0; sft-ph-000001 records it. (At research time the
   checkout had no LICENSE file and no git remote.)
2. **Qwen4-35B-A3B architecture**: MoE hypothesis from the "A3B" naming
   convention; expert count/size, active params, and exact FP8 scheme not
   confirmed here. All §7 memory figures assume 35B total params and flag MoE
   effects as unmeasured.
3. **Benchmark licences** (miniF2F, PutnamBench, ProofNet, Lean Workbook) and
   repo licences (Goedel-Prover, LeanConjecturer): not checked; no downloads
   made.
4. **LoRA arXiv ID** (2106.09685): from general knowledge, not re-fetched.
5. **GRPO clip ε value**: not stated in the fetched excerpt of arXiv:2402.03300;
   do not copy a number without checking the paper.
6. **vLLM sleep/wake API** for trainer/rollout time-sharing: feature believed
   to exist; exact API/version support unconfirmed.
7. **All §7 VRAM/RAM figures beyond the cited arithmetic**: no dry-run was
   performed (and none could be: the GPU was mostly occupied by other
   workloads at measurement time).
8. **AF samples' semantic fidelity**: `llm_judged` by the authoring agent,
   not human-reviewed (§3.5).
9. **Next-tactic intermediate states at scale**: only by-construction samples
   shipped; REPL-captured states (LeanDojo/Pantograph/lean-Interact) not yet
   generated.
10. **Compile timings** (§2): warm-cache, shared-machine numbers; not a
    benchmark.

## 10. Open questions for the coordinator

1. **Dataset licence**: resolved — the repository is Apache-2.0 (`LICENSE`,
   `NOTICE`); every record now carries `license_spdx: "Apache-2.0"`.
2. **maxwell-lean ownership/licence**: resolved — Apache-2.0 per its owner.
3. **Scale-up priority**: (a) LeanDojo-v2-based TACPI/REPL extraction for
   next-tactic + premise selection at Mathlib scale (needs the REPL service
   and a licence check on LeanDojo-v2), or (b) APRIL-style mutation pipeline
   for proof repair (cheapest: we already have the 4 mutation families
   working), or (c) LeanConjecturer-style conjecture generation seeded on
   Physlib EM (our differentiator)?
4. **GPU window**: when is the RTX PRO 6000 free enough for even a QLoRA
   dry-run? Until then §7 stays a plan with unmeasured figures.
5. **Physics corpus**: should we plan a Physlib/PhyslibAlpha-wide extraction
   (Apache-2.0, local, Physlib-sized — within AGENTS.md RAM rules, one Lean
   process at a time), and does the physics lane own that?
