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

1. **Property count (~314 incl. mixins across 13 DBs).** The `core` mixin adds 5 properties everywhere. *Option:* drop `Created`/`Last Edited` on low-value DBs (Content, Goals) and hide metadata in a page-layout "Metadata" section. **Recommendation:** keep them, since they are cheap and give uniform freshness signals to agents, but hide them in layouts.
2. **Organizations relations.** ✅ *Applied in v0.2:* dropped `Organizations ↔ Content`. Case studies reach the client through Outcomes → Project → Organization.
3. **Agreements + Invoices.** ✅ *Resolved (D3):* no accounting system, so **Invoices is kept** as the receivables system of record. Expenses stay deferred. Adopting bookkeeping software is recommended over building an expense ledger in Notion.
4. **Goals with three levels** (Annual → Quarterly → KR). *Option:* two levels (Goal → Key Result) for year one.
5. **Service Offerings** as a database. **Keep it.** It is the hub of the productization model (docs/08).
6. **Outcomes database (new, v0.2).** *Alternative:* `Outcome Summary` + `Value Delivered` properties on Projects. **Recommendation:** keep it as a database. A project has several outcomes, and outcomes need their own evidence level and consent flag to feed case studies, pricing and productization.
7. **Service Lines as a select vs a database.** Kept as a select (5 stable values). Promote it only when lines need owners or P&Ls.
8. **Service Offerings evidence (v0.3).** "Reusable Assets" and "Related Case Studies" reuse the existing Knowledge and Content relations, with helper-formula counts, instead of adding two more relations. No new databases were added for the maturity framework.
9. **19 templates** is a lot to maintain. *MVP:* build 8 (Client Account, Opportunity, Client Engagement, Task, Client Meeting, Weekly Review, SOP, Decision Record) and add the rest on demand.
10. **Executive Dashboard widgets.** Start with 4 (Open Pipeline, Outstanding AR, Active Projects by Health, Overdue Tasks).

## MVP cut (not chosen — D4: full build)

**Phase 2 MVP (8 DBs):** Organizations, People, Opportunities, Projects, Tasks, Meetings, Knowledge Base, Services.
**Add in Phase 4+:** Agreements, Invoices, Content, Goals.
The schema is designed so that later databases attach through new relations without changing existing ones.

## Anti-patterns we are deliberately avoiding

- Deep nesting (pages inside pages inside toggles). Agents and humans both lose context.
- Free-text status fields. Every lifecycle uses `status` with groups, so `"Complete"` group filters work everywhere.
- Rollups that nobody views. Each rollup in the schema feeds a view or dashboard widget.
- Storing client deliverables or data in Notion. Use links to the systems of record.
