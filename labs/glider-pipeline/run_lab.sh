#!/usr/bin/env bash
# Real glider-service lab: copy source, add a strict pipeline-selection helper,
# wire it into create_stream, and run an integration test.
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
STAND_ROOT="${MEGFLOW_STAND_ROOT:-/data/code/megflow_stand}"
SOURCE="$STAND_ROOT/glider-service"
WORK_ROOT="${MEGFLOW_LAB_WORK_ROOT:-/tmp/one-road-framework-work}"
mkdir -p "$WORK_ROOT"
WORK="$(mktemp -d "$WORK_ROOT/glider-pipeline.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT

if [[ ! -d "$SOURCE/glider-service/src" ]]; then
  echo "SKIP: glider-service source not found at $SOURCE" >&2
  exit 2
fi

echo "copying glider-service source to $WORK"
rsync -a --exclude .git --exclude target "$SOURCE/" "$WORK/"

run_case () {
  local name="$1" helper="$2"
  echo "== $name =="
  cp "$HERE/$helper" "$WORK/glider-service/src/pipeline_selection.rs"
  # Expose the helper and call it from create_stream before the existing fallback.
  if ! grep -q 'pipeline_selection' "$WORK/glider-service/src/lib.rs"; then
    printf '\npub mod pipeline_selection;\n' >> "$WORK/glider-service/src/lib.rs"
  fi
  python3 - "$WORK/glider-service/src/service.rs" <<'PY'
from pathlib import Path
import sys
path = Path(sys.argv[1])
text = path.read_text()
needle = "        let mut streams = self.streams.write().await;\n"
call = (
    "        crate::pipeline_selection::select_pipeline_name(\n"
    "            &params.info.pipeline_name,\n"
    "            &self.option.pipeline_names,\n"
    "            crate::pipeline_selection::strict_selection_enabled(),\n"
    "        )?;\n\n"
)
if "strict_selection_enabled" not in text:
    if needle not in text:
        raise SystemExit("cannot find create_stream insertion point")
    text = text.replace(needle, call + needle, 1)
    path.write_text(text)
PY
  mkdir -p "$WORK/glider-service/tests"
  cp "$HERE/tests/lab_pipeline.rs" "$WORK/glider-service/tests/lab_pipeline.rs"
  (cd "$WORK" && CARGO_TARGET_DIR="${GLIDER_TARGET_DIR:-/tmp/one-road-framework-target/glider-pipeline}" cargo test -p glider-service --test lab_pipeline --offline -- --nocapture)
  local status=$?
  echo "exit=$status"
  return $status
}

set +e
run_case "START (expected failure)" "start/pipeline_selection.rs"
start_status=$?
run_case "SOLUTION (expected pass)" "solution/pipeline_selection.rs"
solution_status=$?
set -e

if [[ $start_status -eq 0 ]]; then
  echo "LAB INVALID: start helper unexpectedly passed" >&2
  exit 1
fi
if [[ $solution_status -ne 0 ]]; then
  echo "LAB FAILED: solution helper did not pass" >&2
  exit 1
fi
echo "LAB OK: start failed, solution passed"
