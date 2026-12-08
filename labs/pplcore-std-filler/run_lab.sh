#!/usr/bin/env bash
# Real pplcore-std lab: copy source, add one Filler and an integration test.
# No reference source is modified. Requires rsync, cargo and the offline registry cache.
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
STAND_ROOT="${MEGFLOW_STAND_ROOT:-/data/code/megflow_stand}"
SOURCE="$STAND_ROOT/pplcore-rs-std"
WORK_ROOT="${MEGFLOW_LAB_WORK_ROOT:-/tmp/one-road-framework-work}"
mkdir -p "$WORK_ROOT"
WORK="$(mktemp -d "$WORK_ROOT/pplcore-std-filler.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT

if [[ ! -d "$SOURCE/src/models" ]]; then
  echo "SKIP: pplcore-rs-std source not found at $SOURCE" >&2
  exit 2
fi

echo "copying pplcore-rs-std source to $WORK"
rsync -a --exclude .git --exclude target "$SOURCE/" "$WORK/"

run_case () {
  local name="$1" filler_file="$2"
  echo "== $name =="
  cp "$HERE/$filler_file" "$WORK/src/models/lab_score_filler.rs"
  if ! grep -q 'lab_score_filler' "$WORK/src/models/mod.rs"; then
    printf '\nmod lab_score_filler;\n' >> "$WORK/src/models/mod.rs"
  fi
  cp "$HERE/tests/lab_filler.rs" "$WORK/tests/lab_filler.rs"
  (cd "$WORK" && CARGO_TARGET_DIR="${PPLCORE_STD_TARGET_DIR:-/tmp/one-road-framework-target/pplcore-std-filler}" cargo test -p pplcore-std --test lab_filler --offline -- --nocapture)
  local status=$?
  echo "exit=$status"
  return $status
}

set +e
run_case "START (expected failure)" "start/lab_score_filler.rs"
start_status=$?
run_case "SOLUTION (expected pass)" "solution/lab_score_filler.rs"
solution_status=$?
set -e

if [[ $start_status -eq 0 ]]; then
  echo "LAB INVALID: start version unexpectedly passed" >&2
  exit 1
fi
if [[ $solution_status -ne 0 ]]; then
  echo "LAB FAILED: solution did not pass" >&2
  exit 1
fi
echo "LAB OK: start failed, solution passed"
