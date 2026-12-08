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
TEMPLATES = ROOT / "schema" / "templates.yaml"
SEED_KNOWLEDGE = ROOT / "schema" / "seed" / "knowledge.yaml"
INGEST = ROOT / "schema" / "ingest.yaml"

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
    # Service-level money rollups are attribution, not allocation: a project
    # delivering several offerings counts in full under each. Name them
    # "Attributed ..." so nobody sums them across offerings.
    for ru in dbs.get("services", {}).get("rollups", []):
        if re.search(r"Revenue|Pipeline|Collected|Invoiced", ru["name"]) and not ru["name"].startswith("Attributed "):
            errors.append(f"services.{ru['name']}: service revenue is attribution; name it 'Attributed ...'")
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
    errors += validate_templates(schema)
    errors += validate_knowledge_seed(schema)
    errors += validate_ingest_config(schema)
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


def title_prop(schema, key) -> str:
    return next(p["name"] for p in own_props(schema, key) if p["type"] == "title")


def prop_options(prop) -> set:
    return {o["name"] if isinstance(o, dict) else o for o in prop.get("options", [])}


def check_values(schema, key, values: dict, where: str) -> list[str]:
    """Property names exist and select/multi-select/status values are valid options."""
    errors = []
    props = {p["name"]: p for p in own_props(schema, key)}
    for name, val in values.items():
        p = props.get(name)
        if not p:
            errors.append(f"{where}: unknown property '{name}' on {key}")
            continue
        t = p["type"]
        vals = val if isinstance(val, list) else [val]
        if t in ("select", "status") and isinstance(val, list):
            errors.append(f"{where}.{name}: single value expected")
        if t == "multi_select" and not isinstance(val, list):
            errors.append(f"{where}.{name}: list expected")
        if t in ("select", "multi_select", "status"):
            bad = [v for v in vals if v not in prop_options(p)]
            if bad:
                errors.append(f"{where}.{name}: invalid option(s) {bad}")
        if t in ("formula", "rollup", "created_time", "last_edited_time", "unique_id"):
            errors.append(f"{where}.{name}: computed property can't be set")
    return errors


KNOWLEDGE_SEED_FIELDS = {"knowledge_type": "Knowledge Type", "operating_area": "Operating Area",
                         "review_cycle": "Review Cycle", "confidentiality": "Confidentiality",
                         "summary": "Summary"}
AWAITING = ('<callout icon="⏳" color="gray_bg">**Awaiting context ingestion — no content yet.** '
            'This page has no approved content. Do not treat it as authoritative and do not fill it '
            'by inference; it is populated from structured seed files (docs/09).</callout>')


def knowledge_body(p: dict) -> str:
    if "body" in p:
        return p["body"]
    note = f"\n{p['note']}" if p.get("note") else ""
    return AWAITING + note + "\n" + "\n".join(
        f"## {h}\n<span color=\"gray\">Awaiting context ingestion.</span>" for h in p["sections"])


def knowledge_payload(today: str) -> dict:
    """Canonical Knowledge pages. Upsert key = Title. Pages with approved
    content (summary + body, no sections) are Published; the rest are Draft
    stubs. Deferred pages (Restricted placement) are listed, not created."""
    rows, deferred = [], []
    for p in yaml.safe_load(SEED_KNOWLEDGE.read_text())["pages"]:
        if p.get("defer"):
            deferred.append({"title": p["title"], "reason": p["defer"]})
            continue
        props = {"Title": p["title"], "Is Canonical": "__YES__" if p.get("is_canonical") else "__NO__",
                 "Source": "Manual"}
        props.update({prop: p[k] for k, prop in KNOWLEDGE_SEED_FIELDS.items() if p.get(k)})
        approved = bool(p.get("summary")) and "sections" not in p and "body" in p
        props["Status"] = "Published" if approved else "Draft"
        if approved:
            props["date:Last Reviewed:start"] = today
        rows.append({"key": p["title"], "properties": props, "content": knowledge_body(p)})
    return {"data_source": "knowledge", "upsert_key": "Title", "rows": rows, "deferred": deferred}


def validate_knowledge_seed(schema) -> list[str]:
    if not SEED_KNOWLEDGE.exists():
        return []
    errors, seen = [], set()
    for p in yaml.safe_load(SEED_KNOWLEDGE.read_text())["pages"]:
        where = f"seed.knowledge.{p.get('title')}"
        if p["title"] in seen:
            errors.append(f"{where}: duplicate title (breaks upsert)")
        seen.add(p["title"])
        if p.get("confidentiality") == "Restricted" and not p.get("defer"):
            errors.append(f"{where}: Restricted pages belong under System › Restricted, not the Knowledge Base")
        if not p.get("defer") and not ("body" in p or p.get("sections")):
            errors.append(f"{where}: needs a body or section headings")
        vals = {prop: p[k] for k, prop in KNOWLEDGE_SEED_FIELDS.items() if p.get(k)}
        errors += check_values(schema, "knowledge", vals, where)
    return errors


# ───────────────────────────── Context ingestion (docs/09) ─────────────────
COMPUTED = {"formula", "rollup", "unique_id", "created_time", "last_edited_time"}
SECRET_RE = re.compile(r"(?i)(password\s*[:=]|passwd|api[_ -]?key\s*[:=]|secret\s*[:=]|token\s*[:=]|"
                       r"\bsk-[A-Za-z0-9]{16,}|\bghp_[A-Za-z0-9]{20,}|\bAKIA[0-9A-Z]{16}\b|-----BEGIN [A-Z ]*PRIVATE KEY)")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def load_ingest_config() -> dict:
    return yaml.safe_load(INGEST.read_text())


def ingest_props(schema, key) -> dict:
    """name -> (type, prop-or-relation-target) for everything on a database."""
    out = {p["name"]: (p["type"], p) for p in own_props(schema, key)}
    for name, target, _, _ in relation_props(schema)[key]:
        out[name] = ("relation", target)
    for ru in schema["databases"][key].get("rollups", []):
        out[ru["name"]] = ("rollup", ru)
    return out


def record_key(rec: dict, key_props: list[str]) -> tuple:
    return tuple(tuple(v) if isinstance(v := rec.get(k), list) else v for k in key_props)


def _empty(v) -> bool:
    return v is None or v == "" or v == []


def ingest_validate(schema, files: dict[str, list[dict]], existing: dict[str, list[str]] | None = None,
                    cfg: dict | None = None) -> list[str]:
    """Validate ingestion files before anything is written to Notion.

    files:    {db_key: [record, ...]}  (records are {property: value}, plus optional `_body`)
    existing: {db_key: [title, ...]}   titles already in Notion, for relation resolution
    """
    import datetime
    cfg = cfg or load_ingest_config()
    existing = existing or {}
    approved_services = {o["name"] for o in yaml.safe_load(SEED_SERVICES.read_text())["offerings"]}
    errors = []
    # Titles available for relation resolution: ingest records + existing rows.
    titles: dict[str, list[str]] = {k: list(existing.get(k, [])) for k in schema["databases"]}
    titles["services"] = sorted(set(titles["services"]) | approved_services)
    for db, recs in files.items():
        if db in schema["databases"]:
            t = title_prop(schema, db)
            titles[db] += [r[t] for r in recs if isinstance(r.get(t), str)]
    placeholders = {str(x).lower() for x in cfg["placeholder_values"]}

    for db, recs in files.items():
        if db not in schema["databases"] or db not in cfg["databases"]:
            errors.append(f"ingest: unknown database '{db}'")
            continue
        rules, props = cfg["databases"][db], ingest_props(schema, db)
        seen = {}
        for i, rec in enumerate(recs):
            where = f"{db}[{i}] {rec.get(title_prop(schema, db), '?')!s}"
            for name, val in rec.items():
                if name == "_body":
                    if isinstance(val, str) and SECRET_RE.search(val):
                        errors.append(f"{where}._body: looks like a credential; never store secrets")
                    continue
                if name not in props:
                    errors.append(f"{where}: unknown property '{name}'")
                    continue
                t, meta = props[name]
                if t in COMPUTED:
                    errors.append(f"{where}.{name}: computed property can't be set")
                    continue
                if t == "people":
                    errors.append(f"{where}.{name}: people properties are set in Notion, not by ingestion")
                    continue
                if _empty(val):
                    errors.append(f"{where}.{name}: empty value; leave the field out when unknown")
                    continue
                for v in (val if isinstance(val, list) else [val]):
                    if isinstance(v, str) and v.strip().lower() in placeholders:
                        errors.append(f"{where}.{name}: placeholder '{v}'; leave the field out when unknown")
                    if isinstance(v, str) and SECRET_RE.search(v):
                        errors.append(f"{where}.{name}: looks like a credential; never store secrets")
                if t in ("select", "status"):
                    if isinstance(val, list):
                        errors.append(f"{where}.{name}: single value expected")
                    elif val not in prop_options(meta):
                        errors.append(f"{where}.{name}: invalid option '{val}'")
                elif t == "multi_select":
                    if not isinstance(val, list):
                        errors.append(f"{where}.{name}: list expected")
                    else:
                        bad = [v for v in val if v not in prop_options(meta)]
                        if bad:
                            errors.append(f"{where}.{name}: invalid option(s) {bad}")
                elif t == "number" and (isinstance(val, bool) or not isinstance(val, (int, float))):
                    errors.append(f"{where}.{name}: number expected (no currency symbols or commas)")
                elif t == "checkbox" and not isinstance(val, bool):
                    errors.append(f"{where}.{name}: true/false expected")
                elif t == "date" and not (isinstance(val, datetime.date) or (isinstance(val, str) and DATE_RE.match(val))):
                    errors.append(f"{where}.{name}: date must be YYYY-MM-DD")
                elif t == "url" and not (isinstance(val, str) and val.startswith(("http://", "https://"))):
                    errors.append(f"{where}.{name}: URL must start with http(s)://")
                elif t == "email" and not (isinstance(val, str) and "@" in val):
                    errors.append(f"{where}.{name}: invalid email")
                elif t in ("title", "rich_text", "phone_number") and not isinstance(val, str):
                    errors.append(f"{where}.{name}: text expected")
                elif t == "relation":
                    if not isinstance(val, list) or not all(isinstance(v, str) for v in val):
                        errors.append(f"{where}.{name}: list of record titles expected")
                        continue
                    for ref in val:
                        n = titles[meta].count(ref)
                        if n == 0:
                            errors.append(f"{where}.{name}: unresolved reference '{ref}' in {meta}")
                        elif n > 1:
                            errors.append(f"{where}.{name}: ambiguous reference '{ref}' ({n} records in {meta})")
            for name in rules["required"]:
                if _empty(rec.get(name)):
                    errors.append(f"{where}: missing required '{name}'")
            for cond in rules.get("required_when", []):
                if all(rec.get(k) == v for k, v in cond["if"].items()):
                    for name in cond["then"]:
                        if _empty(rec.get(name)) or rec.get(name) is False:
                            errors.append(f"{where}: '{name}' required when {cond['if']}")
            for name, pat in rules.get("patterns", {}).items():
                v = rec.get(name)
                if isinstance(v, str) and not re.fullmatch(pat, v):
                    errors.append(f"{where}.{name}: '{v}' doesn't match the required format {pat}")
            if rules.get("restricted") and rec.get("Confidentiality", "Restricted") != "Restricted":
                errors.append(f"{where}: {db} records are Restricted; Confidentiality must be Restricted")
            if rules.get("closed_set") and rec.get("Name") not in approved_services:
                errors.append(f"{where}: not an approved service offering; the catalog is closed")
            k = record_key(rec, rules["upsert_key"])
            if k in seen:
                errors.append(f"{where}: duplicate upsert key {k} (also record {seen[k]})")
            seen.setdefault(k, i)
    return errors


def validate_ingest_config(schema, cfg=None) -> list[str]:
    if cfg is None and not INGEST.exists():
        return []
    cfg = cfg or load_ingest_config()
    errors = []
    missing = set(schema["databases"]) - set(cfg["databases"])
    if missing:
        errors.append(f"ingest.yaml: no rules for {sorted(missing)}")
    for db, rules in cfg["databases"].items():
        if db not in schema["databases"]:
            errors.append(f"ingest.{db}: unknown database")
            continue
        props = ingest_props(schema, db)
        names = set(rules["upsert_key"]) | set(rules["required"])
        names |= {k for c in rules.get("required_when", []) for k in [*c["if"], *c["then"]]}
        names |= set(rules.get("patterns", {}))
        for n, pat in rules.get("patterns", {}).items():
            try:
                re.compile(pat)
            except re.error as e:
                errors.append(f"ingest.{db}.{n}: bad pattern ({e})")
        for n in sorted(names):
            if n not in props:
                errors.append(f"ingest.{db}: unknown property '{n}'")
            elif props[n][0] in COMPUTED:
                errors.append(f"ingest.{db}: '{n}' is computed and can't be required")
        if title_prop(schema, db) not in rules["upsert_key"]:
            errors.append(f"ingest.{db}: upsert key must include the title")
    return errors


def load_ingest_dir(path: Path) -> dict[str, list[dict]]:
    files: dict[str, list[dict]] = {}
    for f in sorted(path.glob("*.y*ml")):
        doc = yaml.safe_load(f.read_text()) or {}
        files.setdefault(doc.get("database", f"?{f.name}"), []).extend(doc.get("records", []))
    return files


def render_ingest_spec(schema) -> str:
    cfg = load_ingest_config()
    rels = relation_props(schema)
    head = (ROOT / "templates" / "ingest-spec-intro.md").read_text()
    out = [head.rstrip(), "", "## Per-database reference", "",
           "Generated from `schema/databases.yaml` and `schema/ingest.yaml`. "
           "**R** = required. Computed and people properties are not listed: they can't be ingested.", ""]
    for db, rules in sorted(cfg["databases"].items(), key=lambda kv: kv[1]["order"]):
        d = schema["databases"][db]
        out += [f"### {rules['order']}. {d['title']} — `database: {db}`", ""]
        out.append(f"**Upsert key:** {' + '.join(f'`{k}`' for k in rules['upsert_key'])}  ")
        flags = []
        if rules.get("restricted"):
            flags.append("Restricted: `Confidentiality` is forced to Restricted")
        if rules.get("closed_set"):
            flags.append("closed set: updates the 20 approved offerings only")
        for c in rules.get("required_when", []):
            cond = ", ".join(f"`{k}` = {v}" for k, v in c["if"].items())
            flags.append(f"when {cond}: {', '.join(f'`{x}`' for x in c['then'])} required")
        if flags:
            out.append("**Rules:** " + "; ".join(flags) + "  ")
        if rules.get("note"):
            out.append(f"**Note:** {rules['note']}  ")
        out += ["", "| Property | Type | R | Accepted values |", "|---|---|---|---|"]
        for p in own_props(schema, db):
            if p["type"] in COMPUTED or p["type"] == "people":
                continue
            t = {"rich_text": "text", "multi_select": "list", "phone_number": "text"}.get(p["type"], p["type"])
            if p["type"] in ("select", "status", "multi_select"):
                vals = " · ".join(o["name"] if isinstance(o, dict) else o for o in p.get("options", []))
            else:
                vals = {"date": "YYYY-MM-DD", "number": "plain number", "checkbox": "true / false",
                        "url": "https://…", "email": "name@domain"}.get(p["type"], "")
            if p["name"] in rules.get("patterns", {}):
                vals = "format `" + rules["patterns"][p["name"]].replace("|", "\\|") + "`"
            req = "R" if p["name"] in rules["required"] else ""
            out.append(f"| {p['name']} | {t} | {req} | {vals} |")
        for name, target, _, _ in rels[db]:
            req = "R" if name in rules["required"] else ""
            out.append(f"| {name} | relation | {req} | titles in `{target}` |")
        out.append("")
    return "\n".join(out) + "\n"


# ───────────────────────────── Handoff pack for context compilation ─────────
HANDOFF_FILES = [
    ("01-context-ingestion-spec.md", "docs/09-context-ingestion-spec.md"),
    ("02-database-schema.yaml", "schema/databases.yaml"),
    ("03-data-model-reference.md", "docs/02-data-model.md"),
    ("04-ingest-rules.yaml", "schema/ingest.yaml"),
    ("05-approved-service-offerings.yaml", "schema/seed/services.yaml"),
    ("06-governance-and-conventions.md", "docs/07-conventions-and-governance.md"),
    ("08-service-model-and-taxonomy.md", "docs/08-service-taxonomy.md"),
]


def _section(md: str, heading: str) -> str:
    m = re.search(rf"^## {re.escape(heading)}\n.*?(?=^## |\Z)", md, re.S | re.M)
    if not m:
        raise ValueError(f"section '{heading}' not found")
    return m.group(0).rstrip() + "\n"


def maturity_criteria(schema) -> str:
    """Maturity evidence criteria, extracted from docs/08 and the live formulas."""
    d08 = (ROOT / "docs" / "08-service-taxonomy.md").read_text()
    formulas = []
    for key, names in {"services": ["Evidence Maturity", "Maturity Check"],
                       "projects": ["Is Delivered"], "knowledge": ["Is Methodology", "Is Reusable Asset"],
                       "content": ["Is Case Study"]}.items():
        for p in own_props(schema, key):
            if p["name"] in names:
                formulas.append(f"**{schema['databases'][key]['title']}.{p['name']}**\n\n```\n{p['expression']}\n```\n")
    return "\n".join([
        "# Maturity Evidence Criteria",
        "",
        "Extracted from `docs/08-service-taxonomy.md` and `schema/databases.yaml`. "
        "Use this to decide what evidence to compile for each service offering. "
        "Maturity is claimed by the founder and checked against linked records; "
        "Standardized and Productized can't be claimed without the evidence.",
        "",
        _section(d08, "Maturity framework").replace("## Maturity framework", "## Stages and evidence gates"),
        _section(d08, "Outcomes database"),
        "## What to compile per offering",
        "",
        "- Completed client engagements that delivered it (Projects, `Status` = Completed, linked to the offering).",
        "- Published Methodology / Playbook and Reusable Asset pages (Knowledge, linked to the offering).",
        "- Documented business outcomes (Outcomes, linked to the project and the offering), with evidence level and consent.",
        "- Client-approved case studies (Content, `Client Approved` = true, published).",
        "- `Indicative Deliverables` and, for Productized, `Starting Price` on the offering.",
        "- Only real records. Missing evidence stays missing: the offering shows `Unverified` or `Blocked`, which is the correct signal.",
        "",
        "## Formulas (exact)",
        "",
        *formulas,
    ])


def write_handoff(out: Path) -> list[Path]:
    import shutil, zipfile
    schema, _ = load()
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for name, src in HANDOFF_FILES:
        shutil.copyfile(ROOT / src, out / name)
        written.append(out / name)
    (out / "07-maturity-evidence-criteria.md").write_text(maturity_criteria(schema))
    written.append(out / "07-maturity-evidence-criteria.md")
    (out / "00-README.md").write_text((ROOT / "templates" / "handoff-readme.md").read_text())
    written.insert(0, out / "00-README.md")
    zpath = out / "drezdan-context-ingestion-pack.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in written:
            z.write(f, f.name)
    return written + [zpath]


def load_templates() -> list[dict]:
    return yaml.safe_load(TEMPLATES.read_text())["templates"] if TEMPLATES.exists() else []


def template_body(t: dict) -> str:
    if "body_file" in t:
        return render_service_page(None) if t["body_file"].endswith("service-offering.md") \
            else (ROOT / t["body_file"]).read_text()
    return t["body"]


def validate_templates(schema, templates=None) -> list[str]:
    templates = load_templates() if templates is None else templates
    errors, seen = [], set()
    for t in templates:
        where = f"templates.{t.get('db')}.{t.get('name')}"
        if t.get("db") not in schema["databases"]:
            errors.append(f"{where}: unknown database")
            continue
        if (t["db"], t["name"]) in seen:
            errors.append(f"{where}: duplicate template (breaks idempotent upsert)")
        seen.add((t["db"], t["name"]))
        if ("body" in t) == ("body_file" in t):
            errors.append(f"{where}: needs exactly one of body / body_file")
        elif "body_file" in t and not (ROOT / t["body_file"]).exists():
            errors.append(f"{where}: missing {t['body_file']}")
        errors += check_values(schema, t["db"], t.get("properties", {}), where)
    return errors


def template_payloads(schema) -> dict:
    """create_pages payloads grouped by database; upsert key = (db, name)."""
    out = {}
    for t in load_templates():
        props = {title_prop(schema, t["db"]): t["name"]}
        props.update(t.get("properties", {}))
        out.setdefault(t["db"], []).append(
            {"as_template": True, "properties": props, "content": template_body(t)})
    return out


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
    elif cmd == "knowledge":
        import json, datetime
        out = ROOT / "build" / "seed"; out.mkdir(parents=True, exist_ok=True)
        today = sys.argv[2] if len(sys.argv) > 2 else datetime.date.today().isoformat()
        (out / "knowledge.json").write_text(json.dumps(knowledge_payload(today), indent=2, ensure_ascii=False))
        print("wrote build/seed/knowledge.json")
    elif cmd == "ingest-spec":
        (ROOT / "docs" / "09-context-ingestion-spec.md").write_text(render_ingest_spec(schema))
        print("wrote docs/09-context-ingestion-spec.md")
    elif cmd == "ingest-validate":
        import json
        path = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "ingest"
        existing = json.loads(Path(sys.argv[3]).read_text()) if len(sys.argv) > 3 else None
        files = load_ingest_dir(path)
        errs = ingest_validate(schema, files, existing)
        n = sum(len(v) for v in files.values())
        if errs:
            print(f"{len(errs)} problem(s) in {n} records:\n  " + "\n  ".join(errs))
            sys.exit(1)
        print(f"OK: {n} records in {len(files)} databases ready to load")
    elif cmd == "handoff":
        for f in write_handoff(ROOT / "build" / "handoff"):
            print("wrote", f.relative_to(ROOT))
    elif cmd == "templates":
        import json
        print(json.dumps(template_payloads(schema), ensure_ascii=False))
    elif cmd == "layout":
        import json
        print(json.dumps(layout_json(sys.argv[2]), separators=(",", ":")))
    else:
        sys.exit(f"unknown command {cmd}")


if __name__ == "__main__":
    main()
