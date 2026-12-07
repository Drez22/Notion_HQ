#!/usr/bin/env python3
"""Validate the schema, render the data-model doc, and emit an ordered DDL plan.

Usage:
  python3 scripts/schema_tool.py validate
  python3 scripts/schema_tool.py render     # writes docs/02-data-model.md
  python3 scripts/schema_tool.py ddl        # writes build/ddl-plan.md

Read-only with respect to Notion: it never calls Notion. The DDL plan is the
input for the (agent-run) MCP build or a later REST executor.
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = ROOT / "schema" / "databases.yaml"
VIEWS = ROOT / "schema" / "views.yaml"

STATUS_GROUPS = {"to_do", "in_progress", "complete"}
ROLLUP_FUNCS = {
    "count", "count_values", "empty", "not_empty", "unique", "show_unique",
    "percent_empty", "percent_not_empty", "sum", "average", "median", "min",
    "max", "range", "earliest_date", "latest_date", "date_range", "checked",
    "unchecked", "percent_checked", "percent_unchecked", "show_original",
}
DDL_TYPES = {
    "title": "TITLE", "rich_text": "RICH_TEXT", "date": "DATE", "people": "PEOPLE",
    "checkbox": "CHECKBOX", "url": "URL", "email": "EMAIL",
    "phone_number": "PHONE_NUMBER", "files": "FILES",
    "created_time": "CREATED_TIME", "last_edited_time": "LAST_EDITED_TIME",
}


def load():
    return yaml.safe_load(SCHEMA.read_text()), yaml.safe_load(VIEWS.read_text())


def own_props(schema, key):
    """Properties declared on a database, mixins expanded (no relations/rollups)."""
    db = schema["databases"][key]
    props = []
    for mixin in db.get("include", []):
        props.extend(schema["mixins"][mixin])
    props.extend(db.get("properties", []))
    return props


def relation_props(schema):
    """{db_key: [(prop_name, target_key, declared_here, partner_name)]}"""
    out = {k: [] for k in schema["databases"]}
    for key, db in schema["databases"].items():
        for rel in db.get("relations", []):
            out[key].append((rel["name"], rel["target"], True, rel["dual"]))
            out[rel["target"]].append((rel["dual"], key, False, rel["name"]))
    return out


def all_prop_names(schema, key, rels):
    names = [p["name"] for p in own_props(schema, key)]
    names += [r[0] for r in rels[key]]
    names += [r["name"] for r in schema["databases"][key].get("rollups", [])]
    return names


def validate(schema, views) -> list[str]:
    errors = []
    dbs = schema["databases"]
    rels = relation_props(schema)
    prefixes = {}
    for key, db in dbs.items():
        p = db["id_prefix"]
        if p in prefixes:
            errors.append(f"{key}: id_prefix {p} also used by {prefixes[p]}")
        prefixes[p] = key
        names = all_prop_names(schema, key, rels)
        dupes = {n for n in names if names.count(n) > 1}
        if dupes:
            errors.append(f"{key}: duplicate property names {sorted(dupes)}")
        titles = [p for p in own_props(schema, key) if p["type"] == "title"]
        if len(titles) != 1:
            errors.append(f"{key}: needs exactly one title property")
        for prop in own_props(schema, key):
            t = prop["type"]
            if t in ("select", "multi_select", "status") and not prop.get("options"):
                errors.append(f"{key}.{prop['name']}: no options")
            if t == "status":
                for o in prop["options"]:
                    if o.get("group") not in STATUS_GROUPS:
                        errors.append(f"{key}.{prop['name']}: bad status group on {o}")
            if t == "formula" and not prop.get("expression"):
                errors.append(f"{key}.{prop['name']}: formula without expression")
        for rel in db.get("relations", []):
            if rel["target"] not in dbs:
                errors.append(f"{key}.{rel['name']}: unknown target {rel['target']}")
        for ru in db.get("rollups", []):
            rel = next((r for r in rels[key] if r[0] == ru["relation"]), None)
            if not rel:
                errors.append(f"{key}.{ru['name']}: relation {ru['relation']} not on {key}")
                continue
            target = rel[1]
            if ru["target_property"] not in all_prop_names(schema, target, rels):
                errors.append(f"{key}.{ru['name']}: {target} has no {ru['target_property']}")
            if ru["function"] not in ROLLUP_FUNCS:
                errors.append(f"{key}.{ru['name']}: unknown function {ru['function']}")
    # views reference real databases and properties (quoted names in configure)
    import re
    def check_view(db_key, v, where):
        if db_key not in dbs:
            errors.append(f"{where}: unknown source {db_key}")
            return
        names = set(all_prop_names(schema, db_key, rels))
        cfg = v.get("configure", "")
        refs = re.findall(r'(?:FILTER|BY|ON|TO|AND|OR)\s+\(?"([^"]+)"', cfg)
        for sort in re.findall(r'SORT BY ([^;]+)', cfg):
            refs += re.findall(r'"([^"]+)"', sort)
        for ref in refs:
            if ref not in names:
                errors.append(f"{where}: property '{ref}' not on {db_key}")
    for db_key, vs in views["database_views"].items():
        for v in vs:
            check_view(db_key, v, f"database_views.{db_key}.{v['name']}")
    for page_key, page in views["area_pages"].items():
        for v in page.get("views", []) + page.get("widgets", []):
            check_view(v["source"], v, f"area_pages.{page_key}.{v['name']}")
    return errors


def ddl_for(prop, db):
    t = prop["type"]
    if t in DDL_TYPES:
        s = DDL_TYPES[t]
    elif t in ("select", "multi_select"):
        opts = ", ".join(f"'{o}'" for o in prop["options"])
        s = f"{t.upper()}({opts})"
    elif t == "status":
        opts = ", ".join(f"'{o['name']}':{o.get('color', 'default')}:{o['group']}" for o in prop["options"])
        s = f"STATUS({opts})"
    elif t == "number":
        s = "NUMBER" + (f" FORMAT '{prop['format']}'" if prop.get("format") else "")
    elif t == "unique_id":
        s = f"UNIQUE_ID PREFIX '{db['id_prefix']}'"
    elif t == "formula":
        s = "FORMULA('" + prop["expression"].replace("'", "''") + "')"
    else:
        raise ValueError(t)
    if prop.get("comment"):
        s += " COMMENT '" + prop["comment"].replace("'", "''") + "'"
    return f'"{prop["name"]}" {s}'


def ddl_plan(schema) -> str:
    dbs = schema["databases"]
    lines = ["# DDL build plan (generated — do not edit)", "",
             "Run steps in order. `<id:x>` = data source ID recorded in registry/notion_ids.json.", ""]
    lines += ["## Step 1 — create databases (plain properties only)", ""]
    for key, db in dbs.items():
        plain = [p for p in own_props(schema, key) if p["type"] != "formula"]
        cols = ",\n  ".join(ddl_for(p, db) for p in plain)
        lines += [f"### {db['title']} (`{key}`, parent: {db['location']})", "```sql",
                  f"CREATE TABLE (\n  {cols}\n)", "```", ""]
    lines += ["## Step 2 — relations (two-way)", ""]
    for key, db in dbs.items():
        for r in db.get("relations", []):
            lines.append(f"- `<id:{key}>`: `ADD COLUMN \"{r['name']}\" RELATION('<id:{r['target']}>', DUAL '{r['dual']}')`")
    lines += ["", "## Step 3 — formulas (after relations; some formulas feed rollups)", ""]
    for key, db in dbs.items():
        for p in own_props(schema, key):
            if p["type"] == "formula":
                lines.append(f"- `<id:{key}>`: `ADD COLUMN {ddl_for(p, db)}`")
    lines += ["", "## Step 4 — rollups", ""]
    for key, db in dbs.items():
        for r in db.get("rollups", []):
            lines.append(f"- `<id:{key}>`: `ADD COLUMN \"{r['name']}\" ROLLUP('{r['relation']}', '{r['target_property']}', '{r['function']}')`")
    return "\n".join(lines) + "\n"


def fmt_type(p, db):
    t = p["type"]
    if t in ("select", "multi_select"):
        return f"{t} — {', '.join(p['options'])}"
    if t == "status":
        groups = {}
        for o in p["options"]:
            groups.setdefault(o["group"], []).append(o["name"])
        return "status — " + " · ".join(f"{g}: {', '.join(v)}" for g, v in groups.items())
    if t == "number" and p.get("format"):
        return f"number ({p['format']})"
    if t == "unique_id":
        return f"unique_id ({db['id_prefix']})"
    if t == "formula":
        return f"formula `{p['expression']}`"
    return t


def render(schema, views) -> str:
    dbs = schema["databases"]
    rels = relation_props(schema)
    out = ["# 02 — Data Model (generated from `schema/databases.yaml`)", "",
           "> Generated by `scripts/schema_tool.py render`. Edit the YAML, not this file.", "",
           "## Mixins (shared metadata)", ""]
    for name, props in schema["mixins"].items():
        out.append(f"**`{name}`**: " + ", ".join(f"{p['name']} ({p['type']})" for p in props))
        out.append("")
    out += ["## Relationship map", "", "```mermaid", "erDiagram"]
    for key, db in dbs.items():
        for r in db.get("relations", []):
            out.append(f'  {key} }}o--o{{ {r["target"]} : "{r["name"]} / {r["dual"]}"')
    out += ["```", "", "## Databases", ""]
    for key, db in dbs.items():
        out += [f"### {db['icon']} {db['title']}  ·  `{key}`", "",
                f"*Layer:* {db['layer']} · *Location:* {db['location']} · *ID prefix:* `{db['id_prefix']}` · *Areas:* {', '.join(db['areas'])}", "",
                db["description"].strip(), "",
                "| Property | Type | Notes |", "|---|---|---|"]
        mixin_names = {p["name"] for m in db.get("include", []) for p in schema["mixins"][m]}
        for p in own_props(schema, key):
            if p["name"] in mixin_names:
                continue
            out.append(f"| {p['name']} | {fmt_type(p, db)} | {p.get('comment', '')} |")
        for name, target, declared, partner in rels[key]:
            side = "declared here" if declared else "dual"
            out.append(f"| {name} | relation → {dbs[target]['title']} | ↔ `{partner}` ({side}) |")
        for r in db.get("rollups", []):
            out.append(f"| {r['name']} | rollup {r['function']}({r['relation']}.{r['target_property']}) | |")
        out += ["", f"*Plus mixins:* {', '.join(db.get('include', []))}", ""]
    out += ["## Deferred databases", ""]
    for d in schema.get("deferred", []):
        out.append(f"- **{d['name']}** — {d['reason']}")
    total_props = sum(len(all_prop_names(schema, k, rels)) for k in dbs)
    total_rels = sum(len(db.get("relations", [])) for db in dbs.values())
    out += ["", f"**Totals:** {len(dbs)} databases · {total_rels} two-way relations · {total_props} properties (incl. mixins)", ""]
    return "\n".join(out)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "validate"
    schema, views = load()
    errors = validate(schema, views)
    if errors:
        print("Schema errors:\n  " + "\n  ".join(errors))
        sys.exit(1)
    if cmd == "validate":
        print(f"OK: {len(schema['databases'])} databases valid")
    elif cmd == "render":
        (ROOT / "docs" / "02-data-model.md").write_text(render(schema, views))
        print("wrote docs/02-data-model.md")
    elif cmd == "ddl":
        (ROOT / "build").mkdir(exist_ok=True)
        (ROOT / "build" / "ddl-plan.md").write_text(ddl_plan(schema))
        print("wrote build/ddl-plan.md")
    else:
        sys.exit(f"unknown command {cmd}")


if __name__ == "__main__":
    main()
