#!/usr/bin/env python3
"""SOLUTION: create the config AND wire a fourth AlertGraph to the existing skin stem."""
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

graph = root / "ppls/v3.0.0/building_bw10.graph.py"
text = graph.read_text()
needle = "    return optimize(make_main_graph(graphs, main_graph_name=mode), optimizers=["
addition = """    graphs['uncovered_skin_lab'] = AlertGraph(
        node_type='pplcore-rs-v2', name='uncovered_skin_lab',
        stem_graph=stems['uncovered_skin'],
        event_params_path=f'{configs_path}/{mode}/uncovered_skin_lab.json',
        insert_workspace=True)
"""
if "uncovered_skin_lab" not in text:
    if needle not in text:
        raise SystemExit("cannot find graph assembly insertion point")
    text = text.replace(needle, addition + needle, 1)
    graph.write_text(text)
print("created", dst.relative_to(root), "and wired AlertGraph")
