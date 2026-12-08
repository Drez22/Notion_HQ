# 05 — Phased Implementation Plan

Each phase ends with a review gate. Nothing is created in Notion until you approve Phase 0.

## Idempotency model (applies to every phase)

1. **Spec**: `schema/*.yaml` is the source of truth.
2. **Registry**: `registry/notion_ids.json` maps a logical key (e.g. `db.organizations`, `page.delivery`, `view.tasks.my-tasks`) to its Notion ID and the schema version applied.
3. **Reconcile, don't create**: for each object, (a) if it's in the registry and `fetch` succeeds, *update in place*; (b) else search under HQ by exact title and adopt the match; (c) else create it and record the ID.
4. **Schema diffs**: fetch the live data source, diff against the YAML, and emit only `ADD COLUMN` / `ALTER COLUMN`. **Never auto-`DROP`.** Drops are listed for manual approval.
5. **Records** (seed data, templates): match on title within the data source (`query_data_sources`) before creating.
6. Every run writes a dated log to `build/runs/` and commits the registry.

## Phase 0 — Decisions & foundations (you + me, ~30 min)

- [x] Review this proposal and answer the open questions (README).
- [x] Confirm the Notion plan tier: **Business**.
- [x] Choose the HQ location: **Drezdan Analytics** teamspace.
- [x] Approve the service model (v0.4). Outcomes database included per recommendation.
- [x] Approve the 20 service offerings and 5 flagships.
- [ ] Create the **Drezdan Analytics HQ** page (MCP or manual) and record its ID in the registry.
- [x] Push this repo to GitHub: `Drez22/notion_hq`.

## Phase 1 — Spike / validation (~1 session)

Create `HQ › _Sandbox` and test the risky parts on two throwaway databases:
status-with-groups DDL, every formula expression, rollup over formula, self-relations, `UNIQUE_ID PREFIX`, `"me"` filter, a multi-source dashboard, `as_template`, `page_layout`, **rollup-of-rollup** and **rollup of a relation property** (04 #17), and **multi-select grouping in charts** (Pipeline by Service Line), and the `ifs`-based `Evidence Maturity` / `Maturity Check` formulas reading rollups. Record the results in `docs/spike-results.md`, fix the schema, then delete the sandbox. **Done:** see `docs/spike-results.md`; sandbox moved to Trash 2026-12-08 after a dependency check (no production relation, script or registry entry used it).
**Gate:** all DDL constructs proven.

## Phase 2 — Core skeleton (~1 session)

1. Hierarchy pages: Start Here, 9 area pages, Knowledge Hub, System, System › Restricted, Schema & Conventions.
2. 13 databases in 6 ordered steps (`build/ddl-plan.md`): tables → 34 two-way relations → 4 dependency levels of formulas and rollups (one call per database per level). **Done 2026-12-08:** all 6 steps applied; IDs in `registry/notion_ids.json`.
3. Page layouts for all 13 databases from `schema/layouts.yaml` (pinned decision properties, relation views as hubs, computed "At a glance" sidebar, governance metadata last). **Done 2026-12-08.**
4. Re-run the whole phase once to **prove idempotency** (expect zero creates).

**Gate:** schema in Notion matches the YAML diff with no differences.

## Phase 3 — Views & dashboards

Database tabs, area-page linked views and the Executive Dashboard from `views.yaml`. Use the stacked-views fallback if needed. **Done 2026-12-08:** 12-widget dashboard + Goals linked view, 30 area-page views, nav callout on every area page; no extra database tabs (see 03).
**Gate:** you click through every area page.

**Functional validation — done 2026-12-08.** 40 synthetic records across 12 databases; 21 checks passed, 6 defects found and fixed (pipeline widgets, Billed Amount, Progress excluding Cancelled, formula filters). Records trashed. See `docs/validation-results.md`.

## Phase 4 — Templates & seed content

20 templates (03, `schema/templates.yaml`). Seed the 20 Service Offerings (`schema/seed/services.yaml`; upsert by Name). Then a **maturity assessment session** with you: set `Current Maturity` per offering, log past projects/assets where they exist, and check the *Maturity Gaps* view. Then seed canonical Knowledge pages (`schema/seed/knowledge.yaml`, starting with the Company Overview), and the Start Here / Agent Guide.

**Progress 2026-12-08:**
- [x] 20 templates created (incl. new Invoice template).
- [x] 20 approved Service Offerings seeded. `Current Maturity`, `Technical Capability` and `Starting Price` deliberately unset (Maturity Check = Not Assessed).
- [x] 8 canonical Knowledge pages: Company Overview Published; Agent Guide and InfoSec policy Draft with system rules only; 5 Draft stubs marked "awaiting context ingestion". *Pricing & Commercial Policy* deferred: Restricted pages live under System › Restricted.
- [x] Start Here links Company Overview, Agent Guide and InfoSec policy.
- [x] Context ingestion spec (docs/09) and validator (`schema_tool.py ingest-validate`).
- [x] Goals `Period` is text in `FY2026` / `2026-H1` / `2026-Q3` format for any year, with a `Period Start` date formula (empty = bad format). Validated live and at ingestion.
- [x] Sensitive ingestion files git-ignored (`ingest/*`, raw exports); test-enforced.
- [ ] Maturity assessment session with you.
- [ ] Populate Knowledge stubs and real records from the 2026 context files (docs/09).

**Gate:** you create one real client, one opportunity and one project end-to-end using the templates.

## Phase 5 — Access controls & manual configuration (checklist, done in the UI)

Restricted branch sharing, teamspace membership, "Collected by Month" charts grouped by Month (DSL can't set date granularity), default templates, recurring Weekly Review, automations (e.g. Opportunity → Won creates a Project), and sidebar favorites.

- **Access gate (mandatory, blocks every invitation):** run the second-account check in `docs/07` § Access gate. No team member, contractor, guest or new integration is given access until it passes and the result is recorded as a Decision Record. Tracked as a P1 task in Tasks.
- **Organization on invoices:** Notion can't make a relation required, so it is flagged instead. `Missing Organization` formula on every invoice, the *Invoices Missing Organization* view on Finance (empty = healthy), the Weekly Review template's Cash section, and the ingestion validator, which rejects invoice rows without an organization (docs/09).
- Invoice and Agreement templates pre-set `Confidentiality = Restricted`.
- After real data lands, glance at the Open Pipeline and Weighted Pipeline widget totals (not readable via MCP).

**Gate:** the access gate has passed and is recorded. Until then the workspace stays founder-only.

## Phase 6 — Migration & operating rhythm

Import existing clients, contacts and pipeline (CSV or MCP). Set up the weekly review routine and quarterly knowledge-freshness review. Optional: a scheduled agent that flags stale knowledge and overdue items. Add deferred databases only when triggered (06).

## Scripts to build in Phase 1–2

| Script | Purpose |
|---|---|
| `scripts/schema_tool.py` | ✅ exists: validate, render docs, emit DDL plan |
| `scripts/diff_live.py` | Compare a fetched schema JSON (saved by the agent) to the YAML and emit a minimal migration |
| `scripts/registry.py` | Read/write `registry/notion_ids.json` with schema version stamps |
| `runbooks/build.md` | Step-by-step agent runbook that executes the plan through MCP using the registry |
| (optional) `scripts/rest_sync.py` | REST executor for bulk record imports, reading the token from an env var |
