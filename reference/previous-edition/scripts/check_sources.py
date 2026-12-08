#!/usr/bin/env python3
"""Check that source anchors cited by the book still exist.

Roots are configurable:
  MEGFLOW_BUILDING_ROOT  default: ../megflow-building-std (relative to book root)
  MEGFLOW_STAND_ROOT     default: ../../code/megflow_stand (relative to book root)

Each anchor records a logical repo, relative path, and optional symbol string.
Missing reference roots are reported as SKIP, not silently treated as success.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BUILDING = (ROOT / "../megflow-building-std").resolve()
if not DEFAULT_BUILDING.is_dir(): DEFAULT_BUILDING = Path("/data/algorithm_warehouse/megflow-building-std")
DEFAULT_STAND = (ROOT / "../../code/megflow_stand").resolve()
if not DEFAULT_STAND.is_dir(): DEFAULT_STAND = Path("/data/code/megflow_stand")

ANCHORS = [
    ("building", "Cargo.toml", "pplcore-std"),
    ("building", "Cargo.lock", "pplcore-rs"),
    ("building", "src/lib.rs", "pub fn export"),
    ("building", "src/models/bw10_fire_detector.rs", "BuildingBw10FireDetector"),
    ("building", "src/filters/multicrop_threshold_filter.rs", "register_filter_v2!"),
    ("building", "src/filters/template_relation_filter.rs", "SprayCounter"),
    ("building", "src/nodes/crop_skeleton_attr_inference.rs", "CropSkeletonAttrInference"),
    ("building", "src/postprocess/uncovered_skin_postprocess.rs", "multi_crop_reduced_score"),
    ("building", "ppls/v3.0.0/building_bw10.graph.py", "FireDetector"),
    ("building", "ppls/v3.0.0/bw10/building_all.toml", "model_type"),
    ("building", "specs/v3.0.0/bw10/project.toml", "publish.image.assets"),
    ("building", "specs/v3.0.0/mc40/project.toml", "aarch64-unknown-linux-gnu"),
    ("building", "configs/v3.0.0/bw10/video/uncovered_skin.json", "multicrop_threshold_filter"),
    ("building", "models/bw10/hvc_det/param.json", "DetectorAnchorBase"),
    ("building", "models/mc40/skin_20251024/param.json", "skin_20251024_mc40_bs4.neu"),
    ("building", "tests/pplinf.bw10.video.yaml", "glider_interface"),
    ("stand:megflow", "flow-message/src/algo_base/frame.rs", "FrameResult"),
    ("stand:megflow", "flow-message/src/algo_base/item.rs", "ItemResult"),
    ("stand:megflow", "flow-rs/src/node/mod.rs", "trait Actor"),
    ("stand:megflow", "flow-rs/src/channel/storage.rs", "bounded"),
    ("stand:pplcore-rs", "src/nodes/alarm_v2.rs", "AlarmV2"),
    ("stand:pplcore-rs", "src/general_alarm_v2/v2/filters/mod.rs", "describe_filter"),
    ("stand:pplcore-rs", "src/core/alarm.rs", "extra_rule"),
    ("stand:pplcore-rs-std", "src/models/mod.rs", "FillerRegistry"),
    ("stand:pplcore-rs-std", "src/nodes/sync_inference.rs", "SyncInference"),
    ("stand:pplcore-rs-std", "src/utils/inference_dump.rs", "PPLCORE_STD_DUMP_MODELS"),
    ("stand:pplcore-template", "pplcore_template/nodes/detector.py", "DetectorStd"),
    ("stand:pplcore-template", "pplcore_template/graphs/alert_graph.py", "AlertGraph"),
    ("stand:pplpack", "pplpack/scripts/compile_graph.py", "compile"),
    ("stand:pplinf", "pplinf/config.py", "class Config"),
    ("stand:mpp-dev", "include/mpp/api.h", "mppContext"),
    ("stand:megsdk-mpp", "include/mpp/mpp.h", "MPP_VERSION"),
    ("stand:mmcv", "mmcv-core/src/stream.rs", "release"),
    ("stand:avrs", "src/frame.rs", "display_width"),
    ("stand:glider-service", "glider-service/src/pipeline.rs", "trait Pipeline"),
    ("stand:aissdk", "ais/download.py", "download_whatever"),
    ("building", "Makefile", "-a $(IMAGE)"),
    ("building", "app/server.py", "dynamic_str = toml.dumps(config)"),
    ("stand:megflow-mclz", "src/filters/flame_wo_human_filter.rs", "human_category"),
    ("building", "src/filters/opened_mucktruck_filter.rs", "expectedCoveredRatio"),
    ("building", "scripts/generate_bw10_assets.py", "def main"),
    ("building", "scripts/prepare_bw10_tests.py", "def main"),
    ("stand:pplcore-rs-std", "src/core/registry.rs", "stringify!($elem)"),
    ("stand:pplcore-rs-std", "src/utils/parse/model.rs", "param_json_to_args"),
    ("stand:megflow", "flow-rs/src/node/shared/runner.rs", "load_static"),
    ("stand:pplinf", "pplinf/cli.py", '"--algocabin"'),
    ("building", "configs/v3.0.0/bw10/video/fire.json", "FIRE__FIRE__fire"),
    ("building", "tests/pplinf.bw10.verified.yaml", "hygon.com/dcu"),
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true", help="fail if any source root is missing")
    args = parser.parse_args()
    building = Path(os.environ.get("MEGFLOW_BUILDING_ROOT", str(DEFAULT_BUILDING))).resolve()
    stand = Path(os.environ.get("MEGFLOW_STAND_ROOT", str(DEFAULT_STAND))).resolve()

    roots = {
        "building": building,
        "stand:megflow": stand / "megflow",
        "stand:megflow-mclz": stand / "megflow-mclz",
        "stand:pplcore-rs": stand / "pplcore-rs",
        "stand:pplcore-rs-std": stand / "pplcore-rs-std",
        "stand:pplcore-template": stand / "pplcore-template",
        "stand:pplpack": stand / "pplpack",
        "stand:pplinf": stand / "pplinf",
        "stand:mpp-dev": stand / "mpp-dev",
        "stand:megsdk-mpp": stand / "megsdk-mpp",
        "stand:mmcv": stand / "mmcv",
        "stand:avrs": stand / "avrs",
        "stand:glider-service": stand / "glider-service",
        "stand:aissdk": stand / "aissdk",
    }

    errors = 0
    checked = 0
    skipped_roots = []
    for repo, relpath, symbol in ANCHORS:
        root = roots[repo]
        if not root.exists():
            skipped_roots.append(str(root))
            print(f"SKIP  {repo}: root missing: {root}")
            continue
        checked += 1
        path = root / relpath
        if not path.exists():
            print(f"FAIL  {repo}/{relpath}: file missing")
            errors += 1
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if symbol and symbol not in text:
            print(f"FAIL  {repo}/{relpath}: symbol not found: {symbol!r}")
            errors += 1
            continue
        print(f"OK    {repo}/{relpath} :: {symbol}")

    print()
    print(f"Source anchors: {checked} anchor(s) checked across {len({repo for repo, _, _ in ANCHORS if roots[repo].exists()})} existing root(s), {len(skipped_roots)} skipped anchor(s), {errors} failure(s)")
    if skipped_roots:
        print("Skipped roots:")
        for root in sorted(set(skipped_roots)):
            print(" -", root)
    return 0 if errors == 0 and not (args.strict and skipped_roots) else 1


if __name__ == "__main__":
    raise SystemExit(main())
