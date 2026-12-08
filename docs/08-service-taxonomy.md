# 08 — Service Model & Productization Architecture

Drezdan Analytics is a founder-led data, AI and technology consultancy. It solves business problems through end-to-end strategy, engineering and execution. The data model keeps **four commercial dimensions** separate so each one can be reported on and evolved on its own.

| Dimension | Question it answers | Modeled as | Values |
|---|---|---|---|
| **Service Line** | *What capability?* | Select taxonomy (5 values) | Data Engineering & Architecture · Analytics & Decision Science · AI & Intelligent Automation · Custom Application Development · Data & Technology Strategy *(cross-functional)* |
| **Service Offering** | *What specific thing do we sell?* | **Service Offerings** database (one row per offering, one Service Line each) | e.g. Data Platform Assessment, Fractional CDO (draft seed: `schema/seed/services.yaml`) |
| **Industry** | *Who is it for?* | Select taxonomy on Organizations, with `Industry Focus` = Primary/Secondary | Primary: Private Lending · Banking · Financial Services · Legal Services. Secondary: Real Estate · Professional Services · Media & Digital Publishing · Other |
| **Engagement Model** | *How do we engage?* | Select taxonomy | Fractional Leadership · Ongoing Consulting & Engineering · Defined Project Engagement · Fixed-Fee Solution Development · Advisory & Discovery · Training & Workshops |
| *Pricing Model* | *How is it priced?* | Select taxonomy (kept separate from engagement) | Fixed Fee · Time & Materials · Monthly Retainer · Value-Based · Non-Billable |

## Where each dimension lives (no duplication)

| Database | Service Lines | Service Offerings | Industry | Engagement Model |
|---|---|---|---|---|
| Organizations | — | — | **`Industry` (source of truth)** + `Industry Focus` | — |
| Opportunities | **multi-select** (tagged at intake) | relation (once scoped) | rollup from Organization | select |
| Projects | **multi-select** | relation (what was delivered) | rollup from Organization | select |
| Agreements | — | — | — | select |
| Service Offerings | `Service Line` (single) | — | `Target Industries` (multi) | `Engagement Models` (multi: how it *can* be sold) |
| Knowledge Base | multi-select | relation | `Industries` (multi) | — |
| Content | multi-select | relation | `Target Industries` (multi) | — |
| Outcomes | rollup via Project | relation | (via Project → Organization) | — |
| People (internal) | `Capabilities` (multi) | — | — | — |

**Why Service Lines is a multi-select and *also* reachable through offerings.** Early-stage opportunities often span lines before any specific offering is defined ("they need a data platform and some AI"). The multi-select captures that intent. The Service Offerings relation captures what was actually scoped or delivered. Reporting uses the multi-select for pipeline and mix, and the relation for productization evidence.

**Why Service Lines is not a database (yet).** It has five stable values and no attributes of its own today. Promote it to a database only when each line needs its own owner, P&L or strategy page (listed under deferred).

## Productization model

Every Service Offering carries a **Maturity** stage. Advancing a stage should be justified by the evidence the relations accumulate:

| Stage | Meaning | Evidence threshold (suggested) |
|---|---|---|
| **Custom** | Delivered once, bespoke | ≥1 project |
| **Repeatable** | Delivered more than once with a shared approach | ≥2 projects + a Methodology/Playbook in the Knowledge Base |
| **Standardized** | Fixed scope, deliverables and price band | ≥3 projects, documented Outcomes, standard SOW, Starting Price set |
| **Productized** | Packaged, marketed, fixed-fee or subscription, partly asset-driven | Reusable Asset(s), public case study, Fixed-Fee Solution Development engagement model |

Rollups on each offering make the evidence visible in the **Evidence** view: `Projects Delivered`, `Outcomes Documented`, `Case Studies`, `Reusable Assets` and `Revenue Collected`. The Strategy page has a **Productization Pipeline** board grouped by Maturity.

### Relationship graph for an offering

```
                    ┌──────────── Opportunities (demand)
                    │
Service Offering ───┼──────────── Projects (historical delivery) ──► Outcomes ──► Content (case studies)
   (Service Line,   │                                                  ▲
    Maturity)       ├──────────── Knowledge: Methodology / Playbook /  │
                    │             Reusable Asset (repeatability)       │
                    ├──────────── Outcomes (documented business value)─┘
                    └──────────── Content (marketing proof)
```

## Knowledge types added for productization

- **Methodology**: the documented approach, e.g. "AI Readiness Assessment method".
- **Reusable Asset**: code repos, accelerators, templates, data models, prompt libraries, workshop kits. `Asset Format` and `Repository Link` say what it is and where it lives.
- **Playbook**: the operational how-to for delivering an offering.

## Outcomes database (new in v0.2)

Business outcomes are first-class records rather than prose buried in project pages, because they feed three things: case studies, pricing (value-based) and productization decisions. Each outcome has a category, a metric, before/after values, an optional quantified $ value, an **Evidence Level** and **Approved for Public Use** (client consent).

## Questions to revisit after 2–3 quarters of data

- Which offerings have the most projects and the highest collected revenue? These are candidates to standardize.
- Which industry × service-line combinations win most often? Use pipeline charts grouped by Service Lines, filtered by Industry.
- Which Reusable Assets are linked to the most projects? These are candidates to productize or license.
