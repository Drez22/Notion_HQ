# 03 — Templates and Dashboard Views

The exact view definitions (DSL) are in `schema/views.yaml`. This doc summarizes them and specifies the templates.

## Database templates (created with `create_pages as_template: true`)

Source of truth: `schema/templates.yaml` (validated: database, property names and option values; upsert key = database + name). **20 templates, created 2026-12-08**; IDs in the registry under `template.*`. Each template pre-sets the metadata (Confidentiality, Source, Operating Area, Status) and gives the page body a fixed heading structure. Agents rely on those fixed headings to parse pages. Templates contain guidance only, never company facts.

| # | Database | Template | Pre-set properties | Body sections |
|---|---|---|---|---|
| 1 | Organizations | **Client Account** | Relationship=Client, Confidentiality=Confidential | Overview · Stakeholders · Engagement History · Data Handling & Constraints · Open Questions |
| 2 | Organizations | **Prospect** | Relationship=Prospect, Confidentiality=Internal | Why Them · Pain Points · Decision Makers · Next Step |
| 3 | Opportunities | **New Opportunity / Discovery** | Stage=Lead, Source=Manual | Problem · Desired Outcome · Budget & Timing · Decision Process · Proposed Approach · Risks |
| 4 | Projects | **Client Engagement** | Project Type=Client Engagement, Operating Area=Delivery | Objectives · Scope / Out of Scope · Deliverables · Milestones · RAID (Risks, Assumptions, Issues, Decisions) · Stakeholders · Closeout & Lessons |
| 5 | Projects | **Internal Initiative** | Project Type=Internal Initiative, Operating Area=Strategy | Why · Success Metric · Plan · Status Updates |
| 6 | Tasks | **Standard Task** | Status=To Do, Priority=P3 | Definition of Done · Notes |
| 7 | Meetings | **Client Meeting** | Interaction Type=Client Meeting, Source=Meeting | Agenda · Notes · Decisions · Action Items (→ Tasks) |
| 8 | Meetings | **Weekly Review** | Interaction Type=Weekly Review, Operating Area=Executive | Wins · Pipeline · Delivery Health · Cash · Priorities Next Week |
| 9 | Meetings | **Monthly / Quarterly Review** | Interaction Type=Monthly Review | KPIs · Goals Progress · Lessons · Decisions · Next Period Focus |
| 10 | Knowledge | **SOP** | Knowledge Type=SOP, Review Cycle=Semi-Annual | Purpose · Scope · Trigger · Steps · Tools · Owner · Change Log |
| 11 | Knowledge | **Decision Record** | Knowledge Type=Decision Record, Review Cycle=None | Context · Decision · Options Considered · Consequences · Status |
| 12 | Knowledge | **Technical Guide / Architecture** | Knowledge Type=Technical Guide, Review Cycle=Quarterly | Summary · Context · Design · How-To · Gotchas · References |
| 13 | Knowledge | **Lesson Learned** | Knowledge Type=Lesson Learned | What Happened · Why · What We Change |
| 14 | Agreements | **SOW** | Agreement Type=SOW, Status=Draft, Confidentiality=Restricted | Scope · Deliverables · Fees & Schedule · Assumptions (file link) |
| 15 | Content | **Case Study** | Content Type=Case Study, Client Approved=☐ | Client Context · Challenge · Approach · Results (→ linked Outcomes) · Quote (approval required) |
| 16 | Goals | **Key Result** | Level=Key Result | Metric definition · Data source · Check-ins |
| 17 | Service Offerings | **Service Offering** (`templates/service-offering.md`) | Commercial Availability=In Development, Current Maturity=Emerging, Strategic Priority=Core, Review Cycle=Quarterly | 11 living sections: Overview · Business Problems · Target Buyers · Discovery Questions · Delivery Methodology · Reference Architecture · Reusable Assets & Accelerators · Commercial & Pricing Framework · Related Client Projects · Case Studies & Outcomes · Standardization Roadmap |
| 18 | Outcomes | **Business Outcome** | Evidence Level=Estimated, Approved for Public Use=☐ | Context · Metric & Measurement Method · Before / After · Client Quote · Consent Notes |
| 19 | Knowledge | **Reusable Asset** | Knowledge Type=Reusable Asset, Review Cycle=Quarterly | What It Is · When To Use · How To Use · Dependencies · Projects Used In · Repository Link |
| 20 | Invoices | **Invoice** | Status=Draft, Confidentiality=Restricted | Callout: set Organization before sending · Line Items · Notes |

**Manual step:** set the default template per database in the UI. MCP cannot set it.

## Seed / canonical knowledge pages (Phase 4)

These are Knowledge Base rows marked `Is Canonical`. They form the core "company context" an agent should load first.

- Company Overview (mission, founding story, positioning)
- Ideal Client Profile & Buyer Personas
- Service Model & Productization Approach (links to Service Offerings; mirrors docs/08)
- Pricing & Commercial Policy
- Delivery Methodology
- Technology Stack & Partner Ecosystem
- Brand Voice & Messaging
- Information Security & Client Data Policy (what may and may not be stored in Notion)
- Agent Guide: how to navigate this workspace (also on Start Here)

## Page layouts (Phase 2, applied)

Source: `schema/layouts.yaml`, rendered by `python3 scripts/schema_tool.py layout <db>`. Every record page follows one pattern, so people and agents find things in the same place:

1. **Title + pinned properties**: the 3–5 fields that drive decisions (e.g. Project: Status, Health, Organization, Target End Date, Owner).
2. **Related-record hubs**: embedded views of the key relations (Org → Projects, Opportunities; Project → Tasks, Outcomes; Service → Projects, Outcomes; Goal → Sub-Goals, Projects; Meeting → Action Items).
3. **Page body**, then comments.
4. **Sidebar**: *At a glance* (formulas and rollups, no typing), then capture sections, most-used first, then *Links*, then *Record* (Confidentiality, Source, IDs, timestamps).

Optional fields use `hide_if_empty`, so sparse pages stay short. Helper formulas that only feed rollups are hidden (`!` in the YAML). The validator fails if any property is unplaced or placed twice, so a new property can't land somewhere random.

## Views (Phase 3, applied)

Source: `schema/views.yaml` (v1.0). IDs are in `registry/notion_ids.json` under `view.<page>.<name>`.

**Navigation.** Every area page opens with the same 🧭 callout linking HQ, the dashboard and all eight areas, so any area is one click from any other. Each area page holds linked views of the System databases, not data of its own. We added no extra tabs to the databases (no demonstrated need; avoids view sprawl).

**Executive Dashboard.** Twelve widgets (Notion's maximum), in reading order, plus one linked view under the dashboard:

| # | Widget | Source | Answers |
|---|---|---|---|
| 1 | Open Pipeline | Opportunities, number | How much is in play? |
| 2 | Weighted Pipeline | Opportunities, number | What is it worth, probability-adjusted? |
| 3 | Outstanding Receivables | Invoices, number | What are we owed? |
| 4 | Collected to Date | Invoices, number | Revenue banked |
| 5 | Pipeline by Stage | Opportunities, column | Where are deals stuck? |
| 6 | Pipeline by Service Line | Opportunities, bar | Which offers sell? |
| 7 | Collected by Month | Invoices, column | Revenue trend |
| 8 | Client Health | Organizations, table | Revenue, pipeline, active work and last touch per active client |
| 9 | Active Projects by Health | Projects, donut | Delivery health at a glance |
| 10 | Projects At Risk | Projects, table | Which projects need me? |
| 11 | Overdue Tasks | Tasks, table | Outstanding work past due |
| 12 | Overdue Invoices | Invoices, table | Who to chase |
| + | Goals in Flight | Goals, linked view | Strategic goals and their health |

Invoice and Agreement widgets enforce the Restricted branch's permissions: people without access see them empty.

**Area pages.** Clients (Active Clients, Client Engagements, Recent Client Interactions, Client Contacts) · Delivery (Active Projects, Timeline, My Open Tasks, Blocked & Overdue) · Business Development (Pipeline, Next Steps Due, Won & Lost, Warm Contacts) · Finance (Receivables, Collected by Month, Revenue by Client, Active Agreements) · Marketing (Content Pipeline, Publishing Calendar, Proof Points) · Operations & People (Ops Tasks, Team, SOPs & Policies) · Strategy (Goal Tree, Productization Pipeline, Maturity Evidence, Strategic Initiatives) · Knowledge Hub (Canonical Pages, Methodologies & Reusable Assets, Review Queue, Decision Log).

**Platform constraints found while building** (enforced by `schema_tool.py validate`):
- A dashboard holds at most 12 widgets.
- View filters on formula properties are silently dropped, so "overdue" views filter on `Due Date < today` plus status, and the Review Queue lists every reviewable page sorted by `Next Review`, with Freshness shown.
- Charts group dates by day. **Manual step (Phase 5):** set both "Collected by Month" charts to group by Month in the chart settings.
