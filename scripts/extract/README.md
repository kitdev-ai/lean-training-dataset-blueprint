# Extraction lane — pipeline docs

Goal (AGENTS.md): reproducible extraction of Lean 4 declarations (+ tactic-level
proof states where feasible) from **Physlib**, **maxwell-lean**, **lean-physics-lib**
into dataset-ready JSONL, with full provenance. Findings, tool evaluation and
counts: [`docs/extraction.md`](../../docs/extraction.md).

## Quick start

```sh
export ELAN_HOME=../maxwell-lean/.elan
export PATH=$ELAN_HOME/bin:$PATH

# small internal projects first (minutes), then Physlib (hours, resumable):
make extract            # maxwell-lean + lean-physics-lib
make extract-physlib    # Physlib + QuantumInfo (872 files)
make normalize          # data/raw/extracted/*.json -> data/raw/declarations/*.jsonl
make sample             # 200-record committed sample -> data/samples/
```

Everything is resumable: `run_project.sh` skips files whose output JSON already
exists (`FORCE=1` to redo). One Lean process runs at a time (RAM rule).

## Components

| Path | Role |
|---|---|
| `extractor/Extract.lean` | the extractor. A Lean program run via `lake env lean --run` from the *target* project root — no custom binary, no modification of target checkouts. Re-elaborates each file with Lean's public frontend API; declaration names come from diffing `Lean.Environment.constants` before/after each command; tactic states from `Lean.Elab.TacticInfo` (`goalsBefore`/`goalsAfter`), pretty-printed via the recorded metavariable contexts; docstring/statement/proof sliced from source. |
| `run_project.sh` | sequential, resumable, per-file runner with timeout + RSS/elapsed logging (`_log.tsv`). |
| `normalize.py` | per-file JSON → one JSONL record per declaration (`lean-decl-v1`) with provenance. |
| `make_sample.py` | deterministic 200-record sample for `data/samples/`. |
| `projects.json` | project metadata (repo URL, commit at extraction, licence). |
| `lists/*.txt` | committed per-project file lists (`make lists` regenerates). |

## Extractor usage

```sh
cd <lake-project-root>            # project must be built (olean cache present)
lake env lean --run <repo>/scripts/extract/extractor/Extract.lean \
    [--tactics] [--max-errors N] [--max-tactics N] [--out PATH] <file.lean>
```

Output is one JSON object per file on stdout: file/module/imports, command and
declaration counts, error/warning counts, and per-declaration records
(name, kind, line range, docstring, statement, proof, pretty-printed type,
`tactic_steps` with goals before/after when `--tactics` is given).

Notes:
- Lean ≥ 4.3x requires `enableInitializersExecution` before importing modules;
  the extractor does this at startup.
- `Message.toString` is `BaseIO` in 4.36 and could not be lifted into the
  frontend monad here; error records carry severity kind + line only.
- The lake **exe** build (`lakefile.toml` in `extractor/`) exists but its
  incremental rebuild proved unreliable in this environment (stale replayed
  artifacts); the `--run` path is the supported one and needs no build.

## Record schema (`lean-decl-v1`)

```jsonc
{
  "schema": "lean-decl-v1",
  "id": "<project>@<commit8>:<file>:<line>:<name>",
  "verified": true,            // file re-elaborated with 0 errors under Lean v4.36.0
  "project": "physlib",
  "provenance": {
    "repo_url": "...", "commit": "...", "license": "...", "license_file": "...",
    "file": "...", "module": "...", "line_start": 0, "line_end": 0,
    "imports": ["..."], "lean_version": "4.36.0", "extracted_at": "2026-12-17"
  },
  "declaration": {
    "name": "...",             // null for `example`
    "kind": "theorem",         // source keyword: theorem/def/instance/class/structure/...
    "env_kind": "theorem",     // from ConstantInfo: theorem/definition/axiom/constructor/...
    "names_added": ["..."],    // all constants the command added (structures add several)
    "docstring": "...",        // null when absent
    "statement": "...",        // source text of the command minus docstring, up to top-level :=
    "proof": "...",            // source text after top-level := (null for axioms/classes/...)
    "type_pp": "...",          // pretty-printed type from the elaborated environment
    "has_sorry_text": false    // heuristic: proof text contains "sorry"
  },
  "tactics": {                 // present only when --tactics produced steps
    "count": 12,
    "steps": [ { "tactic": "apply funext", "line": 49,
                 "goals_before": [ { "tag", "type", "context": [{"name","type","value?"}], "pp" } ],
                 "goals_after":  [ ... ] } ]
  }
}
```

Known heuristic limits (details in `docs/extraction.md`): statement/proof split
at first top-level `:=`; docstring lookup tolerates `@[...]` attributes in
between but not nested block comments; tactic steps are in post-order traversal
order (re-sortable via `range`); `module` is derived from the relative path.

## Data layout

- `data/raw/extracted/<project>/<rel/path>.json` — per-file extractor output (gitignored).
- `data/raw/extracted/<project>/_log.tsv` — run log (gitignored).
- `data/raw/declarations/<project>.jsonl` — normalized records (gitignored).
- `data/samples/declarations_sample_200.jsonl` — committed sample.