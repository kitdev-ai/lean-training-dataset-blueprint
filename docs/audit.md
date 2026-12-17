# Audit of open-source Lean 4 theorem-proving datasets, benchmarks and tooling

Lane: audit · Date: 2026-12-17 · Author: dispatched worker (audit lane)
Companion file: [`schemas/sources.yaml`](../schemas/sources.yaml) (machine-readable source list).
Raw evidence (API responses, file listings, row counts) is kept in [`docs/evidence/`](evidence/).

## Method and verification legend

Per AGENTS.md: **no number in this document is invented.** Every quantitative claim is marked:

- **[VERIFIED]** — obtained by a command I ran on this machine (GitHub API via `gh`, Hugging Face
  API / datasets-server via `curl`, direct file download + local count, or a local read-only
  checkout inspection). The exact command or evidence file is cited.
- **[CITED]** — taken from a README, paper, or dataset card quoted in this document; the source
  URL is given. Not independently re-measured unless also marked [VERIFIED].
- **UNVERIFIED** — could not be confirmed; do not rely on it.

Toolchain note: our local projects (maxwell-lean, physlib checkout) use
`leanprover/lean4:v4.36.0` **[VERIFIED: `cat lean-toolchain` in both checkouts]**. Many audited
datasets target older Lean (4.8–4.26); see "Portability" below.

All GitHub metadata was fetched on 2026-12-17 with `gh api repos/<org>/<repo>` (files in
`docs/evidence/repo_*.json`); HF dataset row counts via `https://datasets-server.huggingface.co/size`
(files `docs/evidence/hfrows_*.json`); file sizes via `https://huggingface.co/api/datasets/<id>/tree/main`
(files `docs/evidence/hfsizes_*.txt`).

---

## 1. Master table

Roles: **sft** = usable as training data, **rl** = usable as RL problem set / reward source,
**eval** = benchmark (hold-out only), **tooling** = code/framework. "Type" says whether the
artifact is primarily training data, a benchmark, or tooling.

| # | Source | URL | Version / commit (as of 2026-12-17) | What it provides | Size | Lean version | Licence | Type | Role | Paper |
|---|--------|-----|-------------------------------------|------------------|------|--------------|---------|------|------|-------|
| 1 | Mathlib4 | https://github.com/leanprover-community/mathlib4 | latest release `v4.37.0` (2026-12-15) **[VERIFIED: `gh api repos/.../releases/latest`]**; local checkout (physlib's `.lake/packages/mathlib`) is v4.36.0 **[VERIFIED: `cat lean-toolchain`]** | The math library itself; source corpus for tracing SFT/RL data | 175,356 top-level `theorem`/`lemma` decls over 8,712 `.lean` files **[VERIFIED: grep count on local v4.36.0 checkout; proxy for "number of theorems", not kernel-checked count]** | v4.36.0 (local), v4.37.0 (upstream) | Apache-2.0 **[VERIFIED: repo metadata]** | library (corpus) | sft (via tracing), tooling | — |
| 2 | Physlib (+ PhyslibAlpha, QuantumInfo) | https://github.com/leanprover-community/physlib | local checkout `3a61c790` (git describe `v4.36.0-183-g3a61c790`) **[VERIFIED: `git log/describe`]**; upstream toolchain v4.36.0 **[VERIFIED: `gh api contents/lean-toolchain`]** | Physics formalization library; PhyslibAlpha = lighter-review layer for AI/large contributions (same repo, `PhyslibAlpha/` dir) **[CITED: repo README]** | Physlib: 8,771 `theorem`/`lemma` decls; PhyslibAlpha: 11,534; QuantumInfo: 1,592; 0 occurrences of `sorry` in `Physlib/` **[VERIFIED: grep counts, local checkout]** | v4.36.0 | Apache-2.0 **[VERIFIED: LICENSE file in checkout]** | library (corpus) | sft, tooling | "The Future of AI-assisted Physics…" arXiv:2610.14059 **[CITED]** |
| 3 | physlib-bench | https://huggingface.co/datasets/jgalego/physlib-bench | snapshot of Physlib `511abd5` (2026-12-01); theorem cutoff `d630c36` (2026-10-02) **[CITED: dataset card]** | Physics prover benchmark: 1,251 tasks (file-up-to-`sorry` + reference proof), baselines included | 1,251 rows **[VERIFIED: datasets-server size API]**; 10.7 MB total **[VERIFIED: HF tree API]** | checked on v4.36.0 **[CITED: card; matches our toolchain]** | Apache-2.0 **[VERIFIED: HF tags]** | benchmark | eval | — |
| 4 | LeanDojo Benchmark 4 (Lean 4) | https://doi.org/10.5281/zenodo.8040109 (record 12740403) | extracted from mathlib4 commit `29dcec074de168ac2bf835a77ef68bbe069194c5` **[CITED: LeanDojo README]**; Zenodo file 68,141,936 B, md5 `25e1ee60cd8925b9d2e8673ddcc34b4c` **[VERIFIED: Zenodo API + local md5sum match]** | Theorem statements + traced tactics/premises from Mathlib, splits `random` & `novel_premises` | train 118,517 / val 2,000 / test 2,000 per subset; `corpus.jsonl` 5,674 files **[VERIFIED: downloaded tarball, `jq length` per split]** | exact generation toolchain UNVERIFIED (benchmark is a 2023-era snapshot); current LeanDojo repo toolchain is `leanprover/lean4:v4.20.0` **[VERIFIED: `gh api contents/lean-toolchain`]**; bundled licenses: mathlib4, lean4, batteries, quote4, aesop, lean4-cli, ProofWidgets4 **[VERIFIED: tarball listing]** | Apache-2.0 (bundled component licenses) **[VERIFIED: tarball `licenses/`]** | benchmark + training data | sft, rl, eval (test split) | LeanDojo, arXiv:2306.15626 (NeurIPS 2023 oral) **[CITED: repo README]** |
| 5 | LeanDojo (toolkit, v1) | https://github.com/lean-dojo/LeanDojo | pushed 2026-12-17 **[VERIFIED: repo metadata]** | Lean REPL/tracing, ReProver models, Lean 3 + Lean 4 benchmark extraction | Lean 3 dataset: zenodo.8016385; Lean 4: zenodo.8040109 **[CITED: README]** | v4.20.0 (repo toolchain) **[VERIFIED]** | MIT **[VERIFIED: repo metadata]** | tooling | tooling | arXiv:2306.15626 |
| 6 | LeanDojo-v2 | https://github.com/lean-dojo/LeanDojo-v2 | pushed 2026-12-17 **[VERIFIED: repo metadata]** | End-to-end framework: repo tracing, lifelong dataset mgmt, SFTTrainer (LoRA), **GRPOTrainer**, RetrievalTrainer, whole-proof + proof-search agents, LeanProgress integration **[CITED: README]** | — | per-traced-repo toolchains; README suggests elan + Lean 4 (e.g. nightly) for tracing **[CITED: README Requirements]** | MIT **[VERIFIED: repo metadata + LICENSE in tree]** | tooling | tooling (sft+rl training code) | LeanDojo-v2, arXiv:2611.09048 (NeurIPS 2025 Wksp) **[CITED: README]** |
| 7 | LeanConjecturer | https://github.com/auto-res/LeanConjecturer | pushed 2026-02-01 **[VERIFIED: repo metadata]** | Pipeline generating university-level conjectures in Lean 4 from Mathlib seed files (LLM + rule-based context extraction, aesop novelty/non-triviality filters); outputs `grpo_problem.jsonl` **[CITED: README]** | paper experiment: 12,289 conjectures from 40 seed files; 3,776 syntactically valid + non-trivial (aesop-unprovable) **[CITED: arXiv:2506.22005]** | Lean 4 v4.18.0-rc1 in paper **[CITED]** | MIT **[VERIFIED: repo metadata]** | tooling (conjecture generation for RL problem sets) | tooling, rl (problem source) | arXiv:2506.22005 (Onda et al. 2025) **[CITED]** |
| 8 | LPBench | https://github.com/lp-bench/lp-bench · https://lp-bench.github.io · paper https://doi.org/10.5281/zenodo.24195212 | repo pushed 2026-12-11 **[VERIFIED]**; paper Nov 2026 **[CITED: Zenodo record]** | Research-level Lean 4 benchmark: open conjectures (prove-or-disprove), literature results, calibration problems; "theorem sandwich" QC; Comparator-based grading **[CITED: README + paper]** | 118 problems (README: 32 open, 65 literature, 21 calibration) **[CITED: README]**; paper says 117 (32/64/21) **[CITED: paper]** — discrepancy noted | Lean 4.34.1 + Mathlib v4.34.1 **[VERIFIED: `lean-toolchain` = `leanprover/lean4:v4.34.1`; README agrees]** | **no LICENSE file found** **[VERIFIED: `gh api .../license` 404, tree listing]** → treat as unclear | benchmark | eval | Zenodo doi:10.5281/zenodo.24195212 |
| 9 | VeriSoftBench | https://github.com/utopia-group/VeriSoftBench · https://huggingface.co/datasets/maxRyeery/VeriSoftBench | repo pushed 2026-10-13 **[VERIFIED]** | Benchmark of neural provers on **software verification** tasks in Lean 4 (compiler verification, type systems, ZK, smart contracts…) from 23 real-world Lean 4 repos; Docker-based verification against the actual repos **[CITED: README]** | 500 tasks **[VERIFIED: datasets-server 500 rows; README agrees]**; 8.8 MB **[VERIFIED: HF tree API]** | per-source-repo toolchains, sampled v4.8.0-rc1 … v4.26.0 **[VERIFIED: `build_config/*/lean-toolchain`]** | MIT (repo + HF dataset) **[VERIFIED: repo metadata + HF tags]** | benchmark | eval | arXiv:2602.18307 **[CITED: README]** |
| 10 | Lean-Workbook (InternLM) | https://huggingface.co/datasets/internlm/Lean-Workbook | HF dataset, Apache-2.0 tag **[VERIFIED]** | Contest-level math autoformalized to Lean 4: NL statement + answer + formal statement + proof tactic list (if found) | 140,214 entries total; splits `lean_workbook`: 57,321 and `lean_workbook_plus`: 82,893 **[VERIFIED: downloaded `lean_workbook.json` (94.5 MB), `jq` group_by split]**; README claims 57,231 + 82,893 **[CITED: card]** (90-problem discrepancy vs file); 12,823 entries carry a non-empty proof tactic array, 127,391 empty **[VERIFIED: jq counts]** | Lean v4.8.0-rc1 + matching Mathlib **[CITED: card]** | Apache-2.0 **[VERIFIED: HF tags]** | training data (mostly statement pool; proofs added by search) | sft, rl | arXiv:2406.03847 **[CITED: card]** |
| 11 | Lean-Github (InternLM) | https://huggingface.co/datasets/internlm/Lean-Github | HF dataset **[VERIFIED: exists]** | Theorems + proofs compiled from 100+ Lean 4 GitHub repos ("29K theorems" per card) | 218,866 rows **[VERIFIED: datasets-server]** vs card claim "29K theorems" **[CITED]** — rows-vs-unique-theorems relation UNVERIFIED | UNVERIFIED (card silent) | Apache-2.0 **[VERIFIED: HF tags]** | training data | sft | arXiv:2407.17227 **[CITED: card]** |
| 12 | "Lean Workbook" (therewillbecode) | https://github.com/therewillbecode/lean-workbook | pushed 2024-02-23 **[VERIFIED: repo metadata]** | Small collection of maths exercises/solutions for Lean (different artifact from #10) | not stated | UNVERIFIED | MIT **[VERIFIED: repo metadata]** | exercises | (minor) | — |
| 13 | DeepSeek-Prover-V1 synthetic dataset | https://huggingface.co/datasets/deepseek-ai/DeepSeek-Prover-V1 | HF dataset **[VERIFIED]** | Synthetic Lean 4 statements + proofs autoformalized from competition problems; paper claims pipeline produced 8M statements **[CITED: README/paper arXiv:2405.14333]** | released `dataset.jsonl`: 27,503 rows **[VERIFIED: downloaded file, `wc -l`]**; 18.7 MB **[VERIFIED: HF tree API]** | UNVERIFIED (not stated on card) | `license: other` / deepseek-license **[VERIFIED: HF tags + card]** — code MIT, models under DeepSeek Model License **[CITED: card]** | training data | sft (licence caution) | arXiv:2405.14333 |
| 14 | DeepSeek-Prover-V1.5 | https://github.com/deepseek-ai/DeepSeek-Prover-V1.5 | repo pushed 2024-08-16, created 2024-08-15; MIT code **[VERIFIED: repo metadata; the old URL `deepseek-ai/DeepSeek-Prover` now redirects here (GitHub rename), so the standalone V1 repo no longer exists at that URL]** | Inference code (RMaxTS MCTS, sampling) + eval-format datasets `datasets/minif2f.jsonl`, `datasets/proofnet.jsonl`, `minif2f_valid_few_shot.jsonl` **[VERIFIED: git tree]**; RL method = RLPAF (GRPO with proof-assistant feedback) + RMaxTS **[CITED: README/paper]**; miniF2F-test 63.5% w/ RMaxTS **[CITED: README]** | training data (SFT+RL) **not released** in repo **[VERIFIED: tree contains no training data]** | mathlib4 fork submodule `xinhjBrant/mathlib4` branch `deepseek` **[VERIFIED: .gitmodules]**; exact Lean version UNVERIFIED | MIT (code) + DeepSeek Model License (weights) **[VERIFIED: LICENSE-CODE/LICENSE-MODEL in tree; CITED: README]** | tooling + eval-format data | tooling, eval | arXiv:2408.08152 |
| 15 | DeepSeek-Prover-V2 | https://github.com/deepseek-ai/DeepSeek-Prover-V2 | repo pushed 2025 **[VERIFIED: repo metadata]**; models 7B + 671B | Cold-start data via recursive subgoal decomposition w/ DeepSeek-V3 + GRPO RL (binary verified reward) **[CITED: README/paper]**; miniF2F-test 88.9% (671B) **[CITED: README]**; released: models, `minif2f-solutions.zip`, ProverBench | ProverBench: 325 problems (15 AIME-24/25 + 310 textbook) **[VERIFIED: HF datasets-server 325 rows; README agrees]** | UNVERIFIED (README silent) | MIT (code) + DeepSeek Model License (weights) **[CITED: README badges]** | models + eval set (RL/cold-start data NOT released) **[VERIFIED: README dataset table lists only ProverBench]** | eval, tooling (method) | arXiv:2504.21801 **[CITED]** |
| 16 | Goedel-Prover (V1) | https://github.com/Goedel-LM/Goedel-Prover · https://huggingface.co/datasets/Goedel-LM/Goedel-Pset-v1 · https://huggingface.co/datasets/Goedel-LM/Lean-workbook-proofs | repos/datasets as of 2026-12-17 **[VERIFIED: repo metadata: MIT, pushed 2025-04-04]** | Statement formalizer (Numina → Lean) + iterative expert-iteration prover training **[CITED: README]**; miniF2F-test 57.6% Pass@32 **[CITED: README]** | Goedel-Pset-v1: 1,732,594 rows (problem_id, formal_statement, informal_statement — **no proofs**) **[VERIFIED: HF dataset_info + datasets-server]**; 789.3 MB **[VERIFIED: HF tree API]**. Lean-workbook-proofs: 29,750 discovered proofs **[VERIFIED: datasets-server; README agrees]** | UNVERIFIED (repo has no lean-toolchain; eval uses per-problem Lean files) | Goedel-Prover repo MIT **[VERIFIED]**; Goedel-Pset-v1 **no HF licence tag — UNVERIFIED**; Lean-workbook-proofs MIT (LICENSE file) **[VERIFIED: fetched LICENSE content]** | training data (statements) + found proofs | sft, rl | arXiv:2502.07640 **[CITED: README citation]** |
| 17 | Goedel-Prover-V2 | https://github.com/Goedel-LM/Goedel-Prover-V2 · https://huggingface.co/Goedel-LM/Goedel-Prover-V2-8B / -32B · https://huggingface.co/datasets/Goedel-LM/MathOlympiadBench | repo pushed 2025-08-27 **[VERIFIED]** | Scaffold data synthesis + verifier-guided self-correction + model averaging; expert iteration + RL pipeline **[CITED: README]**; miniF2F 84.6% (8B) / 88.0% (32B) Pass@32 **[CITED: README]**; full paper "in the coming weeks" as of README **[CITED]** | MathOlympiadBench: 360 problems (158 IMO 1959-2024, 131 IMO SL 2006-2023, 68 regional, 3 puzzles) **[CITED: README]** | UNVERIFIED | repo: **no LICENSE file** **[VERIFIED: license API 404]**; HF models Apache-2.0 **[VERIFIED: HF tags]**; MathOlympiadBench Apache-2.0 **[VERIFIED: HF tags]** | models + eval set (training data not released) | eval, tooling (method) | — (paper pending per README) |
| 18 | Kimina-Prover (Preview → project-numina) | https://github.com/MoonshotAI/Kimina-Prover-Preview · https://github.com/project-numina/kimina-lean-server · HF org `project-numina` | repo pushed 2025-07-10 **[VERIFIED]**; lean-server pushed 2026-01-11 **[VERIFIED]** | Large-scale whole-proof RL from Qwen2.5-72B; "formal reasoning pattern"; 80.7% miniF2F pass@8192 **[CITED: README + tech report arXiv:2504.11354]**; released: distilled models (1.5B/7B preview; 0.6B/1.7B/8B later), RL-0.6B/1.7B, Autoformalizer-7B, Kimina Lean Server, rectified miniF2F-test + `minif2f_test_solved.zip` **[VERIFIED: HF model list via API; CITED: README]** | RL training data **not released** (no dataset in repo/README) **[VERIFIED: README has no dataset release; repo tree has no data dir beyond solutions zip — zip not opened]** | Kimina Lean Server toolchain UNVERIFIED (no root lean-toolchain) | Preview repo: **no LICENSE file** **[VERIFIED: license API 404]**; HF models: Distill/RL Apache-2.0, Kimina-Prover-72B MIT, lean-server MIT **[VERIFIED: HF tags + repo metadata]** | models + tooling (training data not released) | tooling, eval (miniF2F fixes) | arXiv:2504.11354 |
| 19 | miniF2F | https://github.com/openai/miniF2F · Lean 4 fork: https://github.com/google-deepmind/miniF2F · updated: https://github.com/facebookresearch/miniF2F | openai repo last pushed 2023-08-16 **[VERIFIED]**; deepmind fork pushed 2026-04-23 **[VERIFIED]** | Cross-system formal olympiad benchmark; Lean folder Apache **[CITED: README]**; deepmind fork = Lean 4 translations via mathport + docstrings + false statements removed **[VERIFIED: fork README]** | 244 test + 244 valid (Lean) **[CITED: openai README table]** | Lean 3 original; Lean 4 via mathport (deepmind fork) | openai repo: root has no LICENSE file **[VERIFIED: repo metadata NOASSERTION]** but README states Lean=Apache, metamath=MIT **[CITED]**; deepmind fork Apache-2.0 **[VERIFIED: repo metadata]**; facebookresearch MIT **[VERIFIED]** | benchmark | eval | arXiv:2109.00110 |
| 20 | ProofNet | https://github.com/zhangir-azerbayev/ProofNet · Lean 4 ports: https://github.com/deepseek-ai/DeepSeek-Prover-V1.5 (`datasets/proofnet.jsonl`), https://huggingface.co/datasets/hoskinson-center/proofnet | repo pushed 2024-10-14 **[VERIFIED]** | Undergraduate-level math benchmark (autoformalization + formal proving); **original repo is Lean 3** and README directs Lean 4 users to ports **[VERIFIED: README warning]** | 371 examples (Lean 3 version) **[CITED: README]** | Lean 3 (original); Lean 4 ports vary | MIT **[VERIFIED: repo metadata]**; hoskinson-center/proofnet HF MIT **[VERIFIED: HF tags]** | benchmark | eval | arXiv:2302.12433 |
| 21 | PutnamBench | https://github.com/trishullab/PutnamBench | repo pushed 2026-12-08 **[VERIFIED]** | Putnam competition 1962–2025 formalized in Lean 4 + Isabelle + Coq; factored answers; leaderboard **[CITED: README]** | Lean 4: 672 · Isabelle: 640 · Coq: 412 (1,724 formalizations total) **[CITED: README stats table]** | Lean 4 (per-repo; UNVERIFIED exact toolchain) | per-language LICENSE files: `lean4/LICENSE` = Apache-2.0, `coq/LICENSE` = MIT **[VERIFIED: fetched both files]**; README states Isabelle Apache 2.0 **[CITED]**; root has no LICENSE **[VERIFIED]** | benchmark | eval | arXiv:2407.11214 |
| 22 | FormalMATH | https://github.com/Sphere-AI-Lab/FormalMATH-Bench · https://huggingface.co/SphereLab/FormalMATH-All / -Lite | repo pushed 2026-08-24 **[VERIFIED]** | Large Lean 4 benchmark (5,560 verified statements) + human-in-the-loop autoformalization pipeline **[CITED: README/paper]** | FormalMATH-All 5,560 rows; FormalMATH-Lite 425 rows **[VERIFIED: datasets-server for both]** | Lean 4 (UNVERIFIED exact version) | GitHub repo Apache-2.0 **[VERIFIED: repo metadata + LICENSE in tree]**; HF datasets tagged MIT **[VERIFIED: HF tags]** | benchmark | eval | arXiv:2505.02735 (EMNLP 2026 Findings) |
| 23 | Herald | https://github.com/frenzymath/herald_translator · https://huggingface.co/datasets/FrenzyMath/Herald_statements / -proofs | repo pushed 2025-06-12 **[VERIFIED]** | NL↔FL parallel corpus from Mathlib 4 (statement informalization + proof informalization + tactic/state augmentation); Herald Translator model **[CITED: README/paper]** | Statements: 579,883 rows, 126.9 MB **[VERIFIED: datasets-server + HF tree]**; Proofs: 44,553 rows, 55.2 MB **[VERIFIED]** | tested on Lean v4.11.0 **[CITED: README]** | Apache-2.0 (repo + both HF datasets) **[VERIFIED: repo metadata + HF tags]** | training data (autoformalization) | sft | arXiv:2410.10878 (ICLR 2025) |
| 24 | Lean-STaR | https://github.com/Lagooon/LeanSTaR · https://huggingface.co/datasets/ScalableMath/Lean-STaR-base / -plus | code repo pushed 2024-09-19, 45 stars **[VERIFIED: repo metadata]** | Thought-augmented tactic prediction: GPT-4-generated retrospective "thoughts" before each tactic + expert iteration **[CITED: paper/README]**; 43.4%→46.3% miniF2F Pass@64 **[CITED: abstract]** | Lean-STaR-base: 84,669 rows, 78.5 MB **[VERIFIED: datasets-server + HF tree]**; Lean-STaR-plus: 61,082 rows, 59.3 MB **[VERIFIED]**; paper: 17,256 trajectories → 52,438 thoughts from LeanDojo Benchmark 4 **[CITED]** | built on LeanDojo Benchmark 4 per paper (exact Lean version UNVERIFIED) | code repo: **no licence** **[VERIFIED: repo metadata]**; HF datasets: **no licence tag — UNVERIFIED** | training data (thought-augmented SFT) | sft | arXiv:2407.10040 (ICLR 2025) |
| 25 | InternLM-Math / StepProver | https://github.com/InternLM/InternLM-Math · HF models `internlm/internlm2_5-step-prover`, `internlm/internlm2-step-prover`, `internlm/internlm2_5-step-prover-critic` | repo pushed 2024-10-22 **[VERIFIED]** | Umbrella repo: InternLM-Math (informal+formal math LLM), StepProver (7B step prover), Lean-Github, Lean-Workbook pipelines; InternLM2.5-StepProver = critic-guided search + expert iteration (>20,000 CPU-days), miniF2F-test 65.9% **[CITED: README + arXiv:2410.15700]**; 14k proofs found in Lean-Workbook **[CITED: README news]** | see #10/#11 for datasets | Lean v4.8.0-rc1 era (Lean-Workbook card) | Apache-2.0 **[VERIFIED: repo metadata]** | models + method + datasets | sft, rl (method) | arXiv:2402.06332, 2407.17227, 2410.15700 |

### RL papers / methods (no dataset attached unless noted)

| Method | Citation (verified) | Key claim | Open artefacts |
|--------|--------------------|-----------|----------------|
| GRPO (origin) | Shao et al. 2024, *DeepSeekMath*, arXiv:2402.03300 **[VERIFIED: arXiv API title match]** | Group-relative policy optimization; basis of most Lean RL below | open paper |
| Expert iteration in formal math | Polu et al. 2022, *Formal Mathematics Statement Curriculum Learning*, arXiv:2202.01344 **[VERIFIED: arXiv API]** | Proof search interleaved with learning outperforms search-only; curriculum emerges from statement pool | open paper |
| AlphaProof (closed) | *Olympiad-level formal mathematical reasoning with reinforcement learning*, Nature 651:607–613 (2026), doi:10.1038/s41586-025-09833-y **[VERIFIED: search result/Nature page]** | AlphaZero-style RL on ~80M auto-formalized problems; IMO 2024 silver-medal level; test-time RL | **closed** — no code/data release link in paper/blog **[CITED: Nature + DeepMind blog]** |
| DeepSeek-Prover-V1.5 RLPAF | arXiv:2408.08152 **[CITED: repo README]** | RL from proof-assistant feedback (GRPO-style, binary verified reward) on top of SFT; 63.5% miniF2F | code MIT; RL data not released |
| DeepSeek-Prover-V2 | arXiv:2504.21801 **[CITED: search result]** | Cold-start CoT from subgoal decomposition + GRPO with binary Lean-verified reward | models open; data not released |
| Kimina-Prover Preview | arXiv:2504.11354 **[CITED: repo README]** | Large-scale whole-proof RL (no MCTS/PRM needed), formal reasoning pattern | models open; RL data not released |
| Lean-STaR (expert iteration + thoughts) | arXiv:2407.10040 **[CITED]** | STaR-style bootstrapping with verified proofs | datasets on HF (licence UNVERIFIED) |
| InternLM2.5-StepProver | arXiv:2410.15700 **[VERIFIED: arXiv API]** | Critic-guided search + expert iteration, >20,000 CPU-days | models + 14k discovered proofs open |
| GRPO rank-bias fix ("Rewarding the Unlikely") | arXiv:2506.02355 (EMNLP 2025) **[CITED: search result]** | Vanilla GRPO sharpens distribution; unlikeliness reward + more PPO epochs improve pass@N; competitive with DSV1.5-RL on miniF2F | **code Apache-2.0** **[VERIFIED: repo metadata `AndreHe02/rewarding-unlikely-release`]** |
| Leanabell-Prover / V2 | arXiv:2504.06122, arXiv:2507.08649 **[CITED: search results]** | GRPO with Lean-compiler outcome rewards; V2 adds verifier-integrated (error-feedback) reasoning | project states data "will be released" (ongoing) — UNVERIFIED whether released |
| StepFun-Prover Preview | arXiv:2507.20199 **[CITED: search result]** | Tool-integrated RL rollouts (Lean REPL feedback inside generation), GRPO w/o KL; 70.0% pass@1 miniF2F | tech report; release status UNVERIFIED |

---

## 2. Per-source notes and evidence

### Mathlib4 (#1)
- Commands run:
  - `gh api repos/leanprover-community/mathlib4/releases/latest` → `v4.37.0`, published 2026-12-15.
  - `cat <physlib checkout>/.lake/packages/mathlib/lean-toolchain` → `leanprover/lean4:v4.36.0`.
  - `grep -rE '^\s*(theorem|lemma)\s' .../Mathlib --include='*.lean' | wc -l` → **175,356**;
    `find ... -name '*.lean' | wc -l` → **8,712** (local v4.36.0 checkout, read-only).
- Caveat: the grep count is a *source-level proxy* (counts `theorem`/`lemma` keywords, not
  kernel-checked declarations; excludes `def`-based theorems etc.). Do not quote as "Mathlib has
  N theorems" without this caveat.
- Role: we will NOT re-trace Mathlib locally (RAM rule in AGENTS.md). Use published traces
  (LeanDojo Benchmark 4, #4) for Mathlib-scale SFT, and trace only Physlib-size targets.

### Physlib / PhyslibAlpha / QuantumInfo (#2)
- Local checkout `<physlib checkout>` at commit `3a61c790`, toolchain v4.36.0
  (commands: `git log --oneline -1`, `git describe --tags`, `cat lean-toolchain`).
- Counts (grep, read-only): `Physlib/` 8,771 · `PhyslibAlpha/` 11,534 · `QuantumInfo/` 1,592
  theorem/lemma declarations; `grep -rn sorry Physlib --include='*.lean' | wc -l` → **0**.
- PhyslibAlpha is a directory in the same repo (lower review bar, AI-friendly contributions),
  per repo README **[CITED]**. Licence Apache-2.0 confirmed in local `LICENSE`.
- This is the primary *physics* corpus for our mission and is small enough to trace locally
  (one Lean process at a time, per AGENTS.md).

### physlib-bench (#3)
- `curl https://datasets-server.huggingface.co/size?dataset=jgalego/physlib-bench` → 1,251 rows (test).
- `curl https://huggingface.co/api/datasets/jgalego/physlib-bench/tree/main?recursive=true` → total 10.7 MB.
- Card states: Physlib snapshot `511abd5` (2026-12-01), cutoff `d630c36` (2026-10-02), checked on
  Lean v4.36.0, axioms limited to `propext`/`Classical.choice`/`Quot.sound`, baselines
  (Goedel-Prover-V2-8B pass@1 0.117; hilbert-prover-8b 0.310; plain automation 0.155) **[CITED: card]**.
- Perfect fit as the physics **eval** set; also useful as an RL *curriculum hold-out check*
  (must NOT be trained on).

### LeanDojo Benchmark 4 (#4)
- Downloaded `leandojo_benchmark_4.tar.gz` (68,141,936 B) from Zenodo record 12740403;
  `md5sum` = `25e1ee60cd8925b9d2e8673ddcc34b4c` — matches Zenodo's published checksum **[VERIFIED]**.
- Counts (`jq length`): `random/{train,val,test}.json` = 118,517 / 2,000 / 2,000;
  `novel_premises/` identical sizes; `corpus.jsonl` = 5,674 lines.
- Record fields include `file_path`, `start`, `end`, `full_name`, `traced_tactics`, `commit`, `url`.
- Source commit: mathlib4 `29dcec074de168ac2bf835a77ef68bbe069194c5` **[CITED: LeanDojo README]** —
  i.e. an old Mathlib snapshot; some lemmas will have been renamed since (see Portability).
- Licences of constituent repos bundled in tarball (`licenses/`): mathlib4, lean4, batteries,
  quote4, aesop, lean4-cli, ProofWidgets4, import-graph — all Apache-family **[VERIFIED: listing]**.

### LeanDojo-v2 (#6)
- README: tracing (local + GitHub), lifelong dataset management, HFAgent/ExternalAgent/LeanAgent,
  SFTTrainer (LoRA), **GRPOTrainer**, RetrievalTrainer, whole-proof + proof-search (Pantograph),
  LeanProgress step prediction **[CITED]**. Paper arXiv:2611.09048.
- This is the most direct open-source match for our RL blueprint's *training code* (GRPO + Lean
  rewards), alongside `AndreHe02/rewarding-unlikely-release` (verl-based, Apache-2.0).

### LeanConjecturer (#7)
- Paper arXiv:2506.22005 (Onda, Kasaura, Oriike, Taniguchi, Sannai, Sonoda): 12,289 conjectures
  from 40 Mathlib seed files → 10,950 syntactically valid → 4,130 novel → 3,776 non-trivial
  (aesop-unprovable); GRPO fine-tune on 192 topology conjectures; Lean v4.18.0-rc1 **[CITED]**.
- Repo (MIT) generates `conjecture.jsonl`, `conjecture_eval_result.jsonl`, `grpo_problem.jsonl`
  **[CITED: README]**. Directly reusable for our *conjecture-generation* objective and for
  generating physics conjectures from Physlib (swap seed files).

### LPBench (#8)
- Repo README: 118 research-level problems (32 open prove/disprove, 65 literature, 21 calibration);
  Lean 4.34.1 + Mathlib v4.34.1; grading = compile + Comparator (Lean FRO checker) **[CITED]**.
- Paper (Zenodo doi:10.5281/zenodo.24195212, Nov 2026) states 117 problems (32/64/21) **[CITED]**.
- **Licence unclear**: no LICENSE file in repo (`gh api repos/lp-bench/lp-bench/license` → 404;
  tree shows only README + lean-toolchain + problem files). Per AGENTS.md rule on unclear
  licences: we may *evaluate* against it but should not fold its content into training data
  until clarified. Open question Q1.

### VeriSoftBench (#9)
- 500 tasks / 23 real-world Lean 4 repos **[VERIFIED row count; CITED task count]**; paper
  arXiv:2602.18307; MIT repo + MIT HF dataset; data file `verisoftbench.jsonl` 8.8 MB in repo
  and on HF **[VERIFIED: HF tree]**.
- Verification requires building each source repo (Docker image ~1 h per README) — heavy but
  feasible; this is our only open *software-verification* eval.

### Lean-Workbook (#10)
- Downloaded `lean_workbook.json` (94,484,955 B) and counted with `jq`:
  total **140,214**; split `lean_workbook` **57,321**, split `lean_workbook_plus` **82,893**;
  entries with non-empty `proof` (array of tactic strings): **12,823**; empty proof: **127,391**.
- Card claims 57,231 + 82,893 **[CITED]** — the `lean_workbook` split in the file is 90 entries
  larger than the card text; note before quoting.
- Fields per record: `answer`, `formal_statement`, `natural_language_statement`, `proof`, `split`,
  `tags` **[VERIFIED: jq keys]**.
- Apache-2.0; Lean v4.8.0-rc1 **[CITED: card]**. The 127,391 unproven entries are the standard
  RL problem pool (used by StepProver, Goedel, "Rewarding the Unlikely").

### Lean-Github (#11)
- HF viewer reports 218,866 rows **[VERIFIED: datasets-server]**; card/news says "29K theorems"
  **[CITED]**. Relation (rows = proof steps? multiple entries per theorem?) UNVERIFIED — parquet
  not parseable locally (no pandas/pyarrow on this box). Licence Apache-2.0 tag **[VERIFIED]**,
  but underlying per-repo licences of the 100+ scraped GitHub repos UNVERIFIED — caution for
  redistribution. Lean version UNVERIFIED.

### DeepSeek-Prover V1 / V1.5 / V2 (#13–15)
- V1 dataset: downloaded `dataset.jsonl` → **27,503 lines** (`wc -l`), 18.7 MB on HF.
  Licence tag `other` (deepseek-license) **[VERIFIED]**. Original GitHub repo
  `deepseek-ai/DeepSeek-Prover` now redirects to the V1.5 repo **[VERIFIED: gh api follows rename]**.
- V1.5 repo tree **[VERIFIED]**: `datasets/minif2f.jsonl`, `datasets/minif2f_valid_few_shot.jsonl`,
  `datasets/proofnet.jsonl`, `prover/` (RMaxTS, sampling), `mathlib4` submodule →
  `xinhjBrant/mathlib4` branch `deepseek`. No training data in repo.
- V2 README **[CITED]**: cold-start + GRPO method; releases = models (7B, 671B),
  `minif2f-solutions.zip`, ProverBench (325 problems, **VERIFIED** on HF); training data not released.

### Goedel-Prover V1/V2 (#16–17)
- Goedel-Pset-v1: dataset_info says 1,732,594 examples of (problem_id, formal_statement,
  informal_statement) **[VERIFIED: HF dataset_info YAML]**; 789.3 MB download **[VERIFIED: tree API]**.
  **No proofs included** — it is a statement/problem set for prover training, and **no licence tag**
  (UNVERIFIED — open question Q2).
- Lean-workbook-proofs: 29,750 rows **[VERIFIED]**; LICENSE file content = MIT **[VERIFIED: fetched]**.
- Goedel-Prover repo MIT **[VERIFIED]**; V2 repo has **no LICENSE file** **[VERIFIED]** while its
  HF models and MathOlympiadBench are Apache-2.0 **[VERIFIED: HF tags]**.
- V2 paper not yet published as of README ("full paper … in the coming weeks") **[CITED]**.

### Kimina-Prover (#18)
- MoonshotAI/Kimina-Prover-Preview: no LICENSE file **[VERIFIED]**; releases distilled models,
  miniF2F-test rectifications + solved-proofs zip, Kimina Lean Server **[CITED: README]**.
- Models now under `project-numina` on HF: Kimina-Prover-72B (MIT), Distill-0.6B/1.7B/8B
  (Apache-2.0), RL-0.6B/1.7B, Autoformalizer-7B **[VERIFIED: HF model API + tags]**.
- `project-numina/kimina-lean-server` MIT, pushed 2026-01-11 **[VERIFIED]** — candidate Lean
  server for our RL reward loop.
- RL training data not released **[VERIFIED: repo tree (branch `master`) contains only
  README, paper PDF, demo, images and the two `minif2f_test_solved*.zip` files — the zips were
  not opened]**.

### miniF2F (#19)
- openai/miniF2F: Lean 244 test + 244 valid **[CITED: README]**; root licence NOASSERTION but
  README states Lean folder Apache, metamath MIT **[CITED]**; last push 2023-08-16 **[VERIFIED]**.
- google-deepmind/miniF2F (Apache-2.0): Lean 4 via mathport + docstrings + false statements
  removed **[VERIFIED: README]** — prefer this or the DSV1.5 `minif2f.jsonl` for Lean 4 eval.
- Kimina reported ≥5 misformalizations in miniF2F-test and released fixes **[CITED: Kimina README]**
  — use the rectified version when possible.

### ProofNet (#20)
- Original repo is Lean 3 (371 examples) and says to use Lean 4 ports **[VERIFIED: README]**.
- Lean 4 options: DSV1.5 `datasets/proofnet.jsonl` (in repo) or `hoskinson-center/proofnet`
  (HF, MIT tag **[VERIFIED]**; row count not retrieved — UNVERIFIED).

### PutnamBench (#21)
- README stats: Lean 4 672 / Isabelle 640 / Coq 412 **[CITED]**; per-language LICENSE files
  Apache-2.0 (lean4) and MIT (coq) **[VERIFIED: fetched]**; root has no LICENSE **[VERIFIED]**.
- README asks that proofs not be published to reduce contamination **[CITED]** — relevant for
  how we store any solutions we generate.

### FormalMATH (#22)
- GitHub Apache-2.0; HF `SphereLab/FormalMATH-All` 5,560 rows and `FormalMATH-Lite` 425 rows,
  both tagged MIT **[VERIFIED: datasets-server + HF tags]**. Paper arXiv:2505.02735 **[CITED]**.

### Herald (#23)
- Repo Apache-2.0; HF datasets Apache-2.0 **[VERIFIED]**. Row counts **579,883** statements /
  **44,553** proof pairs **[VERIFIED: datasets-server]**; sizes 126.9 MB / 55.2 MB **[VERIFIED]**.
- Lean v4.11.0 **[CITED: README]**. Paper arXiv:2410.10878 (ICLR 2025) **[CITED]**.
- Same org also hosts `mathlib_informal_v4.16.0` / `_v4.19.0` and `lsv2-mathlib-v4.28.0-*`
  datasets, all Apache-2.0 tagged **[VERIFIED: HF tags]** — possible extra NL-mathlib resources
  (contents not audited).

### Lean-STaR (#24)
- Code: `Lagooon/LeanSTaR` (no licence, last push 2024-09-19) **[VERIFIED]**.
- HF datasets `ScalableMath/Lean-STaR-base` (84,669 rows) and `-plus` (61,082 rows) —
  **no licence tags** **[VERIFIED: HF API]** → UNVERIFIED; legal review needed before reuse.
- Method: GPT-4 retrospective thoughts + expert iteration; built on LeanDojo Benchmark 4.

### InternLM-Math / StepProver (#25)
- Repo Apache-2.0 **[VERIFIED]**; hosts Lean-Github + Lean-Workbook + StepProver models
  (internlm2-step-prover, internlm2_5-step-prover, internlm2_5-step-prover-critic on HF)
  **[CITED: README]**. Papers arXiv:2402.06332 / 2407.17227 / 2410.15700 **[CITED]**.
- Note: the task brief mentioned "InternLM-Math/StepProver" and TOPO-style tool-integrated
  training; I found **no verified "TOPO" artefact from InternLM** — the repo's formal-proving
  line is StepProver + expert iteration. Marked UNVERIFIED/omitted deliberately.

---

## 3. Recommendations

### For SFT (data/sft)
1. **Backbone (Mathlib-scale, no local re-trace):** LeanDojo Benchmark 4 `random/train`
   (118,517 traced theorems, Apache-family, verified) for statement→tactic-trajectory SFT.
   Its Mathlib commit is a 2023-era snapshot — treat as diversity, not as current-Mathlib ground truth.
2. **Competition/undergrad problems:** Lean-Workbook (140,214 statements; 12,823 with proofs,
   Apache-2.0) + Goedel's Lean-workbook-proofs (29,750 found proofs, MIT) — the two provenance
   chains are complementary and both permissively licensed.
3. **NL↔FL / autoformalization:** Herald statements+proofs (579,883 / 44,553, Apache-2.0).
4. **Thought-augmented proving:** Lean-STaR-base/plus **only after** licence clarification
   (currently untagged); otherwise regenerate thoughts ourselves on LeanDojo/Lean-Workbook data.
5. **Physics (mission-critical):** trace Physlib + PhyslibAlpha locally (small, Apache-2.0,
   0 sorries verified) with LeanDojo-v2 tracing; optionally Herald-style informalization for
   NL annotations. Do NOT use physlib-bench for training (eval hold-out).
6. **Avoid / caution:** Goedel-Pset-v1 (no licence tag), deepseek-license dataset (V1),
   Lean-Github (per-repo licences of scraped sources unverified), Lean-Conjecturer outputs
   (generated with OpenAI o3 — check API ToS implications before redistribution).

### For RL (data/rl + training blueprint)
1. **Problem pools:** Lean-Workbook `lean_workbook_plus` (82,893, mostly unproven — verified),
   Goedel-Pset-v1 (1.73M statements, licence caveat), LeanConjecturer-generated conjectures
   (ours, from Mathlib *and Physlib* seeds — directly matches the conjecture-generation goal).
2. **Reward:** binary Lean-compile reward is the field standard (DSV1.5/V2, Kimina, Leanabell,
   StepFun all verified citing it). Use `project-numina/kimina-lean-server` (MIT) or LeanDojo-v2's
   environment for the verifier loop.
3. **Algorithms to replicate (ranked by open-code availability):**
   - GRPO baseline + rank-bias mitigations: `AndreHe02/rewarding-unlikely-release` (Apache-2.0,
     verl-based, matches DSV1.5-RL at our scale) — best-documented open recipe.
   - LeanDojo-v2 GRPOTrainer (MIT) — integrated with tracing + datasets we already use.
   - Expert iteration (Polu et al. 2022 → Lean-STaR → StepProver → Goedel): cheapest large gain
     per GPU-hour for a 35B MoE on one 96 GB card; all methods' data provenance is open.
   - Whole-proof RL (Kimina/DSV-V2 style) as later stage; note neither released training data,
     so we would regenerate from open problem pools.
4. **Keep eval pools out of RL:** miniF2F, ProofNet, PutnamBench, FormalMATH, LPBench,
   VeriSoftBench, physlib-bench, ProverBench, MathOlympiadBench, LeanDojo `test` split.

### For eval (data/eval)
- **Primary math:** miniF2F (Lean 4, rectified where possible), ProofNet (Lean 4 port),
  FormalMATH-All/Lite (Apache/MIT), PutnamBench Lean 4 (Apache-2.0).
- **Research-level / hard:** LPBench (licence caveat: eval-only until clarified), ProverBench,
  MathOlympiadBench.
- **Software verification:** VeriSoftBench (MIT) — unique coverage for our verifier goal.
- **Physics:** physlib-bench (Apache-2.0, built for v4.36.0 = our toolchain) — the only
  contamination-controlled physics benchmark found.
- **Held-out Mathlib probe:** LeanDojo Benchmark 4 `test` split (2,000 theorems) for
  premise-selection/retrieval eval.

### Portability (toolchain)
Our target toolchain is Lean v4.36.0 (verified in both local projects). Audited sources span
v4.8.0-rc1 (Lean-Workbook, VeriSoftBench repos) to v4.34.1 (LPBench) to v4.36.0 (physlib-bench,
local Mathlib). Any dataset sample we admit to data/sft or data/rl must be **re-compiled on
v4.36.0 + Mathlib v4.36.0** before inclusion (AGENTS.md rule); expect renames for pre-4.20
material. physlib-bench is already v4.36.0-native.

---

## 4. Open questions / UNVERIFIED summary

| # | Item | Status |
|---|------|--------|
| Q1 | LPBench licence (no LICENSE file; paper on Zenodo) | UNVERIFIED — eval-only for now |
| Q2 | Goedel-Pset-v1 licence (no HF tag, 789 MB) | UNVERIFIED — do not train on until clarified |
| Q3 | Lean-STaR HF datasets licence (no tags) | UNVERIFIED |
| Q4 | Lean-Github: rows (218,866) vs "29K theorems" relation; per-repo licences of scraped sources; Lean version | UNVERIFIED |
| Q5 | DeepSeek V1.5/V2 exact Lean/Mathlib versions (submodule fork `xinhjBrant/mathlib4@deepseek` not pinned to a release) | UNVERIFIED |
| Q6 | Goedel-Prover / Goedel-V2 / Kimina Lean-version specifics | UNVERIFIED |
| Q7 | Leanabell-Prover & StepFun-Prover data-release status ("will release") | UNVERIFIED |
| Q8 | Lean-Workbook card 57,231 vs file 57,321 (split `lean_workbook`) | discrepancy noted; file count VERIFIED |
| Q9 | hoskinson-center/proofnet row count | not retrieved |
| Q10 | Whether Kimina `minif2f_test_solved.zip` contents are usable as SFT data (licence of discovered proofs) | zip not opened |

No training was run; no Mathlib-wide local trace was performed (RAM rule respected). The only
downloads were: LeanDojo Benchmark 4 (68 MB), Lean-Workbook JSON (94 MB), Lean-Github parquet
(43 MB, unparsed), DeepSeek-Prover-V1 JSONL (19 MB) — all well under the 2 GB limit, and none
of the downloaded artefacts are committed to this repo (counts recorded here instead).

## 5. Evidence index

All raw API responses, tree listings, row-count JSON and file-size listings are in
`docs/evidence/` (named `repo_*.json`, `hf_*.json`, `hfrows_*.json`, `hfsizes_*.txt`,
`zenodo_8040109.json`, `dsv15_tree.txt`). The verbatim README / dataset-card copies used
during research (`readme_*.md`, `hfreadme_*.md`) were removed before the public release;
`docs/evidence/README.md` links to each source instead. Commands quoted
inline above are reproducible with `gh` (authenticated) and plain `curl`.