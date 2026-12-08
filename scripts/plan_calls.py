#!/usr/bin/env python3
"""Resolve build/ddl-plan.md placeholders with registry IDs and group a step's
statements into one update_data_source call per database.

Usage: python3 scripts/plan_calls.py <step>   -> JSON {data_source_id: "stmt; stmt"}
"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
reg = json.loads((ROOT / "registry/notion_ids.json").read_text())["objects"]
ids = {k[3:]: v["data_source_id"] for k, v in reg.items() if k.startswith("db.")}
plan = (ROOT / "build/ddl-plan.md").read_text()
step = sys.argv[1]
body = re.search(rf"## Step {step} .*?\n(.*?)(?=\n## Step |\Z)", plan, re.S).group(1)
calls = {}
for key, stmt in re.findall(r"- `<id:(\w+)>`: `(.*)`$", body, re.M):
    stmt = re.sub(r"<id:(\w+)>", lambda m: ids[m.group(1)], stmt)
    calls.setdefault(ids[key], []).append(stmt)
print(json.dumps({k: "; ".join(v) for k, v in calls.items()}, indent=1))
