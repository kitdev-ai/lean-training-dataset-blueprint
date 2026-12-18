#!/usr/bin/env bash
# run_project.sh - extract declarations (+ tactic states) from every .lean file
# of a built Lean project using scripts/extract/extractor/Extract.lean.
#
# Usage:
#   run_project.sh PROJECT_NAME PROJECT_DIR FILE_LIST [extractor args...]
#
#   PROJECT_NAME  label for data/raw/extracted/PROJECT_NAME/
#   PROJECT_DIR   lake project root (contains lean-toolchain, lakefile, .lake/build)
#   FILE_LIST     path to a newline-separated list of project-relative .lean paths
#   args          passed through to the extractor, e.g. --tactics
#
# Environment:
#   EXTRACTOR        path to Extract.lean (required)
#   FORCE=1          re-extract even if output exists (default: skip, resumable)
#   EXTRACT_TIMEOUT  per-file timeout in seconds (default 900)
#   ELAN_HOME/PATH   toolchain (see AGENTS.md)
#
# Output:
#   data/raw/extracted/PROJECT_NAME/REL/PATH.json   one JSON per source file
#   data/raw/extracted/PROJECT_NAME/_log.tsv        file, status, exit, elapsed_s, maxrss_kb, out
#
# Runs ONE Lean process at a time (RAM rule in AGENTS.md).
set -uo pipefail

if [ "$#" -lt 3 ]; then
  echo "usage: run_project.sh PROJECT_NAME PROJECT_DIR FILE_LIST [extractor args...]" >&2
  exit 2
fi
PROJ_NAME="$1"
PROJ_DIR="$2"
LIST="$3"
shift 3

if [ -z "${EXTRACTOR:-}" ]; then
  echo "set EXTRACTOR to the path of Extract.lean" >&2
  exit 2
fi
EXTRACT_TIMEOUT="${EXTRACT_TIMEOUT:-900}"

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OUT_DIR="$REPO_ROOT/data/raw/extracted/$PROJ_NAME"
mkdir -p "$OUT_DIR"
LOG="$OUT_DIR/_log.tsv"
if [ ! -f "$LOG" ]; then
  printf 'file\tstatus\texit\telapsed_s\tmaxrss_kb\tout\n' > "$LOG"
fi

relout() {
  # strip REPO_ROOT prefix for the log
  printf '%s' "${1#"$REPO_ROOT"/}"
}

n=0; ok=0; skipped=0; failed=0
while IFS= read -r f; do
  [ -z "$f" ] && continue
  case "$f" in \#*) continue ;; esac
  n=$((n + 1))
  out="$OUT_DIR/${f%.lean}.json"
  mkdir -p "$(dirname "$out")"
  if [ -s "$out" ] && [ "${FORCE:-0}" != "1" ]; then
    skipped=$((skipped + 1))
    printf '%s\tskip\t0\t0\t0\t%s\n' "$f" "$(relout "$out")" >> "$LOG"
    continue
  fi
  tfile="$(mktemp /tmp/opencode/extract_time.XXXXXX)"
  t0="$(date +%s.%N)"
  # flock: one Lean process machine-wide at a time (coordinator convention,
  # shared with other agents' builds); lock held per lean invocation.
  ( cd "$PROJ_DIR" && flock "${LEAN_LOCK_FILE:-/tmp/lean-build.lock}" \
      timeout "$EXTRACT_TIMEOUT" /usr/bin/time -v \
      lake env lean --run "$EXTRACTOR" --out "$out.tmp" "$@" "$f" ) > /dev/null 2> "$tfile"
  rc=$?
  t1="$(date +%s.%N)"
  elapsed="$(awk -v a="$t0" -v b="$t1" 'BEGIN { printf "%.1f", b - a }')"
  rss="$(sed -n 's/.*Maximum resident set size (kbytes): //p' "$tfile")"
  if [ "$rc" -eq 0 ] && [ -s "$out.tmp" ]; then
    mv "$out.tmp" "$out"
    ok=$((ok + 1))
    printf '%s\tok\t%s\t%s\t%s\t%s\n' "$f" "$rc" "$elapsed" "${rss:-0}" "$(relout "$out")" >> "$LOG"
  else
    failed=$((failed + 1))
    printf '%s\tFAIL\t%s\t%s\t%s\t(rc=%s, output discarded)\n' "$f" "$rc" "$elapsed" "${rss:-0}" "$rc" >> "$LOG"
    rm -f "$out.tmp"
  fi
  rm -f "$tfile"
done < "$LIST"

echo "[$PROJ_NAME] files=$n ok=$ok skipped=$skipped failed=$failed"