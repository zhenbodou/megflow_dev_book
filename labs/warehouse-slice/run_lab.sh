#!/usr/bin/env bash
# Real warehouse slice: copy the building warehouse, add one event config, and
# optionally wire a fourth AlertGraph to the existing skin stem. Graph generation
# uses the installed pplpack/pplcore-template environment (editable below).
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
WAREHOUSE="${MEGFLOW_BUILDING_ROOT:-$HERE/../../../megflow-building-std}"
PYTHON="${BOOK_PYTHON:-python3}"
WORK_ROOT="${MEGFLOW_LAB_WORK_ROOT:-/tmp/one-road-framework-work}"
mkdir -p "$WORK_ROOT"

if [[ ! -d "$WAREHOUSE/ppls/v3.0.0" ]]; then
  echo "SKIP: building warehouse not found at $WAREHOUSE" >&2
  exit 2
fi
if ! "$PYTHON" -c 'import pplpack, pplcore_template, megflow_compile' >/dev/null 2>&1; then
  echo "SKIP: $PYTHON cannot import pplpack/pplcore_template/megflow_compile (set BOOK_PYTHON)" >&2
  exit 2
fi

run_case () {
  local name="$1" apply="$2"
  local work
  work="$(mktemp -d "$WORK_ROOT/warehouse-slice.XXXXXX")"
  echo "== $name =="
  rsync -a --exclude .git --exclude target --exclude dist "$WAREHOUSE/" "$work/"
  python3 "$HERE/$apply" "$work"
  (cd "$work" && "$PYTHON" -m pplpack.scripts.compile_graph -p specs/v3.0.0/bw10/project.toml) >/tmp/warehouse-slice-compile.log 2>&1
  local compile_status=$?
  if [[ $compile_status -ne 0 ]]; then
    echo "compile failed with $compile_status"; tail -20 /tmp/warehouse-slice-compile.log
    rm -rf "$work"; return $compile_status
  fi
  python3 "$HERE/check_card.py" "$work"
  local status=$?
  echo "exit=$status"
  rm -rf "$work"
  return $status
}

set +e
run_case "START (expected failure: config only)" "start/apply.py"
start_status=$?
run_case "SOLUTION (expected pass: config + graph)" "solution/apply.py"
solution_status=$?
set -e

if [[ $start_status -eq 0 ]]; then
  echo "LAB INVALID: start unexpectedly produced the new card" >&2
  exit 1
fi
if [[ $solution_status -ne 0 ]]; then
  echo "LAB FAILED: solution did not produce the new card" >&2
  exit 1
fi
echo "LAB OK: start missing card, solution reused skin stem and generated the new AlarmV2"
