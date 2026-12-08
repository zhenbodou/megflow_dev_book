#!/usr/bin/env python3
"""Run the teaching pipeline. TEACHING SIMULATION — not MegFlow."""

import argparse
import json
from pathlib import Path

from megflow_sim import build_pipeline

HERE = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(HERE / "cards/teaching_skin.json"))
    parser.add_argument("--rule", default=str(HERE / "rules/teaching_skin_rule.json"))
    parser.add_argument("--scenario", default=str(HERE / "scenarios/skin_video.json"))
    parser.add_argument("--describe", action="store_true", help="print every candidate's filter evidence")
    parser.add_argument("--json-only", action="store_true", help="print only machine-readable result")
    args = parser.parse_args()

    pipeline = build_pipeline(args.config, args.rule, args.scenario)
    result = pipeline.run(describe=args.describe)

    if not args.json_only:
        print("== teaching pipeline ==")
        print("event=%s target=%s tracking=%s" % (
            result["pipeline"]["event"], result["pipeline"]["target"], result["pipeline"]["tracking"]))
        print("filters: " + " -> ".join(result["pipeline"]["filters"]))
        print("frames=%d processed=%d alarms=%d" % (
            result["frames"], result["processed"], result["alarm_count"]))
        for alarm in result["alarms"]:
            print("ALARM frame=%d item=%d category=%s track=%d score=%s" % (
                alarm["frame_id"], alarm["item_id"], alarm["category"], alarm["track_id"], alarm["score"]))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
