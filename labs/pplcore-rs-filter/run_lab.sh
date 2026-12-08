#!/usr/bin/env bash
# Real pplcore-rs lab: copy source, add one filter module and an integration test.
# No reference source is modified. Requires rsync, cargo and the offline registry cache.
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
STAND_ROOT="${MEGFLOW_STAND_ROOT:-/data/code/megflow_stand}"
SOURCE="$STAND_ROOT/pplcore-rs"
WORK_ROOT="${MEGFLOW_LAB_WORK_ROOT:-/tmp/one-road-framework-work}"
mkdir -p "$WORK_ROOT"
WORK="$(mktemp -d "$WORK_ROOT/pplcore-rs-filter.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT

if [[ ! -d "$SOURCE/src/general_alarm_v2" ]]; then
  echo "SKIP: pplcore-rs source not found at $SOURCE" >&2
  exit 2
fi

echo "copying pplcore-rs source to $WORK"
rsync -a --exclude .git --exclude target "$SOURCE/" "$WORK/"

run_case () {
  local name="$1" filter_file="$2"
  echo "== $name =="
  cp "$HERE/$filter_file" "$WORK/src/general_alarm_v2/v2/filters/without_status/category_quota_filter.rs"
  if ! grep -q 'category_quota_filter' "$WORK/src/general_alarm_v2/v2/filters/without_status/mod.rs"; then
    printf '\npub mod category_quota_filter;\n' >> "$WORK/src/general_alarm_v2/v2/filters/without_status/mod.rs"
  fi
  cp "$HERE/tests/lab_filter.rs" "$WORK/tests/lab_filter.rs"
  (cd "$WORK" && CARGO_TARGET_DIR="${PPLCORE_RS_TARGET_DIR:-/tmp/one-road-framework-target/pplcore-rs-filter}" cargo test -p pplcore-rs --test lab_filter --offline -- --nocapture)
  local status=$?
  echo "exit=$status"
  return $status
}

set +e
run_case "START (expected failure)" "start/category_quota_filter.rs"
start_status=$?
run_case "SOLUTION (expected pass)" "solution/category_quota_filter.rs"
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
