#!/usr/bin/env python3
"""Run the executable teaching labs and print a machine-readable summary."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(label: str, command: list[str], cwd: Path) -> dict:
    proc = subprocess.run(command, cwd=str(cwd), text=True, capture_output=True)
    return {
        "label": label,
        "command": " ".join(command),
        "cwd": str(cwd.relative_to(ROOT)),
        "exit": proc.returncode,
        "stdout_tail": proc.stdout.strip().splitlines()[-8:],
        "stderr_tail": proc.stderr.strip().splitlines()[-8:],
    }


def main() -> int:
    results = []
    results.append(run("framework Rust compile-boundary tests", [sys.executable, "-m", "unittest", "discover", "-s", "labs/framework-rust", "-q"], ROOT))

    results.append(run("expert temporal-state tests", [sys.executable, "-m", "unittest", "discover", "-s", "labs/expert-state-machine", "-q"], ROOT))
    results.append(run("diagnosis-range regression tests", [sys.executable, "-m", "unittest", "discover", "-s", "labs/diagnosis-range", "-q"], ROOT))
    results.append(run("source-study evidence tests", [sys.executable, "-m", "unittest", "discover", "-s", "scripts", "-p", "test_source_study.py", "-q"], ROOT))

    results.append(run("foundation Python tests", [sys.executable, "-m", "unittest", "-q", "test_threshold.py"], ROOT / "labs/foundations"))
    results.append(run("review regression/negative cases", [sys.executable, "-m", "unittest", "discover", "-s", "scripts", "-p", "test_review_tools.py", "-q"], ROOT))
    rustc = shutil.which("rustc")
    for label, source in [("foundation Rust tests", "labs/foundations/threshold.rs"), ("custom filter pure-rule Rust tests", "examples/custom_filter/multicrop_consistency_logic.rs")]:
        if not rustc:
            results.append({"label": label, "exit": None, "note": "rustc unavailable; not validated"})
            continue
        with tempfile.TemporaryDirectory(prefix="megflow-book-rust-") as tmp:
            binary = str(Path(tmp) / "tests")
            compiled = run(label + " compile", [rustc, "--edition=2021", "--test", str(ROOT / source), "-o", binary], ROOT)
            results.append(compiled)
            if compiled["exit"] == 0:
                results.append(run(label, [binary], ROOT))
    results.append(run(
        "minimal-pipeline unit tests",
        [sys.executable, "-m", "unittest", "-q", "test_sim.py"],
        ROOT / "labs/minimal-pipeline",
    ))
    results.append(run(
        "performance view tests",
        [sys.executable, "-m", "unittest", "-q", "test_nchw_view.py"],
        ROOT / "labs/performance",
    ))

    building = os.environ.get("MEGFLOW_BUILDING_ROOT")
    if building:
        results.append(run(
            "model audit (active warehouse)",
            [sys.executable, str(ROOT / "examples/model_audit/audit_model.py"),
             str(Path(building) / "models/bw10/hvc_det")],
            ROOT,
        ))
    else:
        results.append({
            "label": "model audit (active warehouse)",
            "exit": None,
            "note": "MEGFLOW_BUILDING_ROOT not set; skipped",
        })

    print(json.dumps(results, ensure_ascii=False, indent=2))
    print("Lab summary: " + str(sum(r.get("exit") == 0 for r in results)) + " executed checks passed, " + str(sum(r.get("exit") is None for r in results)) + " skipped, " + str(sum(r.get("exit") not in (0, None) for r in results)) + " failed")
    # A skipped optional audit is reported, not counted as a pass or a failure.
    return 0 if all(r.get("exit") in (0, None) for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
