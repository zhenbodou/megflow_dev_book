#!/usr/bin/env python3
"""Verify the generated TOML contains the new AlarmV2 and the original three cards."""
import json
import re
import sys
from pathlib import Path

try:
    import tomllib as toml
except ImportError:
    import toml

root = Path(sys.argv[1])
graph = root / "ppls/v3.0.0/bw10/building_all.toml"
text = graph.read_text()
values = {"WORKSPACE": json.dumps(str(root))[1:-1], "WIDTH": "1280", "HEIGHT": "720", "GPU_ID": "0", "DECODE_INTERVAL": "0", "KEY_FRAME_ONLY": "false", "MAX_QUOTA": "3", "PORT": "8424"}
def render_known(match):
    name = match.group(1).strip()
    if name not in values:
        raise SystemExit("FAIL: unknown graph template variable: " + name)
    return values[name]
text = re.sub(r"\{\{([^}]+)\}\}", render_known, text)
data = toml.loads(text)

alarms = []
for g in data.get("graphs", []):
    for node in g.get("nodes", []):
        if node.get("ty") == "AlarmV2":
            alarms.append((g.get("name"), node.get("name"), node.get("event_config_path", ""),
                           node.get("params", {}).get("alert_kind", {})))
new = [a for a in alarms if a[2].endswith("uncovered_skin_lab.json")]
if len(new) != 2:
    print(f"FAIL: expected one uncovered_skin_lab AlarmV2 per mode (2), got {len(new)}; alarms={len(alarms)}")
    for a in alarms:
        print("  ", a[0], a[1], a[2])
    sys.exit(1)
for item in new:
    if item[3].get("ai-paas") != "UNCOVERED_SKIN_LAB":
        print(f"FAIL: alert_kind mismatch: {item[3]}")
        sys.exit(1)
if len(alarms) < 8:
    print(f"FAIL: expected at least 8 AlarmV2 nodes (3 per mode + new), got {len(alarms)}")
    sys.exit(1)
if {item[0] for item in new} != {"image", "video"}:
    print(f"FAIL: new card must exist in both modes, got {[item[0] for item in new]}")
    sys.exit(1)
# The new card must reuse the existing skin stem, not add a new model node.
model_types = [n.get("ty") for n in data.get("nodes", [])]
if model_types.count("CropSkeletonAttrInference") != 2:
    print(f"FAIL: expected 2 CropSkeletonAttrInference declarations (image+video), got {model_types.count('CropSkeletonAttrInference')}")
    sys.exit(1)
print(json.dumps({"alarms": len(alarms), "new_event": new[0][3], "shared_skin_nodes": 2}, ensure_ascii=False))
