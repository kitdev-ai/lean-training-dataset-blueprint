# Extraction lane — findings, tool evaluation, results

Lane owner: `lungfish` worker (task_9e23a2f50590). Date: 2026-12-17.
Rules: repo `AGENTS.md` (no training, no fabrication, Lean-verified proofs only,
RAM limits, licences cited). Pipeline usage: [`scripts/extract/README.md`](../scripts/extract/README.md).

Everything below marked **VERIFIED** was run on this machine in this session
(commands in the appendix); everything else is marked **UNVERIFIED**.

## 1. Summary

- Built `lean-extract` (`scripts/extract/extractor/Extract.lean`), a single-file
  Lean 4 extractor that runs via `lake env lean --run` from a target project root.
  It re-elaborates each source file with Lean's **public** frontend API and emits,
  per declaration: name (from environment diffing), kind, line range, docstring,
  statement, proof text, pretty-printed type, imports, module, and — with
  `--tactics` — tactic-level goal states (goals before/after each tactic).
- Chosen over LeanDojo-v2 tracing, jixia, Pantograph, the community REPL and
  `lean --json` after evaluating all five (section 2). jixia and metalib-era
  frontends do **not** work unmodified on Lean v4.36.0; `lean --json` no longer
  dumps info trees; the custom driver is the lightest option that does.
- Extraction ran over maxwell-lean (13/13 files), lean-physics-lib (12/12) and
  Physlib+QuantumInfo (656/872 files; run stopped and finalized 2026-12-18, the
  runner is resumable):
  **9,435 declarations, 100% Lean-verified (zero elaboration errors),
  442,179 tactic-level goal states, 0 sorries** (section 4.2). PhyslibAlpha
  excluded — not a default lake target, its 957 files have no oleans.
- Mathlib-scale data is **not** traced locally (AGENTS.md RAM rule); section 5
  documents the published-dataset route.

## 2. Tool evaluation

Target toolchain: `leanprover/lean4:v4.36.0`, commit
`611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9` (**VERIFIED**: `lean --version` in
`../maxwell-lean` via ELAN_HOME from AGENTS.md; commit
confirmed via GitHub API for that SHA).

### 2.1 `lean --json` (built-in) — REJECTED (insufficient)

**VERIFIED**: in v4.36.0 `lean --help` describes `--json` as "report Lean output
(e.g., messages) as JSON (one per line)" — i.e. *messages* only. Experiment:
elaborating a file containing `#check Nat.add` and a `sorry` theorem produced two
JSON lines (the `#check` info message and the `hasSorry` warning) and nothing
else; no declaration list, no tactic states, no positions beyond message spans.
The historical full info-tree dump is not available from the CLI in this version.

### 2.2 jixia (frenzymath/jixia) — REJECTED for v4.36.0 (build fails; patchable)

- Repo: <https://github.com/frenzymath/jixia>, licence **Apache-2.0** (**VERIFIED**:
  GitHub API `license.spdx_id`; file headers say "Released under the Apache 2.0
  license as described in the file LICENSE"). Static analyzer for Lean 4 built
  for ML data extraction (declarations, symbols, elaboration/tactic info,
  line-by-line proof states). Used to build the HERALD dataset from Mathlib4
  (paper: <https://proceedings.iclr.cc/paper_files/paper/2025/file/8c2bb821410066459be64d03a4dc5719-Paper-Conference.pdf>,
  ICLR 2025) — **UNVERIFIED** beyond the paper abstract found via search.
- Version support: tags up to `v4.28.0-rc1`; `main` targets `leanprover/lean4:v4.29.0`
  (**VERIFIED**: GitHub API branches/tags + `lean-toolchain` on `main`). No 4.3x
  release exists.
- Build attempt (**VERIFIED**, this session): cloned `main` @ `3a950848` to
  `tools/jixia` (gitignored), set `lean-toolchain` to v4.36.0, `lake build`:
  - dependencies **metalib** (frenzymath/metalib @ `3163e92`, Apache-2.0) and
    **lean4-cli** build cleanly on v4.36.0;
  - `Analyzer/Process/Declaration.lean` **fails**: Lean 4.36 made `Syntax` a
    multi-constructor inductive (anonymous-constructor notation `⟨…⟩` rejected:
    "The expected type `Syntax` has more than one constructor") and the private
    core declaration APIs it copies (`mkDefView`, `elabModifiers`, …) changed;
  - `Analyzer/Process/Elaboration.lean` **fails**: exhaustive `match` on
    `Lean.Elab.Info` missing the new 4.36 constructor `Info.ofChoiceResolutionInfo`.
- Verdict: closest existing tool to our needs, but no v4.36.0 support and its
  declaration plugin depends on unstable private core APIs. Porting it is
  possible (two files) but was out of scope once the public-API driver (2.6)
  worked. jixia remains the right tool if/when a 4.36 branch appears — or for
  Mathlib-scale work on a matching toolchain.

### 2.3 LeanDojo-v2 (lean-dojo/LeanDojo-v2) — REJECTED as local extractor; candidate for Mathlib-scale traces

- Repo: <https://github.com/lean-dojo/LeanDojo-v2>, licence **MIT** (**VERIFIED**:
  GitHub API). Original LeanDojo (<https://github.com/lean-dojo/LeanDojo>, MIT,
  **VERIFIED**) is deprecated in favour of v2 (their README).
- Lean 4 tracing works by instrumenting the repo with their `ExtractData.lean`
  ("produced a command AST, premises and a tactic trace on Lean 4.35.0" —
  their docs/ITPEval page; **UNVERIFIED** first-hand). Requires Python ≥ 3.11,
  a torch/training stack via `pip install lean-dojo-v2`, and a
  `GITHUB_ACCESS_TOKEN` for their repository pipeline.
- Their docs estimate tracing Mathlib at ~1 h on 32 CPUs / 32 GB RAM — far beyond
  this machine's AGENTS.md RAM rule for local tracing, and tracing recompiles
  the target repo (would modify the Physlib checkout, which AGENTS.md forbids).
- Version pin risk: instrument tested on 4.35.0; we are on 4.36.0.
- Verdict: not used locally. Kept as the reference for the Mathlib-scale plan
  (section 5): their published/cached traced repos are the natural source.

### 2.4 Pantograph (leanprover-community/pantograph) — REJECTED (wrong tool)

Interactive Lean prover (tactic-state exploration, sorry filling), not a batch
extractor. Per the LeanDojo-v2/ITPEval docs, PyPantograph pins Pantograph 0.3.19
which "declares Lean 4.33.1" and whose recorded build passed on Lean 4.35.0
(**UNVERIFIED** first-hand). GitHub API returned no licence info for
leanprover-community/pantograph — licence **UNVERIFIED**. Verdict: skip for
extraction; potentially relevant to the RL lane (proof search) later.

### 2.5 leanprover-community/repl — REJECTED (wrong tool)

"A simple REPL for Lean 4, returning information about errors and sorries"
(**VERIFIED**: GitHub API repo description), licence **Apache-2.0** (**VERIFIED**:
GitHub API). An interactive service, not a batch extractor. Verdict: skip;
candidate for RL-lane sorry checking.

### 2.6 CHOSEN: custom minimal driver `lean-extract` (this lane)

**VERIFIED** working on Lean v4.36.0 (smoke tests + real extractions, section 4).

Design (all public/stable API surface; ~600 lines, `scripts/extract/extractor/Extract.lean`):

1. Bootstrap the frontend exactly like lake/lean would:
   `Lean.Parser.parseHeader` → `Lean.Elab.processHeader (leakEnv := true)` →
   `Lean.Elab.Frontend.processCommand` loop. Imports resolve from the target
   project's built oleans via `lake env`; **nothing is written to target checkouts**.
2. **Declaration names come from diffing `Lean.Environment.constants` before and
   after each command** — authoritative, no fragile syntax parsing (this is what
   broke jixia on 4.36). Auto-generated names (instances) and structure/inductive
   families are captured correctly; the primary name is the root of the added
   namespace (`S1` not `S1.x`).
3. **Tactic states**: every `Lean.Elab.TacticInfo` node in the command's info
   tree yields the tactic syntax + `goalsBefore`/`goalsAfter` metavariables;
   goals are pretty-printed by re-running the goal printer in the recorded
   metavariable contexts (`TacticM.runWithInfoBefore/After`, vendored from
   metalib, Apache-2.0), producing infoview-style context + `⊢` type per goal.
4. **Docstring/statement/proof**: source slices. Docstrings are usually inside
   the command's syntax range (4.36 layout); a backward scan handles attributes
   (`@[…]`) between docstring and keyword. Statement/proof split at the first
   top-level `:=` (bracket/string/comment aware).
5. Runs via `lake env lean --run Extract.lean … <file>` — **no custom binary**
   (the lake exe path hit unreliable incremental-rebuild caching in this
   environment: stale "Replayed" artifacts; see section 6).

Lean 4.36 API findings that shaped the driver (each **VERIFIED** by probe/build
errors this session; probes were removed after the API was pinned down):

- `String.Pos` became a dependent type (`String → Type`); byte offsets live on
  `String.Pos.Raw.byteIdx`; source slicing done via `String.toUTF8` /
  `ByteArray.extract` / `String.fromUTF8?`.
- `Syntax` became a multi-constructor inductive type (broke jixia's `⟨…⟩`).
- New `Lean.Elab.Info` constructor `ofChoiceResolutionInfo` (broke jixia's match).
- `enableInitializersExecution` **must** run before `importModules
  (loadExts := true)` (used by `processHeader`) — otherwise every import fails
  ("import failed, trying to import module with anonymous name" + panic). This
  is why metalib's 4.24-era bootstrap (and jixia without `-i`) breaks on 4.36.
- Declaration command layout: `Command.declaration` wraps
  `[declModifiers, <actual kind>]`; `class` parses as `structure` with a
  `classTk` first token.
- `Lean.Elab.TacticInfo.goalsBefore/goalsAfter : List MVarId` with
  `mctxBefore/mctxAfter`; metalib's `runWithInfoBefore/After` pattern compiles
  and works on 4.36.
- `Message.toString : BaseIO String`; `BaseIO.toIO` exists but lifting into
  `FrontendM` hit monad ambiguity — error records carry severity kind + line
  only (documented limitation).
- `Message.pos : Lean.Position` (line/column) — used directly for error lines.

## 3. Pipeline

See [`scripts/extract/README.md`](../scripts/extract/README.md) for usage and the
record schema (`lean-decl-v1`). Key properties:

- **Provenance in every record**: project, repo URL (null for local-only
  projects), commit at extraction, licence, file, module, line range, imports,
  Lean version, extraction date.
- **Verification semantics**: `verified: true` ⟺ the file re-elaborated with
  **zero errors** under Lean v4.36.0 during extraction (the three projects are
  additionally pre-built by lake, so every declaration also has a compiled
  olean). Files with errors are kept but flagged; downstream lanes should filter
  on `verified`.
- **Resumable, one Lean process at a time** (`run_project.sh`, `_log.tsv` with
  per-file status/elapsed/RSS).
- Data layout: `data/raw/extracted/<project>/…json` and
  `data/raw/declarations/<project>.jsonl` are gitignored
  (`.gitignore: data/**/raw/`); only the 200-record sample is committed.
- **Committed sample** (`data/samples/declarations_sample_200.jsonl`, ~3 MB):
  stratified selection — up to 40 lean-physics-lib + 60 maxwell-lean records,
  remainder best Physlib records (scoring: docstring +2, tactic trace +3,
  theorem/lemma +1); tactic traces slimmed for the sample (≤8 steps, ≤4 goals
  per side, long strings truncated, totals kept in `count_total`/`*_total`).
  Full untruncated records stay in `data/raw/declarations/`.
- **QA**: `python3 scripts/extract/qa.py` checks schema, duplicate ids,
  verified flags, stale-extractor patterns, sorries, tactic-trace shape.

Licences of extracted sources (updated 2026-12-18): Physlib **Apache-2.0**
(`LICENSE` file, commit `3a61c790…`); maxwell-lean **Apache-2.0** (published as
`github.com/kitdev-ai/maxwell-1865-lean`) and lean-physics-lib **Apache-2.0**
(published as `github.com/kitdev-ai/ai-physics-lean`) per the task coordinator
on 2026-12-18 — both repos verified public + Apache-2.0 via GitHub API the same
day. The local checkouts contain no LICENSE file and none was added, per
coordinator instruction; provenance in `scripts/extract/projects.json` records
the licence source.

## 4. Results and counts

Extraction window: 2026-12-17 21:55 onwards (relaunched 22:06 after fixing an
output-channel bug: `lean --run` printed the extractor's own elaboration warnings
on stdout; the runner now uses `--out`). Machine was heavily contended by other
agents during parts of the run (load average peaked ~28, ~0 GB available RAM);
per-file times below reflect that.

Commands producing these numbers (appendix A has the full log):

```sh
# counts per project (files processed, declarations, tactics):
python3 scripts/extract/normalize.py
cat data/raw/declarations/_summary.json
```

### 4.1 Per-file extraction performance (measured)

| file | imports | wall | max RSS | note |
|---|---|---|---|---|
| `/tmp/opencode/lean_probe/hello.lean` (2 decls) | Init | 0.5 s | — | smoke test |
| `MaxwellLean/Calculus.lean` | Mathlib (full) | 29.5 s (quiet machine) / 319 s (contended, first file) | 8.2 GB | `--tactics` |
| `Physlib/ClassicalMechanics/Basic.lean` | 2 modules | 2.6 s | 2.0 GB | doc-only file, 0 decls |

Heavy files import the full Mathlib environment (≈6.6–8.5 GB RSS per process,
sequential — within the one-process-at-a-time rule but tight against the ~14 GB
budget when other agents run; the runner's 900 s per-file timeout guards stalls).

### 4.2 Extraction counts (final snapshot 2026-12-18; physlib run stopped at 656/872 files)

Counts from `python3 scripts/extract/normalize.py` (summary:
`data/raw/declarations/_summary.json`, gitignored; reproduce with `make normalize`).
The physlib run was stopped by the coordinator at 656/872 files and finalized
(`make finalize`: normalize + QA + sample; QA PASSED, 0 problems). The runner is
resumable: `make extract-physlib` then `make finalize` covers the remaining 216 files.

| project | files in list | files extracted | declarations | verified | docstrings | decls w/ tactics | tactic steps | errors | `sorry` text |
|---|---|---|---|---|---|---|---|---|---|
| maxwell-lean | 13 | 13/13 | 287 | 287 (100%) | 167 | 148 | 11,251 | 0 | 0 |
| lean-physics-lib | 12 | 12/12 | 112 | 112 (100%) | 76 | 82 | 5,638 | 0 | 0 |
| physlib (partial) | 872 | 656 | 9,036 | 9,036 (100%) | 4,999 | 5,689 | 425,290 | 0 | 0 |
| **total** | 897 | 681 | **9,435** | **9,435 (100%)** | 5,242 | 5,919 | **442,179** | 0 | 0 |

Declaration kinds — maxwell-lean: lemma 124, theorem 79, definition 61,
abbrev 8, instance 8, structure 6, example 1. lean-physics-lib: theorem 87,
definition 25. Physlib (snapshot): lemma 4,605, definition 1,338, instance 291,
structure 108, abbrev 105, theorem 41, `Mathlib.Tactic.scopedNS` 36,
notation 34, `Informal.informalLemmaDecl` 28, `Informal.informalDefinitionDecl` 26,
initialize 10, inductive 10, class 4, syntax 4, macro 2, mixfix 2, example 1,
UnifHint 2.

Notes:
- The former **104 records** from `set_option backward.isDefEq.respectTransparency
  false in <lemma/def>` wrappers (kind `in`) are fixed at the source: Mathlib's
  `lemma` has a bare node kind (commit 0300708, 2026-12-18), the `normalize.py`
  relabel workaround was removed, and the 44 affected files were re-extracted —
  QA now reports **0 stale records** and 0 `in`/`set_option` kinds anywhere.
- Physlib's `notation`/`macro`/`initialize`/`syntax`/`Mathlib.Tactic.scopedNS`/
  `Informal.*`/UnifHint records are commands that add constants but are not
  theorem-proving content; they are kept faithfully in `data/raw` and excluded
  from the committed sample (scoring). Downstream builders should filter by
  `kind`.
- `env_kind` for multi-constant commands (structures, `set_option`-wrapped
  theorems with `_proof_N` auxiliaries) reflects an arbitrary member of
  `names_added`; the authoritative fields are `kind` (command keyword),
  `name?` (primary/root name) and `names_added` (full set).

Tactic-trace stats (physlib snapshot): 4,232 declarations carry tactic traces;
328,874 steps total. A handful of steps (e.g. 35/875 in
`SpecialUnitary/ExponentialChart.lean`) have empty goal lists where the goal
printer hit inconsistent recorded metavariable contexts (universe-polymorphic
order-notation instances); tactic text + range are still recorded (graceful
degradation, commit b920531).

Quality checks (`python3 scripts/extract/qa.py`, snapshot): **PASSED, 0
problems** across all three projects — schema ok, no duplicate ids, 100%
verified, 0 stale patterns, 0 missed docstrings, 0 sorries, tactic-trace shape
ok.

Docstring coverage (snapshot): maxwell-lean 167/287 (58%), lean-physics-lib
76/112 (68%), physlib 3,625/6,647 (55%).

Extraction windows: 2026-12-17 21:55 → 2026-12-18 00:55 (+0530) first pass
(306 files); resumed 2026-12-18 12:59 (flock-guarded via
`/tmp/lean-build.lock`, one Lean process machine-wide) — still running at the
snapshot above. Machine contention varied (load average peaked ~28 during the
first pass); per-file times in 4.1 reflect that.

## 5. Mathlib-scale data (no local tracing) — research findings 2026-12-18

AGENTS.md forbids tracing all of Mathlib locally (RAM). Findings from direct
inspection (read-only; commands in appendix):

### 5.1 LeanDojo-v2: publishes NO hosted trace; the original project's Zenodo dataset IS a Mathlib4 trace

- **LeanDojo-v2** (lean-dojo/LeanDojo-v2, MIT, **VERIFIED** via GitHub API): the
  repo contains no hosted-trace/remote-cache code — only `cache.py` (repository
  *metadata* memoization, **VERIFIED**: full git-tree inspection of `main`).
  Tracing is self-service: clone repo → `ExtractData.lean` instrumentation →
  `DynamicDatabase`. So LeanDojo-v2 itself publishes no Lean 4 Mathlib trace.
- **LeanDojo Benchmark 4** (Zenodo, linked from the LeanDojo-v2 README as the
  "Lean 4 dataset"; original LeanDojo project, NeurIPS 2023 paper): downloaded
  and inspected the 68 MB tarball (**VERIFIED**, this session):
  - **Contents**: `random/{train,val,test}.json` (train = **118,517** Mathlib4
    theorem records; val/test = 2,000 each), `novel_premises/{train,val,test}.json`,
    `corpus.jsonl` (**5,674** file records with per-declaration premise
    entries `{full_name, code, start, end, kind}`), `licenses/` (mathlib4,
    lean4, batteries, aesop, ProofWidgets4, lean4-cli, import-graph, quote4).
  - **Theorem record format** (JSON): `{url, commit, file_path, full_name,
    start, end, traced_tactics}` where each traced tactic is
    `{tactic, annotated_tactic, state_before, state_after}` with full
    pretty-printed goal states — i.e. a genuine Lean 4 Mathlib trace with
    tactic-level proof states, directly comparable to our `lean-decl-v1`
    tactic traces (different field names/format).
  - **Pinned Mathlib commit**: `29dcec074de168ac2bf835a77ef68bbe069194c5`
    (July 2024) — **not** our toolchain's Mathlib `v4.36.0` (Dec 2026); names,
    statements and premise mappings will have drifted. Any use needs a
    commit-drift review.
  - **Licence**: dataset **CC BY 2.0** (**VERIFIED**: Zenodo metadata
    `license.id = cc-by-2.0` + `licenses/README.md` inside the tarball);
    per-dependency licences included.
- Verdict: usable Mathlib-scale source **with a 2024-commit caveat**; format is
  JSONL/JSON, convertible to our schema by a small mapping script.

### 5.2 HERALD (ICLR 2025): Apache-2.0 on Hugging Face; Mathlib commit NOT stated

- Datasets (**VERIFIED** via HF API 2026-12-18): `FrenzyMath/Herald_statements`
  (579,883 NL↔FL statement pairs, 133 MB) and `FrenzyMath/Herald_proofs`
  (44,553 NL↔FL proof pairs with `formal_theorem/formal_proof/informal_proof/
  commented_proof/header` columns, 57.9 MB). Both: **licence `apache-2.0`**
  (HF license tag), public, ungated, last modified 2025-05-13.
- Paper: "Herald: A Natural Language Annotated Lean 4 Dataset", ICLR 2025
  (arXiv 2410.10878); built from Mathlib4 (110k original theorems → 580k
  statements) using Lean-Jixia extraction.
- **Mathlib commit: UNVERIFIED** — not stated in the paper (searched), the HF
  dataset cards, or the `frenzymath/herald_translator` README. Best available
  context: paper Oct 2024; their test environment pins **Lean v4.11.0**
  (`frenzymath/lean_test_v4110`) — extraction likely from a ~2024 Mathlib4
  snapshot, exact commit unconfirmed.
- Value for us: NL↔FL pairs (statement informalisation), not tactic traces;
  complements rather than duplicates this lane's data.

### 5.3 Re-trace with this extractor on a bigger machine

`lean-extract` needs no instrumentation and works per-file; a 64–128 GB host
could run it over a Mathlib checkout at the **pinned v4.36.0** commit (no drift).
Not to be run on this machine (AGENTS.md RAM rule).

## 6. Limitations and UNVERIFIED items

Extraction heuristics (documented, conservative where possible):

- Statement/proof split at the first **top-level** `:=`. Edge cases that can
  mis-split: `let x := …` inside the statement type at depth 0; rare.
- Docstring detection: the first `/-- … -/` block in the command text is taken as
  the docstring (it usually starts the command, but may follow a
  `set_option … in` wrapper or attributes); a backward scan handles docstrings
  outside the command range, tolerating whitespace + balanced `@[…]` attributes.
  Nested block comments are not detected. In the `set_option … in` case the
  statement keeps the full wrapper text (faithful to source).
- `set_option … in <decl>` wrapper commands: the command node is not a
  declaration kind; the extractor unwraps children (depth ≤ 4) to find the
  declaration keyword, and the env-diff still attributes the wrapped theorem's
  constants (plus any auxiliary `_proof_N` definitions) to it.
- `has_sorry_text` is a **text heuristic** (proof text contains "sorry"); not an
  axiom check. Use `#print axioms`-style tooling for guarantees.
- Tactic steps are in info-tree post-order (nested tactics before their parent);
  each step carries byte `range` + `line` so consumers can re-sort to source order.
- `module` is derived from the relative path (absolute paths ⇒ `[anonymous]`).
- Error messages record severity kind + line, not text (4.36 `BaseIO` lifting
  issue, section 2.6).
- `example` commands are emitted with `name: null` (they add no constants).
- Wrapper-command keyword unwrap: `set_option … in <decl>` commands are
  unwrapped by searching children (depth ≤ 4) for a declaration-kind node.
  Fixed 2026-12-18 for Mathlib's `lemma`, a parser command with the **bare**
  node kind `lemma` (not namespaced under `Lean.Parser.Command`); before the
  fix, 104 physlib records (`set_option backward.isDefEq… in lemma …`) carried
  kind `in` and were relabelled in `normalize.py` — the workaround is
  **removed** and the 44 affected files are being re-extracted. QA flags any
  remaining `kind ∈ {in, set_option}` record; further non-core command
  keywords would need the same treatment.
- `env_kind` for multi-constant commands reflects an arbitrary member of
  `names_added` (SMap iteration order); use `kind` + `name?` + `names_added`.
- Only files whose imports are **built** can be extracted; PhyslibAlpha (957
  files) is not a default lake target (`lakefile.toml: defaultTargets =
  ["Physlib", "QuantumInfo"]`) and was excluded (**VERIFIED**: olean count 871
  vs 1,828 source files; unbuilt = 957 PhyslibAlpha + 0 else).

Environment/tooling:

- lake **exe** incremental rebuilds in this environment replayed stale artifacts
  (binary lacked freshly compiled strings after `rm -rf .lake/build`); the
  `--run` path avoids binaries entirely. **VERIFIED** phenomenon; root cause
  UNVERIFIED (possibly a lake build cache outside the project dir).
- Per-file timings on a quiet machine are **UNVERIFIED** for most of Physlib
  (only two files measured; the rest ran under contention).
- jixia's HERALD usage claims: paper found via web search; details UNVERIFIED.
- LeanDojo-v2 trace availability/format for Mathlib4 @ 4.36.0: UNVERIFIED.
- Pantograph licence: UNVERIFIED (GitHub API returned none).
- lean-physics-lib is actively developed by another lane; its commit may move
  between extraction and normalisation (recorded commit = checkout state at
  extraction time, `scripts/extract/projects.json`).

## 7. Open questions for the coordinator

1. **Physlib run completion**: the resumed run (2026-12-18, flock-guarded, one
   Lean process at a time) processes the remaining files; when it finishes, run
   `make normalize && python3 scripts/extract/qa.py && make sample` and refresh
   the section 4.2 counts. Status at report time: see the worker_done message.
2. Extractor polish (optional): make `env_kind` follow the primary name for
   multi-constant commands; handle any further non-core command keywords the
   same way `lemma` was fixed.
3. PhyslibAlpha: worth `lake build PhyslibAlpha` + extraction (957 more files,
   substantial build time/RAM), or out of scope?
4. Should the committed 200-record sample prioritise tactic-trace coverage
   (current heuristic) or statement-only records? Current sample: all 200 have
   docstrings + tactic traces (scoring), stratified 40/60/100.
5. RL lane: tactic traces here are goal-before/after per tactic — confirm the RL
   lane wants them as-is, or converted to (state, action) pairs downstream.
6. Mathlib-scale (section 5): LeanDojo Benchmark 4 (CC BY 2.0, Mathlib4 @
   `29dcec07…`, July 2024) is the only verified public Lean 4 Mathlib trace
   found; HERALD (Apache-2.0) is NL↔FL pairs without a stated Mathlib commit.
   Data-mix lane to decide whether the 2024-commit drift is acceptable.

## Appendix A — command log (key commands, this session)

```sh
# toolchain
export ELAN_HOME=../maxwell-lean/.elan
export PATH=$ELAN_HOME/bin:$PATH
cd ../maxwell-lean && lake env lean --version
#   → Lean (version 4.36.0, ... commit 611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9, Release)

# lean --json behaviour (messages only)
lake env lean --json /tmp/opencode/lean_probe/msgs.lean
#   → 2 JSON lines: #check info + hasSorry warning; no info tree

# jixia build attempt on 4.36.0
git clone --depth 50 https://github.com/frenzymath/jixia.git tools/jixia
cd tools/jixia && echo 'leanprover/lean4:v4.36.0' > lean-toolchain && lake build
#   → metalib + Cli built; Analyzer.Process.Declaration + .Elaboration failed (API drift)

# Physlib build coverage
cd ../physlib
find Physlib PhyslibAlpha QuantumInfo -name '*.lean' | wc -l          # 1827
find .lake/build/lib/lean -name '*.olean' | wc -l                     # 872 (incl. _doc)
#   unbuilt: 957 PhyslibAlpha files (defaultTargets excludes PhyslibAlpha)

# extraction runs (background, sequential, resumable)
bash scripts/extract/run_project.sh maxwell-lean ../maxwell-lean scripts/extract/lists/maxwell-lean.txt --tactics
bash scripts/extract/run_project.sh lean-physics-lib ../lean-physics-lib scripts/extract/lists/lean-physics-lib.txt --tactics
bash scripts/extract/run_project.sh physlib ../physlib scripts/extract/lists/physlib.txt --tactics

# normalise + sample + QA
python3 scripts/extract/normalize.py
python3 scripts/extract/make_sample.py 200
python3 scripts/extract/qa.py

# --- Mathlib-scale research (2026-12-18, read-only) ---
# LeanDojo-v2 licence + repo inspection (no hosted-trace code; only cache.py metadata):
#   GitHub API: repos/lean-dojo/LeanDojo-v2 -> license MIT
#   GitHub API: git/trees/main?recursive=1 -> grep cache|s3|remote|hosted -> cache.py only
# LeanDojo Benchmark 4 (the "Lean 4 dataset" linked from the LeanDojo-v2 README):
wget -O benchmark4.tar.gz 'https://zenodo.org/api/records/12740403/files/leandojo_benchmark_4.tar.gz/content'
tar -tzf benchmark4.tar.gz   # 21 entries: random/{train,val,test}.json,
                             # novel_premises/{train,val,test}.json, corpus.jsonl, licenses/
tar -xzf benchmark4.tar.gz
python3 -c "import json; d=json.load(open('leandojo_benchmark_4/random/val.json')); \
  print(len(d), sorted(d[0].keys()), sorted(d[0]['traced_tactics'][0].keys()))"
#   -> 2000 records; keys [commit, end, file_path, full_name, start, traced_tactics, url];
#      traced_tactic keys [annotated_tactic, state_after, state_before, tactic]
#   train.json: 118,517 records; corpus.jsonl: 5,674 file records; mathlib commit 29dcec074de...
# Zenodo licence: https://zenodo.org/api/records/8040109 -> license.id = cc-by-2.0
#   (+ licenses/README.md in the tarball confirms CC BY 2.0)
# HERALD licences (HF API):
#   https://huggingface.co/api/datasets/FrenzyMath/Herald_statements -> tags license:apache-2.0
#   https://huggingface.co/api/datasets/FrenzyMath/Herald_proofs     -> tags license:apache-2.0
#   paper arxiv.org/html/2410.10878 + repo README: no Mathlib commit stated (UNVERIFIED)
# Internal-project licences (coordinator statement 2026-12-18, GitHub API verified):
#   repos/kitdev-ai/maxwell-1865-lean -> exists, public, Apache-2.0
#   repos/kitdev-ai/ai-physics-lean   -> exists, public, Apache-2.0
```