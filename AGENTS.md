# Lean training dataset — rules for every contributor (human or agent)

Mission: research and prepare (NOT train) a reproducible dataset + training blueprint to make a locally served Qwen4-35B-A3B (FP8, vLLM, one 96 GB-class GPU) an expert Lean 4 prover and physics research assistant: theorem proving, premise selection, proof repair, conjecture generation.

## Hard rules
- No model training, no fine-tuning runs. Research, scripts, schemas, small sample data and documentation only.
- Prefer existing open-source work (Mathlib4, Physlib/PhyslibAlpha, LeanDojo-v2, LeanConjecturer, LPBench, VeriSoftBench, Lean Workbook, DeepSeek-Prover, Goedel-Prover, Kimina, miniF2F, ProofNet, PutnamBench, etc.) over new infrastructure. Cite repo URL, commit/version, paper and licence for everything.
- Never fabricate: no invented statistics, proofs, licences or paper claims. Every number in docs must come from a command you ran (show it) or a cited source. Mark anything unverified as UNVERIFIED.
- Every proof that goes into a dataset sample must have been compiled with Lean (toolchain `leanprover/lean4:v4.36.0`, Mathlib v4.36.0, Physlib and MaxwellLean as pinned in `scripts/physics/lake-manifest.json`). Never re-download Mathlib when a build already exists; never modify upstream checkouts.
- Lean is memory-hungry: do NOT trace all of Mathlib locally. Use published traced datasets for Mathlib-scale data; local extraction only on Physlib-size or smaller targets, one Lean process at a time.
- Large downloads (> 2 GB) or anything with an unclear licence: write the plan in docs/ and do not download.
- Do not commit machine-specific paths, credentials or local tooling notes.
- Work in your lane's files; write findings to docs/<lane>.md. Commit small, often.
- Keep SFT, RL and evaluation data strictly separate (data/sft, data/rl, data/eval). Record provenance (source repo, commit, file, declaration name, licence) in every sample.
