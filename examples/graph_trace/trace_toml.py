#!/usr/bin/env python3
"""Trace a generated MegFlow TOML: graphs, nodes, edges, and referenced files.

Renders simple {{ VAR }} placeholders with defaults (or a JSON mapping), parses
the TOML, prints the topology, and checks event_config_path/model_path targets.

Requires the `toml` Python package (already used by the warehouse tooling).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DEFAULTS = {
    "WORKSPACE": ".",
    "PORT": "8424",
    "GPU_ID": "0",
    "WIDTH": "1280",
    "HEIGHT": "720",
    "KEY_FRAME_ONLY": "false",
    "DECODE_INTERVAL": "0",
    "MAX_QUOTA": "1",
    "MAX_STREAMS": "1",
}


def render(text: str, values: dict) -> str:
    pattern = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")
    missing = sorted({m.group(1) for m in pattern.finditer(text)} - values.keys())
    if missing:
        raise ValueError("unresolved template variables: " + ", ".join(missing))
    rendered = pattern.sub(lambda m: str(values[m.group(1)]).lower() if isinstance(values[m.group(1)], bool) else str(values[m.group(1)]), text)
    if "{{" in rendered or "{%" in rendered:
        raise ValueError("unsupported template expression; use the owning compiler/renderer")
    return rendered


def resolve_path(value: str, workspace: Path) -> Path:
    value = value.replace("{{WORKSPACE}}", str(workspace))
    path = Path(value)
    return path if path.is_absolute() else (workspace / path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("toml_path", type=Path)
    parser.add_argument("--workspace", type=Path, default=Path("."))
    parser.add_argument("--render-values", type=Path, help="JSON mapping for template variables")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    try:
        try:
            import tomllib as toml
        except ImportError:
            import toml  # type: ignore
    except ImportError:
        print("ERROR: Python package 'toml' is required (pip install toml)", file=sys.stderr)
        return 2

    values = dict(DEFAULTS)
    if args.render_values:
        values.update(json.loads(args.render_values.read_text(encoding="utf-8")))
    workspace = args.workspace.resolve()
    values["WORKSPACE"] = str(workspace)

    try:
        text = render(args.toml_path.read_text(encoding="utf-8"), values)
        data = toml.loads(text)
    except (OSError, ValueError) as exc:
        print("TRACE FAILED: " + str(exc), file=sys.stderr)
        return 1

    graphs = data.get("graphs", [])
    top_nodes = data.get("nodes", [])
    result = {"main": data.get("main"), "graphs": [], "top_nodes": [], "missing": []}

    path_keys = {"event_config_path", "model_path", "anchor_path", "anchor_filename"}

    def inspect(value, location):
        if isinstance(value, dict):
            for key, child in value.items():
                if key in path_keys:
                    candidates = ([child] if isinstance(child, str) else
                                  [x["path"] for x in child if isinstance(x, dict) and isinstance(x.get("path"), str)]
                                  if isinstance(child, list) else [])
                    for candidate in candidates:
                        path = resolve_path(candidate, workspace)
                        result.setdefault("references", []).append({"location": location + "." + key, "path": str(path), "exists": path.is_file()})
                        if not path.is_file(): result["missing"].append(str(path))
                inspect(child, location + "." + key)
        elif isinstance(value, list):
            for i, child in enumerate(value): inspect(child, location + f"[{i}]")

    inspect(data, "root")
    for graph in graphs:
        result["graphs"].append({
            "name": graph.get("name"),
            "nodes": [{"name": n.get("name"), "ty": n.get("ty"), "cloned": n.get("cloned")} for n in graph.get("nodes", [])],
            "edges": [c.get("ports", []) for c in graph.get("connections", [])],
        })
    for node in top_nodes:
        result["top_nodes"].append({"name": node.get("name"), "ty": node.get("ty"), "cloned": node.get("cloned"), "model": None})
    if not graphs:
        result["missing"].append("no [[graphs]] declarations; not a complete generated graph")
    result["limits"] = "Checks only listed path fields and topology; does not validate MegFlow types, runtime config, library loading or inference."

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"main = {result['main']}")
        for graph in result["graphs"]:
            print(f"\n[graph] {graph['name']}: {len(graph['nodes'])} nodes, {len(graph['edges'])} edges")
            for node in graph["nodes"]:
                extra = f" cloned={node['cloned']}" if node.get("cloned") else ""
                print(f"  - {node['name']} :: {node['ty']}{extra}")
        print(f"\n[top-level nodes] {len(result['top_nodes'])}")
        for node in result["top_nodes"]:
            print(f"  - {node['name']} :: {node['ty']} cloned={node.get('cloned')}")
            if node["model"]:
                print(f"      model={node['model']}")
        if result["missing"]:
            print("\nMISSING PATHS:")
            for path in result["missing"]:
                print(" -", path)
        else:
            print("\nAll inspected event/model/anchor paths exist; runtime not validated.")

    return 0 if not result["missing"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
