#!/usr/bin/env python3
"""Negative/positive tests for scripts/schema_tool.py validation rules.

Run: python3 tests/test_validation.py   (exit 1 on any failure)
"""
import copy
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import schema_tool as st  # noqa: E402

schema, views = st.load()
SEED = yaml.safe_load(st.SEED_SERVICES.read_text())
failures = 0


def seed_errors(mutate):
    seed = copy.deepcopy(SEED)
    mutate(seed)
    with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False) as f:
        yaml.safe_dump(seed, f)
    orig, st.SEED_SERVICES = st.SEED_SERVICES, Path(f.name)
    try:
        return st.validate_service_seed(schema)
    finally:
        st.SEED_SERVICES = orig
        Path(f.name).unlink()


def check(label, errors, expect=None):
    global failures
    ok = (not errors) if expect is None else any(expect in e for e in errors)
    failures += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {label}" + ("" if ok else f"  -> {errors}"))


def off(seed, name):
    return next(o for o in seed["offerings"] if o["name"] == name)


PIPE = "Data Pipeline & Systems Integration"
FLAG = "Modern Data Platform Implementation"

check("baseline schema, views and seed are valid", st.validate(schema, views))
check("Standardized without evidence is rejected",
      seed_errors(lambda s: off(s, PIPE).update(current_maturity="Standardized", target_maturity="Standardized")),
      "claims Standardized without evidence")
check("Productized without evidence is rejected",
      seed_errors(lambda s: off(s, PIPE).update(current_maturity="Productized", target_maturity="Productized")),
      "claims Productized without evidence")
check("Standardized WITH evidence is accepted",
      seed_errors(lambda s: off(s, PIPE).update(
          current_maturity="Standardized", target_maturity="Standardized",
          evidence={"delivered_projects": 3, "methodology_docs": 1,
                    "reusable_assets": 1, "documented_outcomes": 1})))
check("flagship must have Flagship priority",
      seed_errors(lambda s: off(s, FLAG).update(strategic_priority="Core")), "listed as flagship")
check("Flagship priority must be in flagships list",
      seed_errors(lambda s: off(s, PIPE).update(strategic_priority="Flagship")), "not listed in flagships")
check("flagship target must be >= Standardized",
      seed_errors(lambda s: off(s, FLAG).update(target_maturity="Repeatable")), "flagship target_maturity")
check("target below current is rejected",
      seed_errors(lambda s: off(s, PIPE).update(current_maturity="Repeatable", target_maturity="Custom")),
      "below current_maturity")
check("offering count enforced",
      seed_errors(lambda s: s["offerings"].pop()), "expected 20")
check("per-line count enforced",
      seed_errors(lambda s: off(s, PIPE).update(service_line="Analytics & Decision Science")), "expected 4")
check("duplicate names rejected (idempotency key)",
      seed_errors(lambda s: s["offerings"].append(copy.deepcopy(s["offerings"][0]))), "duplicate offering")
check("unknown option rejected",
      seed_errors(lambda s: off(s, PIPE).update(pricing_models=["Barter"])), "not in Pricing Models")
check("pricing must stay blank",
      seed_errors(lambda s: off(s, PIPE).update(starting_price=5000)), "pricing must stay blank")

check("indicative duration must be a contiguous span",
      seed_errors(lambda s: off(s, PIPE).update(indicative_duration=["1-2 Weeks", "3-6 Months"])),
      "contiguous span")
check("Retainer pricing requires a recurring billing cadence",
      seed_errors(lambda s: off(s, PIPE).update(pricing_models=["Retainer"], billing_cadences=["Milestone-Based"])),
      "recurring billing cadence")
check("emerging offerings must be commercially Emerging",
      seed_errors(lambda s: off(s, "Data Products & SaaS Development").update(commercial_availability="Available")),
      "emerging_offerings")
check("approved flagships are exactly the five",
      [] if set(SEED["flagships"]) == {
          "Fractional Data & AI Leadership", "Modern Data Platform Implementation",
          "Enterprise Data Governance & Context Layers",
          "Custom Business Applications & Decision Platforms",
          "Intelligent Workflow Automation"} else ["flagship set changed"])
check("projects and opportunities relate to services (many-to-many relation)",
      [] if all(any(r["target"] == "services" for r in schema["databases"][db]["relations"])
                for db in ("projects", "opportunities")) else ["missing relation"])

s2 = copy.deepcopy(schema)
next(p for p in s2["databases"]["services"]["properties"] if p["name"] == "Evidence Maturity").pop("after_rollups")
check("formula reading rollups must be after_rollups",
      [e for e in st.validate(s2, views) if "after_rollups" in e], "after_rollups")

s3 = copy.deepcopy(schema)
next(p for p in s3["databases"]["tasks"]["properties"] if p["name"] == "Is Done")["expression"] = 'prop("Nope")'
check("formula reference to unknown property rejected",
      st.validate(s3, views), "unknown property 'Nope'")

s4 = copy.deepcopy(schema)
next(r for r in s4["databases"]["services"]["rollups"] if r["name"] == "Attributed Revenue")["target_property"] = "Collected"
check("rollup of a rollup rejected", st.validate(s4, views), "roll up a formula copy")

lv = st.build_levels(schema)
check("formula copy builds after its rollup, service rollup after the copy",
      [] if lv[("projects", "Collected")] < lv[("projects", "Collected Value")] < lv[("services", "Attributed Revenue")]
      else [f"levels {lv}"])

# ── page layouts ──
L = st.load_layouts()
check("live layouts are valid", st.validate_layouts(schema, L))
L1 = copy.deepcopy(L); L1["projects"]["sidebar"]["Scope"].remove("Summary")
check("unplaced property rejected", st.validate_layouts(schema, L1), "not placed ['Summary']")
L2 = copy.deepcopy(L); L2["tasks"]["pinned"].append("Priority")
check("property placed twice rejected", st.validate_layouts(schema, L2), "placed more than once")
L3 = copy.deepcopy(L); L3["goals"]["views"].append("Metric")
check("view on a non-relation rejected", st.validate_layouts(schema, L3), "is not a relation")
lj = st.layout_json("organizations")
check("layout json hides view relations in last section",
      [] if {"property": "Projects", "visibility": "hide"} in lj["sidebar"][0]["sections"][-1]["properties"]
      and lj["main"][-1] == {"type": "discussions"} else ["bad layout json"])

# ── views ──
v1 = copy.deepcopy(views)
v1["area_pages"]["delivery"]["views"][0]["configure"] = 'FILTER "Is Done" = TRUE'
v1["area_pages"]["delivery"]["views"][0]["source"] = "tasks"
s5 = copy.deepcopy(schema)
next(r for r in s5["databases"]["services"]["rollups"] if r["name"] == "Attributed Revenue")["name"] = "Revenue Collected"
check("service revenue rollup must be named Attributed", st.validate(s5, views), "name it 'Attributed ...'")
check("invoices flag a missing Organization",
      [] if any(p["name"] == "Missing Organization" for p in st.own_props(schema, "invoices")) else ["missing"])
check("view filter on a formula rejected", st.validate(schema, v1), "filters on formula 'Is Done'")
v2 = copy.deepcopy(views)
w = v2["area_pages"]["executive-dashboard"]["widgets"]
w.append(copy.deepcopy(w[0]))
check("more than 12 dashboard widgets rejected", st.validate(schema, v2), "Notion allows 12")

# ── idempotent record creation ──
rows = [{"Name": "A"}, {"Name": "B"}, {"Name": "C"}]
p1 = st.plan_upsert(rows, {})
check("first run creates every row", [] if len(p1["create"]) == 3 else [p1])
after = {r["Name"]: [f"id-{r['Name']}"] for r in p1["create"]}
p2 = st.plan_upsert(rows, after)
check("re-run creates nothing (idempotent)",
      [] if not p2["create"] and len(p2["update"]) == 3 and not p2["conflict"] else [p2])
p3 = st.plan_upsert(rows, {"A": ["x", "y"]})
check("duplicate existing titles are a conflict, never written",
      [] if p3["conflict"][0]["key"] == "A" and all(r["Name"] != "A" for r in p3["create"]) else [p3])
p4 = st.plan_upsert(rows + [{"Name": "A"}], {})
check("duplicate input rows are a conflict", [] if len(p4["create"]) == 3 and p4["conflict"] else [p4])

# ── knowledge seed ──
kp = st.knowledge_payload("2026-12-08")
check("knowledge seed: only approved pages are Published",
      [] if [r["key"] for r in kp["rows"] if r["properties"]["Status"] == "Published"] == ["Company Overview"] else [kp["rows"]])
check("knowledge seed: Restricted pricing page is deferred, not put in the Knowledge Base",
      [] if [d["title"] for d in kp["deferred"]] == ["Pricing & Commercial Policy"] else [kp["deferred"]])
stubs = {p["title"] for p in yaml.safe_load(st.SEED_KNOWLEDGE.read_text())["pages"] if p.get("sections")}
check("knowledge seed: stubs without approved content say they await ingestion",
      [r["key"] for r in kp["rows"] if r["key"] in stubs
       and ("Awaiting context ingestion" not in r["content"] or r["properties"]["Status"] != "Draft")])

# ── context ingestion validator (docs/09) ──
cfg = st.load_ingest_config()
check("ingest config is valid", st.validate_ingest_config(schema, cfg))
org = {"Name": "Org A", "Relationship": ["Client"]}
inv = {"Invoice Number": "INV-1", "Organization": ["Org A"], "Amount": 1000, "Issue Date": "2026-03-01", "Status": "Sent"}
check("valid ingest files pass", st.ingest_validate(schema, {"organizations": [org], "invoices": [inv]}, cfg=cfg))
check("ingest: invoice without Organization rejected",
      st.ingest_validate(schema, {"invoices": [{k: v for k, v in inv.items() if k != "Organization"}]}, cfg=cfg),
      "missing required 'Organization'")
check("ingest: unknown option rejected",
      st.ingest_validate(schema, {"organizations": [{**org, "Relationship": ["Customer"]}]}, cfg=cfg),
      "invalid option(s) ['Customer']")
check("ingest: unresolved relation reported",
      st.ingest_validate(schema, {"invoices": [{**inv, "Organization": ["Nobody Inc"]}]}, cfg=cfg),
      "unresolved reference 'Nobody Inc'")
check("ingest: ambiguous relation reported",
      st.ingest_validate(schema, {"invoices": [inv]}, existing={"organizations": ["Org A", "Org A"]}, cfg=cfg),
      "ambiguous reference 'Org A'")
check("ingest: computed property rejected",
      st.ingest_validate(schema, {"invoices": [{**inv, "Organization": ["Org A"], "Billed Amount": 5}],
                                  "organizations": [org]}, cfg=cfg),
      "computed property can't be set")
check("ingest: Attributed Revenue can't be ingested (no allocation)",
      st.ingest_validate(schema, {"services": [{"Name": "Custom AI Agents & Assistants", "Attributed Revenue": 1}]}, cfg=cfg),
      "computed property can't be set")
check("ingest: duplicate upsert key is a conflict",
      st.ingest_validate(schema, {"organizations": [org, dict(org)]}, cfg=cfg), "duplicate upsert key")
check("ingest: placeholder values rejected",
      st.ingest_validate(schema, {"organizations": [{**org, "Location": "TBD"}]}, cfg=cfg), "placeholder 'TBD'")
check("ingest: credentials rejected",
      st.ingest_validate(schema, {"organizations": [{**org, "_body": "admin password: hunter2"}]}, cfg=cfg),
      "looks like a credential")
check("ingest: restricted records can't be downgraded",
      st.ingest_validate(schema, {"organizations": [org], "invoices": [{**inv, "Confidentiality": "Internal"}]}, cfg=cfg),
      "Confidentiality must be Restricted")
check("ingest: new service offerings rejected (closed catalog)",
      st.ingest_validate(schema, {"services": [{"Name": "Blockchain Consulting"}]}, cfg=cfg), "not an approved service offering")
check("ingest: client engagement project needs an Organization",
      st.ingest_validate(schema, {"projects": [{"Name": "P", "Project Type": "Client Engagement", "Status": "Active"}]}, cfg=cfg),
      "'Organization' required when")
check("ingest: bad date and currency-formatted number rejected",
      st.ingest_validate(schema, {"organizations": [org], "invoices": [{**inv, "Amount": "$1,000", "Issue Date": "03/01/2026"}]}, cfg=cfg),
      "number expected")
check("ingest: people properties can't be ingested",
      st.ingest_validate(schema, {"organizations": [{**org, "Owner": ["someone"]}]}, cfg=cfg), "people properties")
c2 = copy.deepcopy(cfg); c2["databases"]["invoices"]["required"].append("Billed Amount")
check("ingest config: computed property can't be required", st.validate_ingest_config(schema, c2), "is computed")

# ── Goals periods: any year, validated format ──
goal = {"Name": "G", "Level": "Annual Goal", "Status": "Not Started"}
check("goals: historical and future periods accepted without schema change",
      st.ingest_validate(schema, {"goals": [{**goal, "Name": f"G{i}", "Period": p}
                                            for i, p in enumerate(["FY2019", "2024-Q4", "2026-H1", "FY2035", "2031-Q1"])]}, cfg=cfg))
check("goals: malformed period rejected",
      st.ingest_validate(schema, {"goals": [{**goal, "Period": "Q3 2026"}]}, cfg=cfg), "doesn't match the required format")
check("goals: Period is free text, not a yearly option list",
      [] if next(p for p in st.own_props(schema, "goals") if p["name"] == "Period")["type"] == "rich_text" else ["select"])
check("goals: same name in different periods is not a duplicate",
      st.ingest_validate(schema, {"goals": [{**goal, "Period": "FY2025"}, {**goal, "Period": "FY2026"}]}, cfg=cfg))

# ── sensitive ingestion files stay out of Git ──
import subprocess
def ignored(path):
    return subprocess.run(["git", "check-ignore", "-q", path], cwd=ROOT).returncode == 0
leaks = [f for f in ["ingest/01-organizations.yaml", "ingest/07-invoices.yaml", "ingest/sub/contacts.yaml",
                     "exports/clients.csv", "private/notes.md", "data.xlsx", "build/live-titles.json"] if not ignored(f)]
check("sensitive ingestion paths are git-ignored", leaks)
check("ingest/README.md stays versioned", ["ignored"] if ignored("ingest/README.md") else [])
tracked = subprocess.run(["git", "ls-files", "ingest"], cwd=ROOT, capture_output=True, text=True).stdout.split()
check("no ingestion data file is tracked", [f for f in tracked if f != "ingest/README.md"])

# ── handoff pack ──
mc = st.maturity_criteria(schema)
check("maturity criteria include every gate and the exact formulas",
      [x for x in ["Productized", "Standardized", "Evidence Maturity", "Maturity Check", "Is Delivered"] if x not in mc])

sys.exit(1 if failures else 0)
