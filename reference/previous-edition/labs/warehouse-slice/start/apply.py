#!/usr/bin/env python3
"""START: create a new alarm config but forget to wire it into graph.py."""
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
for mode in ("image", "video"):
    src = root / f"configs/v3.0.0/bw10/{mode}/uncovered_skin.json"
    dst = root / f"configs/v3.0.0/bw10/{mode}/uncovered_skin_lab.json"
    config = json.loads(src.read_text())
    alarm = config["alarms"][0]
    alarm["event_type"]["ai-paas"] = "UNCOVERED_SKIN_LAB"
    alarm["event_type"]["legacy"] = "uncovered_skin_lab"
    dst.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n")
    print("created", dst.relative_to(root), "(graph.py NOT wired)")
