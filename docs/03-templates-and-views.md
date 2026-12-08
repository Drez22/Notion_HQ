# 03 — Templates and Dashboard Views

The exact view definitions (DSL) are in `schema/views.yaml`. This doc summarizes them and specifies the templates.

## Database templates (created with `create_pages as_template: true`)

Each template pre-sets the metadata (Confidentiality, Source, Operating Area, Status) and gives the page body a fixed heading structure. Agents rely on those fixed headings to parse pages.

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
| 14 | Agreements | **SOW** | Agreement Type=SOW, Status=Draft | Scope · Deliverables · Fees & Schedule · Assumptions (file link) |
| 15 | Content | **Case Study** | Content Type=Case Study, Client Approved=☐ | Client Context · Challenge · Approach · Results (→ linked Outcomes) · Quote (approval required) |
| 16 | Goals | **Key Result** | Level=Key Result | Metric definition · Data source · Check-ins |
| 17 | Service Offerings | **Service Offering** (`templates/service-offering.md`) | Commercial Availability=In Development, Current Maturity=Emerging, Strategic Priority=Core, Review Cycle=Quarterly | 11 living sections: Overview · Business Problems · Target Buyers · Discovery Questions · Delivery Methodology · Reference Architecture · Reusable Assets & Accelerators · Commercial & Pricing Framework · Related Client Projects · Case Studies & Outcomes · Standardization Roadmap |
| 18 | Outcomes | **Business Outcome** | Evidence Level=Estimated, Approved for Public Use=☐ | Context · Metric & Measurement Method · Before / After · Client Quote · Consent Notes |
| 19 | Knowledge | **Reusable Asset** | Knowledge Type=Reusable Asset, Review Cycle=Quarterly | What It Is · When To Use · How To Use · Dependencies · Projects Used In · Repository Link |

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

## Views summary

**Database tabs** (System section): All / filtered tabs per database, e.g. Pipeline board, Tasks *My Tasks* (`Owner = me`), Knowledge *Review Queue* (Freshness = Stale) and *Decision Log*.

**Area pages**: 4 linked views each (see `views.yaml`).

**Executive Dashboard widgets**:

| Widget | Source | Type |
|---|---|---|
| Open Pipeline (weighted) | Opportunities | number |
| Pipeline by Service Line | Opportunities | bar chart |
| Pipeline by Stage | Opportunities | column chart |
| Outstanding Receivables | Invoices | number |
| Overdue Invoices | Invoices | table |
| Active Projects by Health | Projects | donut |
| Overdue Tasks | Tasks | table |
| Goals This Period | Goals | table |
| Knowledge items stale | Knowledge | number |

Fallback if dashboard widgets cannot mix data sources: build the Executive Dashboard page from stacked linked chart views (verified in the Phase 1 spike).
