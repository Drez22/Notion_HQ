# Phase 1 Spike Results

Run on 2026-12-08 in a sandbox page under Drezdan Analytics HQ: two test databases (Spike Orgs, Spike Projects) and test rows. The sandbox was moved to Trash on 2026-12-08 (restorable from Notion Trash). MCP doesn't return formula values, so each formula was checked by filtering rows on its expected value.

| # | Capability | Result | Schema impact |
|---|---|---|---|
| 1 | `STATUS(...)` with groups | ✅ | none |
| 2 | `UNIQUE_ID PREFIX 'DA-…'` | ✅ | none |
| 3 | Two-way relations (`DUAL`), self-relations | ✅ | none |
| 4 | Formulas: `if`, `ifs`, `dateAdd`, comparisons | ✅ verified by filters (Evidence Stage = "Custom", Freshness = "Stale", Industry Focus = "Primary", Is Overdue, Weighted = 125) | none |
| 5 | Formula reading a formula **created in the same call** | ❌ rejected, and the whole call fails (all-or-nothing) | DDL plan now builds one step per dependency level (`build_levels`) |
| 6 | Rollup over a formula | ✅ | none |
| 7 | Rollup of a relation property (`show_original`) | ✅ | `Outcomes.Client` ok |
| 8 | Rollup of a rollup | ❌ `cannot_rollup_a_rollup` | Added `Projects.Collected Value` = `prop("Collected")`; `Services.Revenue Collected` rolls it up. Verified: Org Collected = 1000. Validator rejects rollup-of-rollup |
| 9 | Formula reading a rollup | ✅ (Collected Value = 1000) | none |
| 10 | Board view, `"me"` filter | ✅ | none |
| 11 | Chart grouped by a multi-select | ✅ | Pipeline by Service Line ok |
| 12 | Dashboard with widgets from two data sources | ✅ | Executive Dashboard ok |
| 13 | Database template (`as_template`) | ✅ | Service Offering template ok |
| 14 | `page_layout` | ✅ | none |

**Unchanged limits (manual, Phase 5):** default templates, automations, permissions, teamspace creation.
