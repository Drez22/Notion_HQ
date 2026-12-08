#!/usr/bin/env python3
"""Validate the schema, render the data-model doc, and emit an ordered DDL plan.

Usage:
  python3 scripts/schema_tool.py validate   # schema + views + seed files
  python3 scripts/schema_tool.py render     # writes docs/02-data-model.md
  python3 scripts/schema_tool.py ddl        # writes build/ddl-plan.md
  python3 scripts/schema_tool.py seed       # writes build/seed/services.json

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
SEED_SERVICES = ROOT / "schema" / "seed" / "services.yaml"
LAYOUTS = ROOT / "schema" / "layouts.yaml"

import re

# Seed key -> Service Offerings property (select/multi-select values are
# checked against the property's options).
SERVICE_SEED_FIELDS = {
    "service_line": "Service Line",
    "commercial_availability": "Commercial Availability",
    "technical_capability": "Technical Capability",
    "strategic_priority": "Strategic Priority",
    "current_maturity": "Current Maturity",
    "target_maturity": "Target Maturity",
    "target_buyer": "Target Buyer",
    "industry_specializations": "Industry Specializations",
    "engagement_models": "Engagement Models",
    "pricing_models": "Pricing Models",
    "indicative_duration": "Indicative Duration",
    "billing_cadences": "Billing Cadences",
}
# Evidence required in a seed row before it may claim a maturity stage.
# Mirrors the Notion "Evidence Maturity" formula (docs/08).
MATURITY_GATES = {
    "Standardized": {"delivered_projects": 3, "methodology_docs": 1, "reusable_assets": 1,
                     "documented_outcomes": 1, "indicative_deliverables": True},
    "Productized":  {"delivered_projects": 3, "methodology_docs": 1, "reusable_assets": 1,
                     "documented_outcomes": 2, "case_studies": 1, "indicative_deliverables": True,
                     "starting_price": True},
}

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


MAX_DASHBOARD_WIDGETS = 12  # Notion limit (create-view error, 2026-12-08)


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
    # formulas: every prop("X") exists; formulas reading rollups (or other
    # after_rollups formulas) must be flagged after_rollups so the DDL plan
    # creates them after the rollups exist.
    for key in dbs:
        names = set(all_prop_names(schema, key, rels))
        rollup_names = {r["name"] for r in dbs[key].get("rollups", [])}
        late = {p["name"] for p in own_props(schema, key) if p.get("after_rollups")}
        for prop in own_props(schema, key):
            if prop["type"] != "formula":
                continue
            refs = set(re.findall(r'prop\("([^"]+)"\)', prop["expression"]))
            for ref in refs - names:
                errors.append(f"{key}.{prop['name']}: formula references unknown property '{ref}'")
            if refs & (rollup_names | (late - {prop["name"]})) and not prop.get("after_rollups"):
                errors.append(f"{key}.{prop['name']}: reads a rollup; set after_rollups: true")
        # Notion cannot roll up a rollup (spike: cannot_rollup_a_rollup).
        # Copy the rollup into a formula on the source database and roll that up.
        for ru in dbs[key].get("rollups", []):
            rel = next((r for r in rels[key] if r[0] == ru["relation"]), None)
            if rel and ru["target_property"] in {r["name"] for r in dbs[rel[1]].get("rollups", [])}:
                errors.append(f"{key}.{ru['name']}: rolls up rollup {rel[1]}.{ru['target_property']}; "
                              "roll up a formula copy instead")
    try:
        build_levels(schema)
    except ValueError as e:
        errors.append(str(e))
    # views reference real databases and properties (quoted names in configure)
    def check_view(db_key, v, where):
        if db_key not in dbs:
            errors.append(f"{where}: unknown source {db_key}")
            return
        names = set(all_prop_names(schema, db_key, rels))
        cfg = re.sub(r'CAPTION "[^"]*"', "", v.get("configure", ""))
        refs = re.findall(r'(?:FILTER|BY|ON|TO|AND|OR)\s+\(?"([^"]+)"', cfg)
        for clause in re.findall(r'(?:SORT BY|SHOW|HIDE) ([^;]+)', cfg):
            refs += re.findall(r'"([^"]+)"', clause)
        for ref in refs:
            if ref not in names:
                errors.append(f"{where}: property '{ref}' not on {db_key}")
        # The MCP view DSL silently drops filters on formula properties.
        formulas = {p["name"] for p in own_props(schema, db_key) if p.get("type") == "formula"}
        for ref in re.findall(r'(?:FILTER|AND|OR)\s+\(?"([^"]+)"', cfg):
            if ref in formulas:
                errors.append(f"{where}: filters on formula '{ref}' (dropped by Notion); "
                              "filter on its inputs instead")
    for db_key, vs in views["database_views"].items():
        for v in vs:
            check_view(db_key, v, f"database_views.{db_key}.{v['name']}")
    for page_key, page in views["area_pages"].items():
        if len(page.get("widgets", [])) > MAX_DASHBOARD_WIDGETS:
            errors.append(f"area_pages.{page_key}: {len(page['widgets'])} widgets; "
                          f"Notion allows {MAX_DASHBOARD_WIDGETS}")
        for v in page.get("views", []) + page.get("widgets", []):
            check_view(v["source"], v, f"area_pages.{page_key}.{v['name']}")
    errors += validate_service_seed(schema)
    errors += validate_layouts(schema)
    if not errors and SERVICE_TEMPLATE.exists():
        try:
            render_service_page(None)
            for r in yaml.safe_load(SEED_SERVICES.read_text())["offerings"]:
                render_service_page(r)
        except ValueError as e:
            errors.append(f"templates/service-offering.md: {e}")
    return errors


def validate_service_seed(schema) -> list[str]:
    """Seed rules: expected count, unique names, valid options, flagship
    designation, maturity ordering, and evidence gates for Standardized /
    Productized claims."""
    if not SEED_SERVICES.exists():
        return []
    seed = yaml.safe_load(SEED_SERVICES.read_text())
    errors = []
    props = {p["name"]: p for p in own_props(schema, "services")}
    stages = props["Current Maturity"]["options"]
    rows = seed.get("offerings", [])
    where = "seed/services"
    if len(rows) != seed.get("expected_count", len(rows)):
        errors.append(f"{where}: {len(rows)} offerings, expected {seed['expected_count']}")
    names = [r["name"] for r in rows]
    for n in {n for n in names if names.count(n) > 1}:
        errors.append(f"{where}: duplicate offering '{n}' (breaks idempotent upsert)")
    for line, expected in (seed.get("expected_per_line") or {}).items():
        got = sum(1 for r in rows if r.get("service_line") == line)
        if got != expected:
            errors.append(f"{where}: {line} has {got} offerings, expected {expected}")
    flagships = set(seed.get("flagships", []))
    for f in flagships - set(names):
        errors.append(f"{where}: flagship '{f}' is not an offering")
    emerging = set(seed.get("emerging_offerings", []))
    for f in emerging - set(names):
        errors.append(f"{where}: emerging offering '{f}' is not an offering")
    for r in rows:
        w = f"{where}.{r['name']}"
        unknown = set(r) - set(SERVICE_SEED_FIELDS) - {
            "name", "summary", "business_problems", "indicative_deliverables", "duration_drivers",
            "standardization_opportunities", "evidence"}
        if unknown:
            errors.append(f"{w}: unknown keys {sorted(unknown)}")
        if not r.get("service_line"):
            errors.append(f"{w}: service_line required")
        for key, prop_name in SERVICE_SEED_FIELDS.items():
            val = r.get(key)
            if val in (None, [], ""):
                continue
            opts = props[prop_name]["options"]
            vals = val if isinstance(val, list) else [val]
            if props[prop_name]["type"] == "select" and isinstance(val, list):
                errors.append(f"{w}: {key} must be a single value")
            for v in vals:
                if v not in opts:
                    errors.append(f"{w}: {key} '{v}' not in {prop_name} options")
        durs = r.get("indicative_duration") or []
        if durs:
            order = props["Indicative Duration"]["options"]
            idx = sorted(order.index(d) for d in durs if d in order)
            if "Ongoing" not in durs and idx != list(range(idx[0], idx[-1] + 1)):
                errors.append(f"{w}: indicative_duration must be a contiguous span, got {durs}")
        if "Retainer" in (r.get("pricing_models") or []) and not (
                set(r.get("billing_cadences") or []) & {"Weekly", "Bi-Weekly", "Monthly", "Quarterly"}):
            errors.append(f"{w}: Retainer pricing needs a recurring billing cadence")
        if r["name"] in emerging and r.get("commercial_availability") != "Emerging":
            errors.append(f"{w}: listed in emerging_offerings but commercial_availability != Emerging")
        if r.get("commercial_availability") == "Emerging" and r["name"] not in emerging:
            errors.append(f"{w}: Emerging availability but not listed in emerging_offerings")
        if r.get("strategic_priority") == "Flagship" and r["name"] not in flagships:
            errors.append(f"{w}: Flagship priority but not listed in flagships")
        if r["name"] in flagships and r.get("strategic_priority") != "Flagship":
            errors.append(f"{w}: listed as flagship but strategic_priority != Flagship")
        cur, tgt = r.get("current_maturity"), r.get("target_maturity")
        if cur and tgt and stages.index(tgt) < stages.index(cur):
            errors.append(f"{w}: target_maturity {tgt} is below current_maturity {cur}")
        if r["name"] in flagships and tgt and stages.index(tgt) < stages.index("Standardized"):
            errors.append(f"{w}: flagship target_maturity must be Standardized or higher")
        gate = MATURITY_GATES.get(cur)
        if gate:
            ev = r.get("evidence") or {}
            for k, need in gate.items():
                have = ev.get(k) if k in ev else r.get(k)
                ok = bool(have) if need is True else (isinstance(have, int) and have >= need)
                if not ok:
                    errors.append(f"{w}: claims {cur} without evidence '{k}' (need {need})")
        if r.get("starting_price") is not None:
            errors.append(f"{w}: pricing must stay blank in seed")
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


def build_levels(schema) -> dict:
    """Dependency level of every formula and rollup, per database.

    Level 1 = relations. A formula sits one level above the highest property
    it reads; a rollup one level above its target (min 2). Spike results:
    a formula cannot reference a formula created in the same call, and a
    rollup needs its relation and target to exist, so each level is a
    separate update_data_source call.
    """
    dbs = schema["databases"]
    rels = relation_props(schema)
    kinds = {}
    for key in dbs:
        for p in own_props(schema, key):
            kinds[(key, p["name"])] = ("formula", p) if p["type"] == "formula" else ("plain", p)
        for r in rels[key]:
            kinds[(key, r[0])] = ("relation", r)
        for ru in dbs[key].get("rollups", []):
            kinds[(key, ru["name"])] = ("rollup", ru)
    memo, stack = {}, set()

    def level(node):
        if node in memo:
            return memo[node]
        if node in stack:
            raise ValueError(f"dependency cycle at {node[0]}.{node[1]}")
        kind, obj = kinds.get(node, ("plain", None))
        stack.add(node)
        if kind == "plain":
            lv = 0
        elif kind == "relation":
            lv = 1
        elif kind == "formula":
            refs = re.findall(r'prop\("([^"]+)"\)', obj["expression"])
            lv = 1 + max([level((node[0], r)) for r in refs] or [0])
        else:
            rel = next(r for r in rels[node[0]] if r[0] == obj["relation"])
            lv = max(2, 1 + level((rel[1], obj["target_property"])))
        stack.discard(node)
        memo[node] = lv
        return lv

    return {n: level(n) for n, (k, _) in kinds.items() if k in ("formula", "rollup")}


def ddl_plan(schema) -> str:
    dbs = schema["databases"]
    levels = build_levels(schema)
    lines = ["# DDL build plan (generated — do not edit)", "",
             "Run steps in order. `<id:x>` = data source ID recorded in registry/notion_ids.json.",
             "Within a step, send one `update_data_source` call per database. Steps are",
             "dependency levels: never merge two steps into one call (Notion rejects a",
             "formula that reads a property created in the same call).", ""]
    lines += ["## Step 1 — create databases (plain properties only)", ""]
    for key, db in dbs.items():
        plain = [p for p in own_props(schema, key) if p["type"] != "formula"]
        cols = ",\n  ".join(ddl_for(p, db) for p in plain)
        lines += [f"### {db['title']} (`{key}`, parent: {db['location']})", "```sql",
                  f"CREATE TABLE (\n  {cols}\n)", "```", ""]
    lines += ["## Step 2 — relations (two-way)", ""]
    for key, db in dbs.items():
        for r in db.get("relations", []):
            # self-relations need an explicit synced_id (Notion MCP requirement)
            sync = f" '{r['dual'].lower().replace(' ', '_').replace('-', '_')}'" if r["target"] == key else ""
            lines.append(f"- `<id:{key}>`: `ADD COLUMN \"{r['name']}\" RELATION('<id:{r['target']}>', DUAL '{r['dual']}'{sync})`")
    step = 3
    for lv in range(1, max(levels.values()) + 1):
        items = []
        for key, db in dbs.items():
            for p in own_props(schema, key):
                if p["type"] == "formula" and levels[(key, p["name"])] == lv:
                    items.append(f"- `<id:{key}>`: `ADD COLUMN {ddl_for(p, db)}`")
            for r in db.get("rollups", []):
                if levels[(key, r["name"])] == lv:
                    items.append(f"- `<id:{key}>`: `ADD COLUMN \"{r['name']}\" ROLLUP('{r['relation']}', "
                                 f"'{r['target_property']}', '{r['function']}')`")
        if items:
            lines += ["", f"## Step {step} — dependency level {lv} (formulas and rollups)", ""] + items
            step += 1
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


SERVICE_TEMPLATE = ROOT / "templates" / "service-offering.md"


def render_service_page(row: dict | None) -> str:
    """Fill templates/service-offering.md. row=None renders the blank database
    template (placeholders become prompts)."""
    text = SERVICE_TEMPLATE.read_text()
    blank = '<span color="gray">To be written.</span>'
    def fmt(v):
        if v in (None, "", []):
            return blank
        return ", ".join(v) if isinstance(v, list) else str(v)
    r = row or {}
    buyers = r.get("target_buyer") or []
    values = {
        "summary": fmt(r.get("summary")),
        "service_line": fmt(r.get("service_line")),
        "industry_specializations": fmt(r.get("industry_specializations")) if r.get("industry_specializations") or not row
            else "None specific (all industries)",
        "engagement_models": fmt(r.get("engagement_models")),
        "business_problems": fmt(r.get("business_problems")),
        "target_buyers": "\n".join(f"- {b}" for b in buyers) if buyers else blank,
        "indicative_duration": fmt(r.get("indicative_duration")),
        "duration_drivers": fmt(r.get("duration_drivers")),
        "indicative_deliverables": fmt(r.get("indicative_deliverables")),
        "pricing_models": fmt(r.get("pricing_models")),
        "billing_cadences": fmt(r.get("billing_cadences")),
        "target_maturity": fmt(r.get("target_maturity")),
    }
    for k, v in values.items():
        text = text.replace("{{" + k + "}}", v)
    leftover = re.findall(r"{{(\w+)}}", text)
    if leftover:
        raise ValueError(f"unfilled placeholders: {leftover}")
    return text


def seed_payload(schema) -> dict:
    """Idempotent seed payload: rows keyed by Name; the executor queries the
    data source for each Name and creates only missing rows (updates
    properties on existing rows, never overwrites edited page bodies)."""
    seed = yaml.safe_load(SEED_SERVICES.read_text())
    rows = []
    for r in seed["offerings"]:
        props = {"Name": r["name"]}
        for key, prop in SERVICE_SEED_FIELDS.items():
            if r.get(key) not in (None, [], ""):
                props[prop] = r[key]
        props["Summary"] = r["summary"]
        props["Business Problems Solved"] = r["business_problems"]
        props["Duration Drivers"] = r["duration_drivers"]
        props["Indicative Deliverables"] = r["indicative_deliverables"]
        props["Confidentiality"] = "Internal"
        props["Review Cycle"] = "Quarterly"
        rows.append({"key": r["name"], "properties": props, "content": render_service_page(r)})
    return {"data_source": "services", "upsert_key": "Name",
            "template": {"name": "Service Offering", "content": render_service_page(None),
                         "properties": {"Commercial Availability": "In Development",
                                        "Current Maturity": "Emerging",
                                        "Strategic Priority": "Core",
                                        "Confidentiality": "Internal",
                                        "Review Cycle": "Quarterly"}},
            "rows": rows}


def plan_upsert(rows: list[dict], existing: dict[str, list[str]], key: str = "Name") -> dict:
    """Idempotent record plan. `existing` maps title -> page IDs already in the
    data source (from query_data_sources). Notion does not enforce unique
    titles, so a title seen more than once is a conflict to resolve by hand,
    never a write target. Re-running against its own output yields no creates."""
    plan = {"create": [], "update": [], "conflict": []}
    seen = set()
    for r in rows:
        k = r[key]
        if k in seen:
            plan["conflict"].append({"key": k, "reason": "duplicate in input"})
            continue
        seen.add(k)
        ids = existing.get(k, [])
        if not ids:
            plan["create"].append(r)
        elif len(ids) == 1:
            plan["update"].append({"id": ids[0], "properties": r})
        else:
            plan["conflict"].append({"key": k, "reason": f"{len(ids)} existing pages", "ids": ids})
    return plan


# ─────────────────────────── Page layouts ───────────────────────────
def load_layouts() -> dict:
    return yaml.safe_load(LAYOUTS.read_text())["layouts"] if LAYOUTS.exists() else {}


def _layout_entry(name: str) -> dict:
    if name.endswith("~"):
        return {"property": name[:-1], "visibility": "hide_if_empty"}
    if name.endswith("!"):
        return {"property": name[:-1], "visibility": "hide"}
    return {"property": name}


def validate_layouts(schema, layouts=None) -> list[str]:
    """Every non-title property is placed exactly once (pinned, a relation
    view, or a sidebar section); names exist; views use relations."""
    layouts = load_layouts() if layouts is None else layouts
    errors = []
    rels = relation_props(schema)
    for key, lay in layouts.items():
        if key not in schema["databases"]:
            errors.append(f"layouts.{key}: unknown database")
            continue
        title = next(p["name"] for p in own_props(schema, key) if p["type"] == "title")
        names = set(all_prop_names(schema, key, rels)) - {title}
        rel_names = {r[0] for r in rels[key]}
        placed = list(lay.get("pinned", [])) + list(lay.get("views", []))
        for sec, props in lay.get("sidebar", {}).items():
            placed += [n.rstrip("~!") for n in props]
        for v in lay.get("views", []):
            if v not in rel_names:
                errors.append(f"layouts.{key}: view '{v}' is not a relation")
        for n in placed:
            if n not in names:
                errors.append(f"layouts.{key}: unknown property '{n}'")
        dupes = sorted({n for n in placed if placed.count(n) > 1})
        if dupes:
            errors.append(f"layouts.{key}: placed more than once {dupes}")
        missing = sorted(names - set(placed))
        if missing:
            errors.append(f"layouts.{key}: not placed {missing}")
        if len(lay.get("pinned", [])) > 5:
            errors.append(f"layouts.{key}: more than 5 pinned properties")
    return errors


def layout_json(key: str) -> dict:
    """Render one layout to the update-data-source `page_layout` payload."""
    lay = load_layouts()[key]
    main = [{"type": "title", "pinnedProperties": lay.get("pinned", [])}]
    main += [{"type": "views", "relation": r} for r in lay.get("views", [])]
    main += [{"type": "editor"}, {"type": "discussions"}]
    sections = [{"name": n, "properties": [_layout_entry(p) for p in props]}
                for n, props in lay["sidebar"].items()]
    # Notion keeps relations shown as views in the property group too; hide
    # them there so each relation appears once on the page.
    sections[-1]["properties"] += [{"property": r, "visibility": "hide"}
                                   for r in lay.get("views", [])]
    return {"main": main, "sidebar": [{"type": "properties", "sections": sections}]}


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "validate"
    schema, views = load()
    errors = validate(schema, views)
    if errors:
        print("Schema errors:\n  " + "\n  ".join(errors))
        sys.exit(1)
    if cmd == "validate":
        n = len(yaml.safe_load(SEED_SERVICES.read_text())["offerings"]) if SEED_SERVICES.exists() else 0
        print(f"OK: {len(schema['databases'])} databases, views and {n} seed offerings valid")
    elif cmd == "render":
        (ROOT / "docs" / "02-data-model.md").write_text(render(schema, views))
        print("wrote docs/02-data-model.md")
    elif cmd == "ddl":
        (ROOT / "build").mkdir(exist_ok=True)
        (ROOT / "build" / "ddl-plan.md").write_text(ddl_plan(schema))
        print("wrote build/ddl-plan.md")
    elif cmd == "seed":
        import json
        out = ROOT / "build" / "seed"; out.mkdir(parents=True, exist_ok=True)
        (out / "services.json").write_text(json.dumps(seed_payload(schema), indent=2, ensure_ascii=False))
        print("wrote build/seed/services.json")
    elif cmd == "layout":
        import json
        print(json.dumps(layout_json(sys.argv[2]), separators=(",", ":")))
    else:
        sys.exit(f"unknown command {cmd}")


if __name__ == "__main__":
    main()
