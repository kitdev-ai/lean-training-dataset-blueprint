#!/usr/bin/env python3
"""Validate dataset records against schemas/sample.schema.json.

Usage:
  python3 scripts/dedup/validate_records.py data/eval/*.jsonl data/samples/*.jsonl

Exits non-zero if any record fails validation. Uses `jsonschema` if
installed; otherwise falls back to a hand-rolled check of the required
fields + hash patterns (keeps the lane runnable without dependencies).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO / "schemas" / "sample.schema.json"
SHA_RE = re.compile(r"^[0-9a-f]{64}$")


def main():
    paths = [Path(p) for p in sys.argv[1:]]
    if not paths:
        print("usage: validate_records.py FILE.jsonl ...", file=sys.stderr)
        sys.exit(2)
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

    try:
        import jsonschema

        validator = jsonschema.Draft7Validator(schema)
        mode = "jsonschema"
    except ImportError:
        validator = None
        mode = "builtin"

    total = bad = 0
    for path in paths:
        errors = []
        with open(path, encoding="utf-8") as f:
            for ln, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                total += 1
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError as e:
                    errors.append((ln, f"bad JSON: {e}"))
                    bad += 1
                    continue
                if validator is not None:
                    for err in validator.iter_errors(rec):
                        errors.append((ln, f"{'.'.join(map(str, err.path)) or '<root>'}: {err.message}"))
                else:
                    # builtin fallback: required top-level + provenance + hashes
                    for k in schema["required"]:
                        if k not in rec:
                            errors.append((ln, f"missing required field: {k}"))
                    prov = rec.get("provenance", {})
                    for k in schema["properties"]["provenance"]["required"]:
                        if not prov.get(k):
                            errors.append((ln, f"missing provenance: {k}"))
                    h = rec.get("hashes", {})
                    for k in schema["properties"]["hashes"]["required"]:
                        v = h.get(k)
                        if not isinstance(v, str) or not SHA_RE.match(v):
                            errors.append((ln, f"bad hashes.{k}"))
                if errors and errors[-1][0] == ln:
                    bad += 1
        status = "OK" if not any(e[0] for e in errors) or all(
            e[0] != ln for e in errors
        ) else "ERRORS"
        n_err = len(errors)
        print(f"{path}: {status}" + (f" ({n_err} errors)" if n_err else ""))
        for ln, msg in errors[:10]:
            print(f"  line {ln}: {msg}")
        if n_err > 10:
            print(f"  ... and {n_err - 10} more")
    print(f"\nmode={mode} total={total} records_with_errors={bad}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
