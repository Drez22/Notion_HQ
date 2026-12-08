# 08 — Service Model & Productization Architecture

Drezdan Analytics is a founder-led data, AI and technology consultancy. It solves business problems through end-to-end strategy, engineering and execution. The data model keeps the commercial dimensions separate so each can be reported on and evolved independently.

| Dimension | Question it answers | Modeled as | Values |
|---|---|---|---|
| **Service Line** | *What capability?* | Select taxonomy (5 values) | Data Engineering & Architecture · Analytics & Decision Science · AI & Intelligent Automation · Custom Application Development · Data & Technology Strategy *(cross-functional)* |
| **Service Offering** | *What specific thing do we sell?* | **Service Offerings** database: one row per offering, one Service Line each | 20 offerings (`schema/seed/services.yaml`) |
| **Industry** | *Who is it for?* | Select on Organizations (source of truth) with `Industry Focus` = Primary/Secondary | Primary: Private Lending · Banking · Financial Services · Legal Services. Secondary: Real Estate · Professional Services · Media & Digital Publishing · Other |
| **Engagement Model** | *How do we engage?* | Select taxonomy | Fractional Leadership · Ongoing Consulting & Engineering · Defined Project Engagement · Fixed-Fee Solution Development · Advisory & Discovery · Training & Workshops |
| **Pricing Model** | *How is it priced?* | Select taxonomy, separate from engagement model. **Multi-select on offerings** | Fixed Fee · Time & Materials · Monthly Retainer · Value-Based · Non-Billable |

## Where each dimension lives (no duplication)

| Database | Service Lines | Service Offerings | Industry | Engagement / Pricing |
|---|---|---|---|---|
| Organizations | — | — | **`Industry` (source of truth)** + `Industry Focus` | — |
| Opportunities | **multi-select** (tagged at intake) | relation (once scoped) | rollup from Organization | select / select |
| Projects | **multi-select** | relation (what was delivered) | rollup from Organization | select / select |
| Agreements | — | — | — | select / select |
| Service Offerings | `Service Line` (single) | — | `Target Industries` (multi; empty = agnostic) | `Engagement Models` (multi) / `Pricing Models` (multi) |
| Knowledge Base | multi-select | relation | `Industries` (multi) | — |
| Content | multi-select | relation | `Target Industries` (multi) | — |
| Outcomes | rollup via Project | relation | (via Project → Organization) | — |
| People (internal) | `Capabilities` (multi) | — | — | — |

Service Lines is a multi-select on opportunities and projects **and** is also reachable through offerings, because early-stage opportunities often span lines before any offering is defined. The multi-select captures that intent. The Service Offerings relation records what was actually scoped or delivered.

## Service offering catalog (20)

| Service Line | Offerings |
|---|---|
| Data & Technology Strategy (4) | **Fractional Data & AI Leadership** ★ · Enterprise Data & AI Strategy · Technology & Architecture Assessment · Business Discovery & Solution Design |
| Data Engineering & Architecture (4) | **Modern Data Platform Implementation** ★ · Data Pipeline & Systems Integration · Data Modeling & Semantic Layer Development · **Enterprise Data Governance & Context Layers** ★ |
| Analytics & Decision Science (5) | Enterprise Reporting & Business Intelligence · Loan Portfolio & Lending Analytics · Predictive Analytics & Statistical Modeling · Financial & Operational Decision Modeling · Marketing Attribution & Performance Analytics |
| AI & Intelligent Automation (5) | AI Readiness & Enablement · Intelligent Document Processing · **Intelligent Workflow Automation** ★ · Custom AI Agents & Assistants · Enterprise AI Training & Workshops |
| Custom Application Development (2) | **Custom Business Applications & Decision Platforms** ★ · Data Products & SaaS Development |

★ = preliminary **flagship**: `Strategic Priority = Flagship` and `Target Maturity = Standardized`. Flagships are where standardization investment goes first.

## Maturity framework

| # | Stage | Definition | Evidence gate (what Notion must show) |
|---|---|---|---|
| 1 | **Emerging** | Capability being explored or developed | None |
| 2 | **Custom** | Successfully delivered but largely bespoke | ≥1 completed client engagement |
| 3 | **Repeatable** | Established expertise and reusable delivery approach | ≥2 completed engagements + ≥1 published Methodology/Playbook |
| 4 | **Standardized** | Documented methodology, deliverables, scope and reusable assets | ≥3 completed engagements + ≥1 published Methodology/Playbook + ≥1 published Reusable Asset + ≥1 documented Outcome + Typical Deliverables filled |
| 5 | **Productized** | Clearly packaged offering with predictable delivery, pricing and outcomes | Standardized gate + ≥2 Outcomes + ≥1 published, client-approved Case Study + Starting Price set |

**How the gate is enforced**

- **In Notion:** `Evidence Maturity` (formula) computes the highest stage the linked records support. `Maturity Check` compares it with the founder-set `Current Maturity`:
  - `Supported`: the claim is backed by the linked records.
  - `Unverified`: Custom/Repeatable is claimed but the evidence isn't logged yet, e.g. past work from before Notion.
  - **`Blocked: Insufficient Evidence`**: Standardized/Productized is claimed without the evidence.
  - `Not Assessed`: no Current Maturity set.

  The *Maturity Gaps* view lists everything that isn't `Supported`.
- **In the repo:** `schema_tool.py validate` rejects any seed offering whose `current_maturity` is Standardized/Productized without an `evidence` block that meets the same gates. `tests/test_validation.py` proves the rule.
- **Seed state:** `current_maturity` is deliberately **unset (Not Assessed)** for all 20 offerings. You assess each one in Phase 4. Custom/Repeatable claims based on pre-Notion history are allowed and show as `Unverified` until projects are logged.

**Evidence counting (helper formulas, so rollups count only real evidence)**

| Rollup on Service Offerings | Counts | Helper on source |
|---|---|---|
| Projects Delivered | Completed client engagements | `Projects.Is Delivered` |
| Methodologies | Published Methodology or Playbook pages | `Knowledge.Is Methodology` |
| Reusable Assets | Published Reusable Asset pages | `Knowledge.Is Reusable Asset` |
| Case Studies | Published, client-approved case studies | `Content.Is Case Study` |
| Outcomes Documented | Linked Outcomes | — |
| Revenue Collected | Sum of collected invoices across delivered projects | `Projects.Collected` (rollup-of-rollup; verify in spike) |
| Open Pipeline | Weighted open opportunity value | `Opportunities.Open Value` |

## Property evaluation (requested → implemented)

| Requested | Decision | Implemented as |
|---|---|---|
| Business Problems Solved | **Added** | `Business Problems Solved` (text) |
| Target Buyer | **Added**, controlled list for filtering | `Target Buyer` (multi-select: 9 buyer roles) |
| Typical Duration | **Changed** from a number of weeks to a select, because fractional/retainer work is "Ongoing" | `Typical Duration` (1-2 Weeks … 6+ Months, Ongoing) |
| Typical Deliverables | **Renamed** from Standard Deliverables | `Typical Deliverables` (text) |
| Current Maturity | **Renamed** from Maturity. 5-stage framework | `Current Maturity` (select) |
| Target Maturity | **Added** | `Target Maturity` (select) |
| Related Projects | **Reused** existing relation, no new property | `Projects` ↔ `Projects.Service Offerings` |
| Related Knowledge | **Reused** existing relation | `Knowledge` ↔ `Knowledge Base.Service Offerings` |
| Reusable Assets | **Reused** Knowledge relation + helper rollup. Not a second relation: assets are Knowledge rows with `Knowledge Type = Reusable Asset`, and the *Methodologies & Reusable Assets* view lists them | `Reusable Assets` (count) via `Knowledge` |
| Related Case Studies | **Reused** Content relation + helper rollup. Case studies are Content rows with `Content Type = Case Study` | `Case Studies` (count) via `Content` |
| Standardization Opportunities | **Added**. Fed by `Projects.Reuse Notes` after each engagement | `Standardization Opportunities` (text) |
| Strategic Priority | **Added** | `Strategic Priority`: Flagship · Core · Opportunistic · Sunset |
| Market Status | **Replaces** the old Status | `Market Status`: In Development · Available · Featured · Paused · Retired |
| Pricing (multiple options) | **Changed** to multi-select. `Starting Price` stays blank (validator enforces this) | `Pricing Models` (multi-select) |

Relation names follow the workspace convention of naming the target database (`Projects`, `Knowledge`, `Content`) rather than "Related …". Relation properties all sit in a "Relationships" section of the page layout so they read as related records.

## Relationship graph for an offering

```
                    ┌──────────── Opportunities (demand: Open Pipeline)
                    │
Service Offering ───┼──────────── Projects (Is Delivered, Reuse Notes) ──► Outcomes ──► Content (case studies)
 (Service Line,     │                                                       ▲
  Current/Target    ├──────────── Knowledge: Methodology · Playbook ·       │
  Maturity,         │             Reusable Asset (repeatability)            │
  Priority)         ├──────────── Outcomes (documented business value) ─────┘
                    └──────────── Content (case studies, marketing proof)
```

## Outcomes database (needs approval)

Business outcomes are separate records rather than text inside project pages, because they feed three things: case studies, value-based pricing and the maturity evidence gates. Each outcome has:
- **Outcome Category:** Revenue Growth, Cost Reduction, Time Savings, Risk Reduction, Decision Quality, Compliance, Customer Experience, Capability Built.
- **Metric, Before, After** and **Quantified Value** (annualized $, optional).
- **Evidence Level:** Client-Verified, Measured, Estimated, Anecdotal.
- **Approved for Public Use** (client consent) and **Date Achieved**.
- Links to its **Project** (the client and service lines roll up from there), its **Service Offerings** and the **Content** that cites it.

**Alternative:** two properties on Projects (`Outcome Summary`, `Value Delivered`). It's simpler, but it allows only one outcome per project, has no per-outcome consent flag, and the maturity gate could no longer count "documented outcomes".

## Standardization workflow (operating rhythm)

1. **Every project close-out:** fill `Reuse Notes`, link Outcomes, and link or create Methodology / Reusable Asset pages.
2. **Quarterly review** (Strategy page): check the *Productization Pipeline* and *Maturity Gaps* views. Move `Reuse Notes` into the offering's `Standardization Opportunities`. Update `Current Maturity` only where `Evidence Maturity` supports it.
3. **Flagships first:** standardization tasks go into Projects as `Internal Initiative` projects, linked to the offering and to a Goal.

## Questions to revisit after 2–3 quarters of data

- Which offerings have the most delivered projects and revenue? Those are next to standardize.
- Which industry × service-line combinations win most often?
- Which Reusable Assets show up across the most projects? Those are candidates to productize or license.
