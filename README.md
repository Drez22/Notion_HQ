# Drezdan Analytics OS — Notion Architecture

Version-controlled design for the Drezdan Analytics company operating system in Notion.

**Status: APPROVED v0.4. Implementation in progress (see `docs/05-implementation-plan.md` and `registry/notion_ids.json`).**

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
| `docs/08-service-taxonomy.md` | Service lines vs offerings vs industries vs engagement models; productization model |
| `docs/09-context-ingestion-spec.md` | Seed file format, required properties, accepted values, upsert keys, relationship resolution (generated) |
| `schema/databases.yaml` | **Source of truth** for the data model |
| `schema/views.yaml` | View and area-page definitions (Notion view DSL) |
| `schema/seed/*.yaml` | Seed data: 20 service offerings (approved), canonical knowledge pages |
| `templates/service-offering.md` | Living service page structure (database template + seeded page bodies) |
| `scripts/schema_tool.py` | `validate` (schema, views, formulas, seed, templates, ingest rules) · `render` · `ddl` · `seed` · `knowledge` · `templates` · `ingest-spec` · `ingest-validate <dir>` · `handoff` (reference pack for context compilation → `build/handoff/`) |
| `tests/test_validation.py` | Proves the validation rules (incl. the maturity evidence gate) |
| `registry/notion_ids.json` | Logical key → Notion ID map (empty until build) |
| `build/ddl-plan.md` | Generated, ordered DDL for the build |

```bash
python3 scripts/schema_tool.py validate && python3 tests/test_validation.py && python3 scripts/schema_tool.py render && python3 scripts/schema_tool.py ddl
```

## Summary

- **13 master databases** in two layers. *Operational:* Organizations, People, Opportunities, Projects, Tasks, Meetings & Interactions, Agreements, Invoices, Content, Goals. *Knowledge/reference:* Knowledge Base, Service Offerings, Outcomes.
- **34 two-way relations** and 21 rollups, plus helper formulas so rollups count only real evidence.
- **Service model:** Service Lines, Service Offerings, Industries and Engagement Models are separate dimensions. Projects and opportunities can carry multiple service lines. 20 offerings, 5 flagships, and a 5-stage maturity framework (Emerging → Productized). Standardized/Productized is evidence-gated in both Notion and the validator (docs/08).
- **9 operating-area pages + Executive Dashboard** made only of linked views. Data lives once under `System`.
- **Uniform metadata:** Record ID, Owner, Confidentiality, Source, Freshness, Operating Area.
- **Restricted branch** for financial and contractual data, so permissions are enforced by placement.

## Decisions log

| # | Decision | Date |
|---|---|---|
| D1 | HQ lives in the **Drezdan Analytics** teamspace (formerly General) | 2026-12-08 |
| D2 | Notion plan: **Business** (property permissions, advanced search filters, private teamspaces available) | 2026-12-08 |
| D3 | **No accounting system.** Invoices in Notion is the receivables system of record. Expenses stay deferred (see 06) | 2026-12-08 |
| D4 | **Full build**, not the 8-database cut. v0.2 adds a 13th database, **Outcomes** (needed for the service model) | 2026-12-08 |
| D5 | Repo: `Drez22/notion_hq` | 2026-12-08 |
| D6 | Service lines, industries and engagement models adopted as given (docs/08) | 2026-12-08 |
| D8 | v0.4 refinements: billing cadence separated from pricing model; indicative duration spans + drivers; industry specializations (not restrictions); Commercial Availability vs Technical Capability vs Maturity; Training & Workshops and Data Products & SaaS are Emerging commercial offerings; 11-section living service pages | 2026-12-08 |
| D7 | 20 service offerings, 5 preliminary flagships, 5-stage maturity framework. Pricing models are multi-select, pricing left blank. No Standardized/Productized claims without evidence | 2026-12-08 |

## Remaining open items

1. Phase 4 assessment session: set Technical Capability and Current Maturity per offering.
2. Approve **Outcomes** as the 13th database (or fold it into Projects; see 06).
3. Recommended: adopt bookkeeping software for tax and expenses. Otherwise add an Expenses database in Phase 6.
