# 01 — Proposed Workspace Hierarchy

## Design principles

1. **Data lives in one place. Area pages hold views.** All master databases sit under a single `System` page. The nine operating-area pages contain only a short context block and *linked views* into those databases, so nothing is duplicated.
2. **Two layers, kept apart.**
   - *Operational*: transactional records that change daily (Organizations, People, Opportunities, Projects, Tasks, Meetings, Agreements, Invoices, Content, Goals).
   - *Institutional knowledge*: durable, reviewed, citable context (the Knowledge Base, plus the Services catalog as reference data).
3. **Permissions follow placement.** Notion permissions inherit down the page tree, so sensitive databases get their own branch (`System › Restricted`) where access can be narrowed once.
4. **Shallow tree.** The maximum depth from HQ to a database is 3. This makes the workspace easy to navigate and makes agent paths predictable.

## Tree

```
🏛️ Drezdan Analytics HQ                     ← root; everything is created under it
├── 🧭 Start Here                            ← map + conventions + Agent Guide (how to retrieve context)
├── 📊 Executive Dashboard                   ← dashboard view (KPIs, pipeline, AR, health, overdue, goals)
├── 🤝 Clients                               ← linked views
├── 🚀 Delivery                              ← linked views (Projects & Tasks)
├── 💼 Business Development                  ← linked views (CRM / pipeline)
├── 💰 Finance & Commercial                  ← linked views (restricted sources)
├── 📣 Marketing & Brand                     ← linked views
├── 🏢 Operations & People                   ← linked views
├── 🧭 Strategy & Growth                     ← linked views
├── 📚 Knowledge Hub                         ← linked views into Knowledge Base + canonical pages index
└── 🗄️ System                                ← master data (humans rarely browse here)
    ├── 📐 Schema & Conventions              ← mirror of this repo's README/conventions + version
    ├── 🏢 Organizations
    ├── 👤 People
    ├── 🎯 Opportunities
    ├── 🚀 Projects
    ├── ✅ Tasks
    ├── 🗓️ Meetings & Interactions
    ├── 📚 Knowledge Base
    ├── 🧩 Services
    ├── 📣 Content
    ├── 🧭 Goals
    └── 🔒 Restricted                        ← narrowed sharing (founder + finance role)
        ├── 📝 Agreements
        └── 💵 Invoices
```

## Placement of the HQ page

- **Recommended:** create a dedicated teamspace **"Drezdan Analytics"** by hand (MCP cannot create teamspaces), with HQ as its top page. Teamspaces are the natural boundary for adding employees later and for keeping contractors (as guests) out.
- **Acceptable for now:** put HQ in the existing **General** teamspace and move it later with `move_pages`. IDs and relations are unaffected by moves.

## How each operating area maps to data

| Area page | Primary sources | Notes |
|---|---|---|
| Executive Dashboard | Opportunities, Invoices, Projects, Tasks, Goals, Knowledge | Charts and number widgets |
| Clients | Organizations (Client), Projects (Client Engagement), Meetings, People | Each client's Organization page is the "client hub" |
| Delivery | Projects, Tasks | `"me"` filters so views scale to a team |
| Business Development | Opportunities, Organizations (Prospect), People | CRM |
| Finance & Commercial | Invoices, Agreements, Organizations rollups | Restricted |
| Marketing & Brand | Content, Services, Knowledge (Marketing) | |
| Operations & People | People (team), Knowledge (SOP/Policy), Organizations (Vendor), Tasks | |
| Strategy & Growth | Goals, Projects (Internal Initiative), Knowledge (Strategy), Meetings (reviews) | |
| Knowledge Hub | Knowledge Base | Canonical pages, technical docs, decision log, review queue |

## Per-record hubs

Each Organization and Project page uses a **page layout** (set with `update_data_source.page_layout`) that shows its related Projects, Opportunities, Meetings, Tasks and Knowledge as inline relation views. This gives a "client hub" or "project hub" without separate pages per client.
