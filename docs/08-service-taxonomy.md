# 08 — Service Model & Productization Architecture

Drezdan Analytics is a founder-led data, AI and technology consultancy. It solves business problems through end-to-end strategy, engineering and execution. The data model keeps the commercial dimensions separate so each can be reported on and evolved independently.

| Dimension | Question it answers | Modeled as | Values |
|---|---|---|---|
| **Service Line** | *What capability?* | Select taxonomy (5 values) | Data Engineering & Architecture · Analytics & Decision Science · AI & Intelligent Automation · Custom Application Development · Data & Technology Strategy *(cross-functional)* |
| **Service Offering** | *What specific thing do we sell?* | **Service Offerings** database: one row per offering, one Service Line each | 20 offerings (`schema/seed/services.yaml`) |
| **Industry** | *Who is it for?* | Select on Organizations (source of truth) with `Industry Focus` = Primary/Secondary. On offerings: `Industry Specializations` = where we specialize, **not eligibility**. Every offering is available to every industry | Primary: Private Lending · Banking · Financial Services · Legal Services. Secondary: Real Estate · Professional Services · Media & Digital Publishing · Other |
| **Engagement Model** | *How do we engage?* | Select taxonomy | Fractional Leadership · Ongoing Consulting & Engineering · Defined Project Engagement · Fixed-Fee Solution Development · Advisory & Discovery · Training & Workshops |
| **Pricing Model** | *How is it priced?* (commercial structure) | Select taxonomy, separate from engagement model. **Multi-select on offerings** | Fixed Fee · Time & Materials · Retainer · Value-Based · Non-Billable |
| **Billing Cadence** | *When is it invoiced?* | Separate from pricing model: a Retainer billed Monthly, a Fixed Fee billed by Milestone, T&M billed Weekly. Multi-select on offerings, single on Agreements (the contracted cadence) | Weekly · Bi-Weekly · Monthly · Quarterly · Milestone-Based · Upfront · On Completion |

### Three independent readiness dimensions on each offering

| Property | Question | Values | Set by |
|---|---|---|---|
| **Commercial Availability** | Can we sell it today? | In Development · **Emerging** (early offer, sold selectively) · Available · Featured · Paused · Retired | Founder (commercial decision) |
| **Technical Capability** | How deep is our delivery expertise? | Exploring · Developing · Proficient · Expert | Founder assessment (Phase 4) |
| **Current Maturity** | How packaged and repeatable is it? | Emerging → Custom → Repeatable → Standardized → Productized | Founder assessment, **evidence-gated** |

They move independently. For example, an offering can be Expert in capability, Custom in maturity and Featured commercially. Enterprise AI Training & Workshops and Data Products & SaaS Development are classified as **Emerging** commercial offerings. Their maturity is assessed separately.

## Where each dimension lives (no duplication)

| Database | Service Lines | Service Offerings | Industry | Engagement / Pricing |
|---|---|---|---|---|
| Organizations | — | — | **`Industry` (source of truth)** + `Industry Focus` | — |
| Opportunities | **multi-select** (tagged at intake) | relation (once scoped) | rollup from Organization | select / select |
| Projects | **multi-select** | relation (what was delivered) | rollup from Organization | select / select |
| Agreements | — | — | — | select / select |
| Service Offerings | `Service Line` (single) | — | `Industry Specializations` (multi; specialization, not restriction) | `Engagement Models` / `Pricing Models` / `Billing Cadences` (all multi) |
| Knowledge Base | multi-select | relation | `Industries` (multi) | — |
| Content | multi-select | relation | `Target Industries` (multi) | — |
| Outcomes | rollup via Project | relation | (via Project → Organization) | — |
| People (internal) | `Capabilities` (multi) | — | — | — |

Opportunities and Projects relate to **multiple Service Offerings** (many-to-many relation; no one-page limit), because engagements often span engineering, analytics, AI and application work. Service Lines is a multi-select on opportunities and projects **and** is also reachable through offerings, because early-stage opportunities often span lines before any offering is defined. The multi-select captures that intent. The Service Offerings relation records what was actually scoped or delivered.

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
| 4 | **Standardized** | Documented methodology, deliverables, scope and reusable assets | ≥3 completed engagements + ≥1 published Methodology/Playbook + ≥1 published Reusable Asset + ≥1 documented Outcome + Indicative Deliverables filled |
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
| Attributed Revenue | Collected on projects that delivered this offering | `Projects.Collected Value` (attribution: not additive across services) |
| Attributed Pipeline | Weighted open value of deals that include this offering (Won/Lost excluded). Not additive across offerings | `Opportunities.Open Value` |

## Property evaluation (requested → implemented)

| Requested | Decision | Implemented as |
|---|---|---|
| Business Problems Solved | **Added** | `Business Problems Solved` (text) |
| Target Buyer | **Added**, controlled list for filtering | `Target Buyer` (multi-select: 9 buyer roles) |
| Typical Duration | **Indicative and expanded (v0.4).** A contiguous *span* of ranges covering smaller to enterprise-complexity engagements, plus the drivers of variation | `Indicative Duration` (multi: 1-2 Weeks … 6-12 Months, 12+ Months, Ongoing) + `Duration Drivers` (text) |
| Typical Deliverables | **Indicative (v0.4)**, not contractual. Contracted scope lives in the SOW | `Indicative Deliverables` (text) |
| Current Maturity | **Renamed** from Maturity. 5-stage framework | `Current Maturity` (select) |
| Target Maturity | **Added** | `Target Maturity` (select) |
| Related Projects | **Reused** existing relation, no new property | `Projects` ↔ `Projects.Service Offerings` |
| Related Knowledge | **Reused** existing relation | `Knowledge` ↔ `Knowledge Base.Service Offerings` |
| Reusable Assets | **Reused** Knowledge relation + helper rollup. Not a second relation: assets are Knowledge rows with `Knowledge Type = Reusable Asset`, and the *Methodologies & Reusable Assets* view lists them | `Reusable Assets` (count) via `Knowledge` |
| Related Case Studies | **Reused** Content relation + helper rollup. Case studies are Content rows with `Content Type = Case Study` | `Case Studies` (count) via `Content` |
| Standardization Opportunities | **Added**. Fed by `Projects.Reuse Notes` after each engagement | `Standardization Opportunities` (text) |
| Strategic Priority | **Added** | `Strategic Priority`: Flagship · Core · Opportunistic · Sunset |
| Market Status | **Renamed (v0.4)** to make it explicitly commercial, plus a separate `Technical Capability` | `Commercial Availability`: In Development · Emerging · Available · Featured · Paused · Retired |
| Pricing (multiple options) | **Multi-select (v0.3)**. Billing cadence **separated (v0.4)**: "Monthly Retainer" became `Retainer` + `Monthly` cadence. `Starting Price` stays blank (validator enforces this) | `Pricing Models` + `Billing Cadences` (multi-select) |

Relation names follow the workspace convention of naming the target database (`Projects`, `Knowledge`, `Content`) rather than "Related …". Relation properties all sit in a "Relationships" section of the page layout so they read as related records.

## Relationship graph for an offering

```
                    ┌──────────── Opportunities (demand: Attributed Pipeline)
                    │
Service Offering ───┼──────────── Projects (Is Delivered, Reuse Notes) ──► Outcomes ──► Content (case studies)
 (Service Line,     │                                                       ▲
  Current/Target    ├──────────── Knowledge: Methodology · Playbook ·       │
  Maturity,         │             Reusable Asset (repeatability)            │
  Priority)         ├──────────── Outcomes (documented business value) ─────┘
                    └──────────── Content (case studies, marketing proof)
```

## Service page structure (living documentation)

Every offering's Notion page body follows `templates/service-offering.md`. The same file creates the database template *and* the 20 seeded pages (`schema_tool.py seed`), so the structure is defined once:

| # | Section | Source |
|---|---|---|
| 1 | Service Overview | Summary, Service Line, Industry Specializations, Engagement Models |
| 2 | Business Problems Solved | `Business Problems Solved` (seeded draft) |
| 3 | Target Buyers | `Target Buyer` |
| 4 | Discovery Questions | Starter questions, refined after each discovery call |
| 5 | Delivery Methodology | Links to a Knowledge *Methodology/Playbook*. Indicative duration + drivers + deliverables |
| 6 | Reference Architecture | Links to a Knowledge *Architecture* page |
| 7 | Reusable Assets & Accelerators | Knowledge relation (*Reusable Asset*) |
| 8 | Commercial & Pricing Framework | Pricing Models, Billing Cadences, pricing rationale (prices blank) |
| 9 | Related Client Projects | Projects relation (page-layout relation view) |
| 10 | Case Studies & Business Outcomes | Outcomes + Content relations |
| 11 | Standardization Roadmap | Current/Target Maturity, Maturity Check, checklist |

Sections 6–7 and 9–10 come from existing relations (Knowledge, Projects, Outcomes, Content) rather than new databases. The page layout pins the relation views beside the body. Re-seeding **never overwrites** an existing page body: it only creates missing pages and updates properties.

## Outcomes database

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
