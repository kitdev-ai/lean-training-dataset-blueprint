#!/usr/bin/env python3
"""normalize.py — turn per-file extraction JSON into dataset-ready JSONL.

Reads:   data/raw/extracted/<project>/<rel/path>.json   (from run_project.sh)
Writes:  data/raw/declarations/<project>.jsonl          (one record per declaration)

Record schema "lean-decl-v1": one declaration per line, with provenance
(project/repo/commit/license/file/module/line/imports) and, when the file was
extracted with --tactics, the tactic-level goal states.

`verified` is true when the source file re-elaborated with zero errors under
Lean v4.36.0 during extraction (the projects are also pre-built via lake, so
every declaration additionally has a compiled olean).

Usage: python3 normalize.py [project ...]   (default: every project found)
"""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(REPO, "data", "raw", "extracted")
OUT = os.path.join(REPO, "data", "raw", "declarations")
META = json.load(open(os.path.join(REPO, "scripts", "extract", "projects.json")))["projects"]

EXTRACTED_AT = "2026-12-17"  # extraction date; update if re-run on another day


def iter_file_jsons(project_dir):
    for root, _dirs, files in os.walk(project_dir):
        for fn in sorted(files):
            if fn.endswith(".json") and not fn.startswith("_"):
                yield os.path.join(root, fn)


def rel_path(project_dir, path):
    return os.path.relpath(path, project_dir)


def normalize_project(project):
    project_dir = os.path.join(RAW, project)
    if not os.path.isdir(project_dir):
        print(f"[{project}] no extracted data at {project_dir}, skipping")
        return None
    meta = META.get(project, {})
    out_path = os.path.join(OUT, f"{project}.jsonl")
    os.makedirs(OUT, exist_ok=True)

    stats = {
        "files": 0, "decls": 0, "errors_in_files": 0,
        "by_kind": {}, "with_docstring": 0, "with_tactics": 0,
        "tactic_steps": 0, "sorry_text": 0, "examples": 0,
        "verified_decls": 0,
    }
    commit8 = (meta.get("commit") or "unknown")[:8]

    with open(out_path, "w") as out:
        for fpath in iter_file_jsons(project_dir):
            stats["files"] += 1
            try:
                data = json.load(open(fpath))
            except Exception:
                # tolerate legacy files polluted by `lean --run` warnings on
                # stdout: the JSON object starts a line with {"tool"
                try:
                    txt = open(fpath).read()
                    i = txt.find('\n{"tool"')
                    if i < 0 and txt.startswith('{"tool"'):
                        i = -1
                    if i < 0:
                        raise ValueError("no JSON object found")
                    data = json.loads(txt[i + 1:] if i >= 0 else txt)
                except Exception as e:
                    print(f"  !! unreadable {fpath}: {e}", file=sys.stderr)
                    continue
            ffile = rel_path(project_dir, fpath)
            verified = data.get("error_count", 1) == 0
            if not verified:
                stats["errors_in_files"] += 1
            imports = data.get("imports") or []
            # drop implicit Init entries for the record's import list? keep faithful;
            # normalizer records them as-is.
            for dec in data.get("declarations", []):
                stats["decls"] += 1
                kind = dec.get("kind") or "unknown"
                stats["by_kind"][kind] = stats["by_kind"].get(kind, 0) + 1
                doc = dec.get("docstring?")
                if doc:
                    stats["with_docstring"] += 1
                if dec.get("kind") == "example":
                    stats["examples"] += 1
                if dec.get("has_sorry_text"):
                    stats["sorry_text"] += 1
                if verified:
                    stats["verified_decls"] += 1
                steps = dec.get("tactic_steps") or []
                name = dec.get("name?") or f"<example at {ffile}:{dec.get('line_start')}>"
                rec = {
                    "schema": "lean-decl-v1",
                    "id": f"{project}@{commit8}:{ffile}:{dec.get('line_start')}:{name}",
                    "verified": verified,
                    "project": project,
                    "provenance": {
                        "repo_url": meta.get("repo_url"),
                        "commit": meta.get("commit"),
                        "license": meta.get("license"),
                        "license_file": meta.get("license_file"),
                        "file": ffile,
                        "module": data.get("module"),
                        "line_start": dec.get("line_start"),
                        "line_end": dec.get("line_end"),
                        "imports": imports,
                        "lean_version": data.get("lean_version"),
                        "extracted_at": EXTRACTED_AT,
                    },
                    "declaration": {
                        "name": dec.get("name?"),
                        "kind": kind,
                        "env_kind": dec.get("env_kind"),
                        "names_added": dec.get("names_added") or [],
                        "docstring": doc,
                        "statement": dec.get("statement?"),
                        "proof": dec.get("proof?"),
                        "type_pp": dec.get("type_pp?"),
                        "has_sorry_text": bool(dec.get("has_sorry_text")),
                    },
                }
                if steps:
                    stats["with_tactics"] += 1
                    stats["tactic_steps"] += len(steps)
                    rec["tactics"] = {
                        "count": len(steps),
                        "steps": [
                            {
                                "tactic": s.get("tactic"),
                                "line": s.get("line"),
                                "goals_before": s.get("goals_before"),
                                "goals_after": s.get("goals_after"),
                            }
                            for s in steps
                        ],
                    }
                out.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return stats


def main():
    projects = sys.argv[1:] or sorted(
        d for d in os.listdir(RAW) if os.path.isdir(os.path.join(RAW, d))
    ) if os.path.isdir(RAW) else []
    total = {}
    for p in projects:
        stats = normalize_project(p)
        if stats:
            total[p] = stats
            print(f"[{p}] files={stats['files']} decls={stats['decls']} "
                  f"verified={stats['verified_decls']} files_with_errors={stats['errors_in_files']} "
                  f"docstrings={stats['with_docstring']} examples={stats['examples']} "
                  f"with_tactics={stats['with_tactics']} tactic_steps={stats['tactic_steps']} "
                  f"sorry_text={stats['sorry_text']}")
            print(f"    by_kind: {json.dumps(stats['by_kind'], sort_keys=True)}")
    # machine-readable summary for docs/counts
    summary_path = os.path.join(OUT, "_summary.json")
    json.dump(total, open(summary_path, "w"), indent=2, sort_keys=True)
    print(f"summary written to {summary_path}")


if __name__ == "__main__":
    main()