# 07 — Conventions, Metadata & Access Governance

## Naming conventions

| Element | Rule | Example |
|---|---|---|
| Databases | Plural noun, Title Case | `Organizations`, `Tasks` |
| Title property | `Name` (most), `Title` (Knowledge, Content), `Invoice Number` | |
| Properties | Title Case, no emoji, no abbreviations, no units in symbols | `Expected Close Date`, `Estimate Hours` |
| Lifecycle | Always `Status` (status type, with to-do / in-progress / complete groups). Opportunities use `Stage` | |
| Classification | `<Noun> Type` | `Project Type`, `Knowledge Type` |
| Relations | Singular when one is expected, plural when many | `Organization`, `Projects` |
| Self-relations | `Parent X` ↔ `Sub-Xs` / `Child Xs` | `Parent Task` ↔ `Sub-Tasks` |
| Dates | `… Date` unless obvious | `Due Date`, `Publish Date` |
| Booleans (formula/checkbox) | `Is …` or a past participle | `Is Overdue`, `Client Approved` |
| Helper formulas | Named for what they return | `Paid Amount`, `Open Value` |
| Record IDs | `DA-<DB>-n` unique IDs | `DA-PRJ-14` |
| Page titles | Record pages: `<Org> — <Thing>` for client work | `Acme — Data Platform Assessment` |
| Select options | Title Case, short, no commas | `P2 High` |

## Metadata model (mixins)

| Concern | Properties | Where |
|---|---|---|
| Identity | `Record ID` | all |
| Ownership | `Owner` (people) | all |
| Confidentiality | `Confidentiality`: Public / Internal / Confidential / Restricted | all |
| Provenance | `Source`, `Source Link` | Orgs, People, Opportunities, Meetings, Knowledge |
| Freshness | `Created`, `Last Edited` (all), plus `Last Reviewed`, `Review Cycle`, `Next Review`, `Freshness` | Knowledge, Service Offerings |
| Area | `Operating Area` | Projects, Tasks, Meetings, Knowledge, Goals |
| Service line | `Service Lines` (multi) | Opportunities, Projects, Knowledge, Content |

### Confidentiality levels

| Level | Meaning | Where it may live |
|---|---|---|
| Public | Published or publishable | Anywhere |
| Internal | Company-internal, fine for all team members and contractors on the teamspace | Standard databases |
| Confidential | Client-identifying or commercially sensitive. Need-to-know | Standard databases. Never shared with guests |
| Restricted | Financial, contractual, HR | Only under `System › Restricted` |

## Access gate — mandatory before anyone else joins

**No one other than the founder gets access to the HQ teamspace, any System database or any area page until this check passes and is recorded.** This applies to employees, contractors, guests and new agent integrations, and is re-run whenever the Restricted branch, its sharing or a rollup over restricted data changes.

Why: Organization and Project pages roll up restricted invoice amounts (`Lifetime Revenue`, `Invoiced`, `Collected`) and relate to restricted pages. Notion should hide pages a viewer can't open and leave them out of rollups, but this can't be verified through MCP, which runs with full access.

Procedure (done in the Notion app):
1. Create a test member (or use a second account) with teamspace access but **no** access to `System › Restricted`.
2. As that member, open an Organization and a Project that have invoices. Confirm `Lifetime Revenue`, `Invoiced`, `Collected` and `Weighted Pipeline` show nothing restricted, and that Invoice/Agreement relations don't reveal titles or amounts.
3. Open the Executive Dashboard and Finance page. Confirm invoice and agreement widgets are empty or inaccessible.
4. Search for an invoice number. Confirm no result.
5. Record the result as a Decision Record in the Knowledge Base (date, tester, pass/fail, screenshots link), then close the gate task in Tasks.
6. **If anything leaks:** don't invite anyone. Move the leaking rollups to a restricted-only view or off the shared databases, then re-test.

## Access model (as the team grows)

| Role | Access |
|---|---|
| Founder / Admin | Full access everywhere |
| Employee | Only after the access gate above passes. Teamspace member. No access to `Restricted` unless finance role. Property access (Business) can hide `Budget` / `Contract Value` where needed |
| Contractor | Only after the access gate passes. **Guest** on specific Project pages only (not the System branch) |
| Client | Never in the workspace. Share exported or published pages only |
| AI agents | Notion MCP with the user's own permissions. Agents see what the connected user sees. For scoped agents, use a separate Notion integration shared only with permitted pages |

## Agent retrieval contract (lives on the "Start Here" page)

1. Start with canonical Knowledge pages (`Is Canonical = true`, `Status = Published`).
2. Prefer structured queries (`query_data_sources`) over workspace search.
3. Read `Summary` first, then the page body.
4. Check `Freshness`. Treat `Stale` and `Never Reviewed` as unverified.
5. Respect `Confidentiality`. Never copy `Confidential`/`Restricted` content into outputs for external audiences.
6. Agent writes: set `Source = Agent-Generated` and `Status = Draft`, and link the source records.
