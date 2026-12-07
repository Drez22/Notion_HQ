# Drezdan Analytics OS — Notion Architecture

Version-controlled design for the Drezdan Analytics company operating system in Notion.

**Status: PROPOSED v0.1. Awaiting review. Nothing has been created in Notion yet.**

## Contents

| Path | What |
|---|---|
| `docs/00-mcp-capabilities.md` | What the Notion MCP can and can't do (inspected live) |
| `docs/01-workspace-hierarchy.md` | Page tree and area-to-data mapping |
| `docs/02-data-model.md` | All databases, properties, relations, rollups (**generated**) |
| `docs/03-templates-and-views.md` | Templates, seed pages, views, dashboard |
| `docs/04-limitations.md` | MCP/REST limitations and workarounds |
| `docs/05-implementation-plan.md` | Phased plan + idempotency model |
| `docs/06-simplification-review.md` | What we simplified and what else could be cut |
| `docs/07-conventions-and-governance.md` | Naming, metadata, confidentiality, access, agent contract |
| `schema/databases.yaml` | **Source of truth** for the data model |
| `schema/views.yaml` | View and area-page definitions (Notion view DSL) |
| `scripts/schema_tool.py` | `validate` · `render` · `ddl` |
| `registry/notion_ids.json` | Logical key → Notion ID map (empty until build) |
| `build/ddl-plan.md` | Generated, ordered DDL for the build |

```bash
python3 scripts/schema_tool.py validate && python3 scripts/schema_tool.py render && python3 scripts/schema_tool.py ddl
```

## Summary

- **12 master databases** in two layers. *Operational:* Organizations, People, Opportunities, Projects, Tasks, Meetings & Interactions, Agreements, Invoices, Content, Goals. *Knowledge/reference:* Knowledge Base, Services.
- **32 two-way relations**, 11 rollups, plus helper formulas so rollups stay accurate.
- **9 operating-area pages + Executive Dashboard** made only of linked views. Data lives once under `System`.
- **Uniform metadata:** Record ID, Owner, Confidentiality, Source, Freshness, Operating Area.
- **Restricted branch** for financial and contractual data, so permissions are enforced by placement.

## Open questions for you

1. **HQ location:** create a dedicated "Drezdan Analytics" teamspace (manual, recommended) or use General?
2. **Notion plan tier?** (Free / Plus / Business / Enterprise) It affects permissions and search.
3. **Accounting system?** If QuickBooks/Xero holds invoices, should we start with Agreements only (06 §3)?
4. **Full build (12 DBs) or the MVP cut (8 DBs first)?**
5. **GitHub repo** to push this to? The cloud session is ephemeral.
6. Your actual **service lines** and **industries**, to replace the placeholder select options.
