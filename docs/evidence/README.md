# Evidence files

Raw, machine-generated metadata fetched on 2026-12-17 and cited by `docs/audit.md`:

- `repo_*.json` — GitHub REST API responses (`gh api repos/<org>/<repo>`): repository metadata only.
- `hf_*.json` — Hugging Face Hub API dataset metadata (`https://huggingface.co/api/datasets/<id>`).
- `hfrows_*.json` — row counts from `https://datasets-server.huggingface.co/size?dataset=<id>` (sizes, not rows).
- `hfsizes_*.txt` — file names and sizes from the Hub tree API.
- `zenodo_8040109.json` — Zenodo record metadata for LeanDojo Benchmark 4.
- `dsv15_tree.txt` — file listing (names only) of the DeepSeek-Prover-V1.5 repository.

These are factual metadata (counts, dates, sizes, licence identifiers); no dataset rows,
proofs or source files from these projects are stored in this repository.

## Third-party READMEs and dataset cards (links only)

The research snapshot also contained verbatim copies of the following READMEs and dataset
cards. They were removed before the public release because their text is owned by the
respective projects and several have no declared licence. Read them at the source:

| Removed copy | Source | Licence reported by the API (2026-12-17) |
|---|---|---|
| `readme_Goedel-LM_Goedel-Prover-V2.md` | https://github.com/Goedel-LM/Goedel-Prover-V2#readme | not detected by GitHub API |
| `readme_Goedel-LM_Goedel-Prover.md` | https://github.com/Goedel-LM/Goedel-Prover#readme | MIT |
| `readme_InternLM_InternLM-Math.md` | https://github.com/InternLM/InternLM-Math#readme | Apache-2.0 |
| `readme_MoonshotAI_Kimina-Prover-Preview.md` | https://github.com/MoonshotAI/Kimina-Prover-Preview#readme | not detected by GitHub API |
| `readme_Sphere-AI-Lab_FormalMATH-Bench.md` | https://github.com/Sphere-AI-Lab/FormalMATH-Bench#readme | Apache-2.0 |
| `readme_auto-res_LeanConjecturer.md` | https://github.com/auto-res/LeanConjecturer#readme | MIT |
| `readme_deepseek-ai_DeepSeek-Prover-V1.5.md` | https://github.com/deepseek-ai/DeepSeek-Prover-V1.5#readme | MIT |
| `readme_deepseek-ai_DeepSeek-Prover-V2.md` | https://github.com/deepseek-ai/DeepSeek-Prover-V2#readme | NOASSERTION |
| `readme_lean-dojo_LeanDojo-v2.md` | https://github.com/lean-dojo/LeanDojo-v2#readme | MIT |
| `readme_lean-dojo_LeanDojo.md` | https://github.com/lean-dojo/LeanDojo#readme | MIT |
| `readme_lp-bench_lp-bench.md` | https://github.com/lp-bench/lp-bench#readme | not detected by GitHub API |
| `readme_openai_miniF2F.md` | https://github.com/openai/miniF2F#readme | not detected by GitHub API |
| `readme_therewillbecode_lean-workbook.md` | https://github.com/therewillbecode/lean-workbook#readme | MIT |
| `readme_trishullab_PutnamBench.md` | https://github.com/trishullab/PutnamBench#readme | not detected by GitHub API |
| `readme_utopia-group_VeriSoftBench.md` | https://github.com/utopia-group/VeriSoftBench#readme | MIT |
| `readme_zhangir-azerbayev_ProofNet.md` | https://github.com/zhangir-azerbayev/ProofNet#readme | MIT |
| `hfreadme_Goedel-LM_Goedel-Pset-v1.md` | https://huggingface.co/datasets/Goedel-LM/Goedel-Pset-v1 | no licence tag on the dataset card |
| `hfreadme_Goedel-LM_Lean-workbook-proofs.md` | https://huggingface.co/datasets/Goedel-LM/Lean-workbook-proofs | no licence tag on the dataset card |
| `hfreadme_ScalableMath_Lean-STaR-base.md` | https://huggingface.co/datasets/ScalableMath/Lean-STaR-base | no licence tag on the dataset card |
| `hfreadme_ScalableMath_Lean-STaR-plus.md` | https://huggingface.co/datasets/ScalableMath/Lean-STaR-plus | no licence tag on the dataset card |
| `hfreadme_deepseek-ai_DeepSeek-Prover-V1.md` | https://huggingface.co/datasets/deepseek-ai/DeepSeek-Prover-V1 | other |
| `hfreadme_internlm_Lean-Github.md` | https://huggingface.co/datasets/internlm/Lean-Github | apache-2.0 |
| `hfreadme_internlm_Lean-Workbook.md` | https://huggingface.co/datasets/internlm/Lean-Workbook | apache-2.0 |

In `hf_*.json`, the `description` field (an excerpt of the third-party dataset card) was
replaced by a placeholder for the same reason; all other fields are unchanged.
