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

## Access model (as the team grows)

| Role | Access |
|---|---|
| Founder / Admin | Full access everywhere |
| Employee | Teamspace member. No access to `Restricted` unless finance role. Property access (Business) can hide `Budget` / `Contract Value` where needed |
| Contractor | **Guest** on specific Project pages only (not the System branch) |
| Client | Never in the workspace. Share exported or published pages only |
| AI agents | Notion MCP with the user's own permissions. Agents see what the connected user sees. For scoped agents, use a separate Notion integration shared only with permitted pages |

## Agent retrieval contract (lives on the "Start Here" page)

1. Start with canonical Knowledge pages (`Is Canonical = true`, `Status = Published`).
2. Prefer structured queries (`query_data_sources`) over workspace search.
3. Read `Summary` first, then the page body.
4. Check `Freshness`. Treat `Stale` and `Never Reviewed` as unverified.
5. Respect `Confidentiality`. Never copy `Confidential`/`Restricted` content into outputs for external audiences.
6. Agent writes: set `Source = Agent-Generated` and `Status = Draft`, and link the source records.
