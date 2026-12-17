#!/usr/bin/env bash
# verify.sh — compile every dataset sample check with Lean.
#
# All checks run inside the scripts/physics Lake project, whose dependencies
# (Physlib -> Mathlib v4.36.0, MaxwellLean) cover every sample. Build it first:
#     cd scripts/physics && lake exe cache get && lake build
# Run one Lean process at a time (each one loads Mathlib).
# Files under *_negative/ and *_broken/ are EXPECTED to fail; their captured
# output is the evidence recorded in the dataset samples.
#
# Usage: bash scripts/verify/verify.sh      (elan/lake on PATH)
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
PROJ="${LEAN_PROJECT:-$ROOT/scripts/physics}"
PHYSLIB="$PROJ"
MAXWELL="$PROJ"
LOGDIR="$ROOT/logs/verify"
mkdir -p "$LOGDIR"
TIME=(); [[ -x /usr/bin/time ]] && TIME=(/usr/bin/time -f "  wall=%es maxrss=%MkB")

pass=0; fail=0

run_expect_ok() {  # $1 = workdir, $2 = lean file (abs or relative to HERE)
  local wd="$1" f="$2" name; name="$(basename "${f%.lean}")"
  local abs="$f"; [[ "$abs" != /* ]] && abs="$HERE/$f"; abs="$(realpath --relative-to="$wd" "$abs")"
  echo "== [ok-expected] $name"
  if (cd "$wd" && "${TIME[@]}" lake env lean "$abs") > "$LOGDIR/$name.log" 2>&1; then
    echo "   PASS (log: logs/verify/$name.log)"; pass=$((pass+1))
  else
    echo "   FAIL — see logs/verify/$name.log"; fail=$((fail+1)); tail -5 "$LOGDIR/$name.log" | sed 's/^/   | /'
  fi
}

run_expect_fail() {  # same, but a non-zero exit is the PASS condition
  local wd="$1" f="$2" name; name="$(basename "${f%.lean}")"
  local abs="$f"; [[ "$abs" != /* ]] && abs="$HERE/$f"; abs="$(realpath --relative-to="$wd" "$abs")"
  echo "== [fail-expected] $name"
  if (cd "$wd" && lake env lean "$abs") > "$LOGDIR/$name.log" 2>&1; then
    echo "   FAIL — compiled but was expected to fail"; fail=$((fail+1))
  else
    echo "   PASS (expected failure captured: logs/verify/$name.log)"; pass=$((pass+1))
  fi
}

run_expect_sorry_warn() {  # compiles (exit 0) but MUST emit the sorry warning
  local wd="$1" f="$2" name; name="$(basename "${f%.lean}")"
  local abs="$f"; [[ "$abs" != /* ]] && abs="$HERE/$f"; abs="$(realpath --relative-to="$wd" "$abs")"
  echo "== [sorry-warning-expected] $name"
  if (cd "$wd" && lake env lean "$abs") > "$LOGDIR/$name.log" 2>&1; then
    if grep -q "declaration uses \`sorry\`" "$LOGDIR/$name.log"; then
      echo "   PASS (sorry warning captured: logs/verify/$name.log)"; pass=$((pass+1))
    else
      echo "   FAIL — compiled but no sorry warning in output"; fail=$((fail+1))
    fi
  else
    echo "   FAIL — did not compile"; fail=$((fail+1))
  fi
}

run_expect_ok_sorry_warn() {  # compiles with warnings; output must mention sorryAx
  local wd="$1" f="$2" name; name="$(basename "${f%.lean}")"
  local abs="$f"; [[ "$abs" != /* ]] && abs="$HERE/$f"; abs="$(realpath --relative-to="$wd" "$abs")"
  echo "== [sorry-demo] $name"
  if (cd "$wd" && lake env lean "$abs") > "$LOGDIR/$name.log" 2>&1; then
    if grep -q "sorryAx" "$LOGDIR/$name.log"; then
      echo "   PASS (sorryAx detected in output)"; pass=$((pass+1))
    else
      echo "   FAIL — compiled but sorryAx not in output"; fail=$((fail+1))
    fi
  else
    echo "   FAIL — did not compile"; fail=$((fail+1))
  fi
}

# --- Mathlib-only samples (physlib env: includes Mathlib v4.36.0) -----------
run_expect_ok "$PHYSLIB" sft_theorem_proving.lean
run_expect_ok "$PHYSLIB" sft_next_tactic.lean
run_expect_ok "$PHYSLIB" sft_premise_selection.lean
run_expect_ok "$PHYSLIB" sft_proof_repair.lean
run_expect_ok "$PHYSLIB" sft_autoformalisation.lean
run_expect_ok "$PHYSLIB" rl_conjecture.lean
run_expect_ok_sorry_warn "$PHYSLIB" rl_verifier_sorry_demo.lean
run_expect_ok "$PHYSLIB" eval_sample.lean

# --- expected failures (evidence for proof_repair / distractors) ------------
for f in "$HERE"/sft_proof_repair_broken/*.lean; do
  case "$(basename "$f")" in
    *sorry*) run_expect_sorry_warn "$PHYSLIB" "$f" ;;
    *)       run_expect_fail "$PHYSLIB" "$f" ;;
  esac
done
for f in "$HERE"/sft_premise_selection_negative/*.lean; do run_expect_fail "$PHYSLIB" "$f"; done

# --- physics samples ----------------------------------------------------------
run_expect_ok "$MAXWELL" sft_physics_maxwell.lean
# heavy: Physlib import; run last and alone
run_expect_ok "$PHYSLIB" sft_physics_physlib.lean

echo
echo "verify.sh: $pass passed, $fail failed"
[[ $fail -eq 0 ]]
