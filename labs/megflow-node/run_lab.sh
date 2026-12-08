#!/usr/bin/env bash
# Real MegFlow lab: copy the reference source, add a test-only node, compile and run.
# No reference source is modified. Requires rsync, cargo and the offline registry cache.
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
STAND_ROOT="${MEGFLOW_STAND_ROOT:-/data/code/megflow_stand}"
SOURCE="$STAND_ROOT/megflow"
WORK="$(mktemp -d /tmp/megflow-node-lab.XXXXXX)"
trap 'rm -rf "$WORK"' EXIT

if [[ ! -d "$SOURCE/flow-rs" ]]; then
  echo "SKIP: MegFlow source not found at $SOURCE" >&2
  exit 2
fi

echo "copying MegFlow source (excluding .git/target) to $WORK"
rsync -a --exclude .git --exclude target "$SOURCE/" "$WORK/"

run_case () {
  local name="$1" file="$2"
  echo "== $name =="
  cp "$HERE/$file" "$WORK/flow-rs/tests/lab_probe.rs"
  (cd "$WORK" && CARGO_TARGET_DIR="${MEGFLOW_LAB_TARGET_ROOT:-/tmp/one-road-framework-target}/megflow-node" cargo test -p flow-rs --test lab_probe --offline -- --nocapture)
  local status=$?
  echo "exit=$status"
  return $status
}

set +e
run_case "START (expected failure)" "start/lab_probe.rs"
start_status=$?
run_case "SOLUTION (expected pass)" "solution/lab_probe.rs"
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
