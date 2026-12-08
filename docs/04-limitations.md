# 04 — Notion MCP & REST API Limitations

| # | Limitation | Impact | Workaround |
|---|---|---|---|
| 1 | **No permission/sharing management** via MCP or the public REST API | Access controls can't be scripted | Enforce access by **placement** (Restricted branch, teamspace). Use a manual checklist in Phase 5. `Confidentiality` is a label for humans and agents, not an enforcement mechanism |
| 2 | **No teamspace creation** | Dedicated teamspace must be made by hand | Manual step in Phase 0, or start in General and `move_pages` later |
| 3 | **No automations, buttons, default/recurring templates** | e.g. "create Weekly Review every Monday" can't be scripted | Configure in the UI (Phase 5), or use a scheduled Claude task that creates the page via MCP |
| 4 | **Property-level permissions** can't be set via MCP (available in the UI on Business) | Must be configured by hand | Keep financial data in restricted databases. Use property access in the UI (Phase 5) for edge cases such as `Budget` on Projects |
| 5 | **No native upsert / external IDs**. `search` is keyword-based and can lag behind new content | Re-running a build risks duplicates | Use the local `registry/notion_ids.json` as the primary key map. Verify with `fetch`. Fall back to a title match scoped under HQ (`search page_url=HQ`) and `query_data_sources` for rows |
| 6 | **Unique-ID prefixes are workspace-unique** | Prefix collisions fail creation | All prefixes are namespaced `DA-*` |
| 7 | **Title property can't be created, dropped or retyped** via DDL | Renaming the title column is the only change allowed | Names are fixed in the schema (`Name` / `Title` / `Invoice Number`) |
| 8 | **Dependency order**: relations need both data sources, rollups need relations and target formulas | Single-shot creation fails | Level-ordered build: tables → relations → one step per dependency level (`build/ddl-plan.md`, computed by `build_levels`). **Spike-confirmed:** a formula can't read a formula created in the same call, and a failed call applies nothing |
| 9 | **Relation "limit to 1 page"** isn't exposed in the DDL | Singular relations (Organization, Project) could hold many pages | Convention plus a page-layout hint. Set the limit in the UI if needed (verify in spike) |
| 10 | **Rollups can't filter** (e.g. "sum only paid invoices") | Naive rollups mislead | Helper formulas on the child (`Paid Amount`, `Open Value`, `Is Active`, `Is Done`) and rollups over them |
| 11 | **Formulas cannot be unit-tested offline** | Syntax errors only surface on apply; formula values aren't readable via MCP | **Resolved in spike:** representative formulas applied and verified through row filters (`docs/spike-results.md`) |
| 12 | **MCP runs inside an AI client (OAuth)**, not as a standalone CLI | Scripts in the repo can't call MCP directly | Repo holds the *declarative spec + generated plan*. An agent session executes it through MCP. A REST executor is optional |
| 13 | **REST API** (integration token) | Good for records and schemas (data sources API, ~3 req/s rate limit). View/dashboard creation and some property types (historically `status` options) are limited or unsupported; verify against the current API version | Use REST only for bulk record sync later. Keep views on MCP. The token goes in an environment secret, **never in the repo** |
| 14 | **Search filters** (title-only, last-edited, sort) need **Business** | ✅ On Business, so available | Still prefer structured DB queries for precision |
| 15 | **Ephemeral cloud container** (this session) | The local repo disappears when the session ends | Push the repo to GitHub before implementation (Phase 0) |
| 16 | **Plan-tier dependencies** | Resolved: **Business** | — |
| 17 | **Rollup of a rollup / of a relation** (`Service Offerings.Attributed Revenue` ← `Projects.Collected`; `Outcomes.Client` ← `Project.Organization`) | **Spike-confirmed:** rollup of a rollup fails (`cannot_rollup_a_rollup`); rollup of a relation works | `Projects.Collected Value` formula copies the rollup; `Attributed Revenue` rolls that up. Validator now rejects any rollup of a rollup |
| 18 | **View filters on formula properties are silently dropped** by the view DSL | Views appear to filter but show every row | Filter on the formula's inputs (e.g. `Due Date` + `Status` instead of `Is Overdue`). The validator rejects formula filters |
| 19 | **Dashboards hold at most 12 widgets** | Extra widgets are rejected | Put further views on the dashboard page as linked views. The validator caps widgets at 12 |
| 20 | **No date-granularity option** in the view DSL | Date-grouped charts group by day | Set "group by Month" in the UI (Phase 5 checklist) |
| 21 | **Unique-ID counters never reset** | Test records leave gaps (first real org is `DA-ORG-3`) | Harmless; IDs stay unique |

## Data-protection guardrails (enforced by convention + review)

- No credentials, API keys, passwords or tokens anywhere in Notion or the repo. Tools are documented with a link to the password manager entry, never the secret.
- Client data stays in the client's systems. Notion holds metadata, summaries and links. `Data Handling Notes` on Organizations records NDA constraints.
- Anything naming a client in public content requires `Client Approved = ✔`.
- Agent-written pages are tagged `Source = Agent-Generated` and start as `Draft` until a human publishes them.
