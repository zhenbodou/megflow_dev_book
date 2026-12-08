#!/usr/bin/env bash
# C ABI/lifecycle lab. Uses real copied MMCV headers and a teaching stub library.
# The stub is NOT libmmcv_core.so; it only exercises the declared API contract.
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
BUILD="${MEGFLOW_LAB_WORK_ROOT:-/tmp/one-road-framework-work}"
mkdir -p "$BUILD"
BUILD="$(mktemp -d "$BUILD/mmcv-c-harness.XXXXXX")"
trap 'rm -rf "$BUILD"' EXIT

build_and_run () {
  local name="$1" stub="$2"
  echo "== $name =="
  cc -std=c11 -Wall -Wextra -I"$HERE/headers" \
    "$HERE/harness.c" "$HERE/$stub" -o "$BUILD/harness"
  local compile_status=$?
  if [[ $compile_status -ne 0 ]]; then
    echo "compile failed with $compile_status" >&2
    return $compile_status
  fi
  "$BUILD/harness"
  local run_status=$?
  echo "exit=$run_status"
  return $run_status
}

set +e
build_and_run "START (expected failure)" "stub_start.c"
start_status=$?
build_and_run "SOLUTION (expected pass)" "stub_solution.c"
solution_status=$?
set -e

if [[ $start_status -eq 0 ]]; then
  echo "LAB INVALID: start stub unexpectedly delivered the callback" >&2
  exit 1
fi
if [[ $solution_status -ne 0 ]]; then
  echo "LAB FAILED: solution stub did not deliver the callback" >&2
  exit 1
fi
echo "LAB OK: start lost the callback, solution delivered it"
