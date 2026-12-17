#!/usr/bin/env bash
# OPTIONAL local speed-up — not needed for a normal build.
#
# A normal build clones the dependencies pinned in lake-manifest.json:
#     lake exe cache get && lake build
#
# If you already have built checkouts of Physlib (at the pinned commit, with its own
# .lake/packages containing Mathlib) and MaxwellLean, this script symlinks them into
# .lake/packages so that nothing is downloaded and Mathlib is not rebuilt.
#
# Usage:  PHYSLIB=/path/to/physlib MAXWELL=/path/to/maxwell-1865-lean ./setup-packages.sh
#
# WARNING: Lake treats the linked directories as git packages. If a checkout's `origin`
# URL differs from the one in lake-manifest.json, Lake rewrites that remote (and may try
# to fetch). Use checkouts whose origin matches, or copies you do not mind changing, and
# run Lake with GIT_ALLOW_PROTOCOL=file to forbid network fetches.
set -euo pipefail
: "${PHYSLIB:?set PHYSLIB to a local Physlib checkout}"
: "${MAXWELL:?set MAXWELL to a local maxwell-lean checkout}"
cd "$(dirname "$0")"
mkdir -p .lake/packages
for d in "$PHYSLIB"/.lake/packages/*; do
  ln -sfn "$d" ".lake/packages/$(basename "$d")"
done
ln -sfn "$PHYSLIB" .lake/packages/Physlib
ln -sfn "$MAXWELL" .lake/packages/MaxwellLean
ls -l .lake/packages
