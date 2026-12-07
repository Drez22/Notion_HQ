# 06 — Complexity Review & Simplifications

## Simplifications already applied

| Instead of… | We use… | Why |
|---|---|---|
| Separate Clients, Prospects, Vendors and Partners databases | **Organizations** with a `Relationship` multi-select | An org moves from prospect to client without duplicate records |
| Separate Contacts and Team databases | **People** with `Person Type` | One person record. Contractors without Notion accounts can still be on projects |
| Proposals database | Proposal in the **Opportunity** page body + `Proposal Link` | Proposals are 1:1 with opportunities |
| Initiatives / OKR-initiatives database | **Projects** with `Project Type = Internal Initiative`, linked to Goals | One delivery model for client and internal work |
| Separate SOPs, Policies, Tech Docs, Decisions and Research databases | One **Knowledge Base** with `Knowledge Type` | One retrieval surface for agents, with uniform freshness metadata |
| Meeting notes, CRM activity log and Reviews as separate databases | **Meetings & Interactions** with `Interaction Type` | One interaction history per org and person |
| One database per operating area | Area pages = **linked views** + an `Operating Area` select | No duplicated data. Areas are a lens, not a silo |
| Campaigns database | `Campaign` select on Content | Promote it only if campaigns need budgets or metrics |
| Expenses, Time Entries and Tools databases | **Deferred** | The accounting system and time tracker are the systems of record |

## Remaining complexity to consider cutting

1. **Property count (~263 incl. mixins across 12 DBs).** The `core` mixin adds 5 properties everywhere. *Option:* drop `Created`/`Last Edited` on low-value DBs (Content, Goals) and hide metadata in a page-layout "Metadata" section. **Recommendation:** keep them, since they are cheap and give uniform freshness signals to agents, but hide them in layouts.
2. **Organizations has 8 relations.** Fine for hubs, but noisy. *Option:* drop `Organizations ↔ Invoices` and `Organizations ↔ Agreements` and reach them via Projects. **Trade-off:** you lose revenue-by-client rollups without a project. **Recommendation:** keep `Invoices`, drop `Organizations ↔ Content` (rarely used; case-study clients can be mentioned in the body).
3. **Agreements + Invoices for a solo founder.** If invoicing lives entirely in QuickBooks/Xero, Invoices duplicates it. *Option:* start with **Agreements only** and a `Billed to Date` number. Add Invoices when you want AR on the dashboard. **Your call:** this depends on your accounting tool.
4. **Goals with three levels** (Annual → Quarterly → KR). *Option:* two levels (Goal → Key Result) for year one.
5. **Services** as a database vs a Knowledge page. **Keep it as a database.** It links opportunities, projects, playbooks and content, which is valuable for strategy and positioning.
6. **16 templates** is a lot to maintain. *MVP:* build 8 (Client Account, Opportunity, Client Engagement, Task, Client Meeting, Weekly Review, SOP, Decision Record) and add the rest on demand.
7. **Executive Dashboard widgets.** Start with 4 (Open Pipeline, Outstanding AR, Active Projects by Health, Overdue Tasks).

## Suggested MVP cut (if you want to go lighter)

**Phase 2 MVP (8 DBs):** Organizations, People, Opportunities, Projects, Tasks, Meetings, Knowledge Base, Services.
**Add in Phase 4+:** Agreements, Invoices, Content, Goals.
The schema is designed so that later databases attach through new relations without changing existing ones.

## Anti-patterns we are deliberately avoiding

- Deep nesting (pages inside pages inside toggles). Agents and humans both lose context.
- Free-text status fields. Every lifecycle uses `status` with groups, so `"Complete"` group filters work everywhere.
- Rollups that nobody views. Each rollup in the schema feeds a view or dashboard widget.
- Storing client deliverables or data in Notion. Use links to the systems of record.
