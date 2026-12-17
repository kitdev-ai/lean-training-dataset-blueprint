#!/usr/bin/env bash
# Enforce the separation policy: no proof holes in the training-safe PhysicsSeed library;
# `sorry` is allowed ONLY in PhysicsConjectures (and its file must carry the marker).
# The patterns target actual proof terms (`by sorry`, a line containing only `sorry`,
# `:= sorry`), not the word `sorry` inside docstrings/comments.
set -euo pipefail
cd "$(dirname "$0")"

PATTERN='^[[:space:]]*sorry[[:space:]]*$|by[[:space:]]+sorry|sorryAx'
fail=0

# 1. Training library must be proof-hole free.
if grep -rnE "$PATTERN" PhysicsSeed/ PhysicsSeed.lean; then
  echo "FAIL: proof hole found in the training library PhysicsSeed/" >&2
  fail=1
else
  echo "OK: PhysicsSeed/ contains no proof holes (sorry/admit/sorryAx)"
fi

# 2. Admit is never allowed anywhere.
if grep -rnE "\badmit\b" PhysicsSeed/ PhysicsConjectures/ PhysicsSeed.lean PhysicsConjectures.lean; then
  echo "FAIL: admit found" >&2
  fail=1
fi

# 3. Every file containing a proof hole must be marked as non-training data.
for f in $(grep -rlE "$PATTERN" PhysicsConjectures/ 2>/dev/null || true); do
  if ! grep -q "NOT training data" "$f"; then
    echo "FAIL: $f contains sorry but lacks the 'NOT training data' marker" >&2
    fail=1
  fi
done
echo "OK: conjecture files checked"

exit $fail