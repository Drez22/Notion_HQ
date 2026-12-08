# 00 — Notion MCP Capability Inspection

Inspected 2026-12-07 against the connected workspace **"Drezdan Dale's Space"** using `get_self`, `get_tool_access`, `get_teams`, `list_private_pages` and `search`. The view-DSL spec (`notion://docs/view-dsl-spec`) was also read.

## Workspace state found

| Item | Finding |
|---|---|
| Teamspaces | One: **General** (you are owner) |
| "Drezdan Analytics HQ" page | **Does not exist.** It must be created before Phase 2 (see plan, Phase 0) |
| Teamspace rename | General was renamed **Drezdan Analytics** (verified 2026-12-08) |
| Existing content | "Welcome to Notion" page and a "Notes" database (private). Neither is touched by this plan |
| Plan tier | **Business** (confirmed by founder) |

## Capabilities relevant to this build (all reported `available`)

| Need | MCP tool | Notes |
|---|---|---|
| Create hierarchy pages | `create_pages` (parent `page_id`), `move_pages`, `duplicate_page` | Content is Notion-flavored Markdown |
| Create databases + schema | `create_database` (SQL DDL `CREATE TABLE`) | Supports title, text, number+format, select, multi-select, **status with groups**, date, people, checkbox, url, email, phone, files, formula, relation (one-/two-way, self), rollup, unique_id+prefix, created/edited time, property comments |
| Evolve schema | `update_data_source` (`ADD/DROP/RENAME/ALTER COLUMN`) | Enables diff-based, re-runnable migrations. Cannot create or delete the title property |
| Page layout per database | `update_data_source.page_layout` | Pinned properties, sidebar, sections, relation views |
| Views | `create_view`, `update_view` | table, board, list, calendar, timeline, gallery, form, **chart**, map, **dashboard**. Filters, sorts, group, quick filters, `"me"` filter |
| Linked views on area pages | `create_view` with `parent_page_id` | Lets area pages hold views without duplicating data |
| Dashboards | `create_view type=dashboard` + widgets via `dashboard_view_id` | Executive Dashboard |
| Database templates | `create_pages` with `as_template: true` | Can create templates. Cannot set the default template or recurrence |
| Records | `create_pages`, `update_page`, `query_data_sources` (SQL / view mode), `query_multiple_data_sources` | Upserts are done by query-then-create |
| Find / verify | `fetch`, `search` (scoped by `page_url`/`data_source_url`), `list_page_backlinks` | `fetch` returns schemas and `collection://` IDs |
| Deletion / recovery | `delete_pages`, `delete_databases`, `restore_pages`, `restore_version`, `get_version_changes` | Lets us roll back a bad build |
| Teams / users | `get_teams`, `get_users`, `get_groups` | Read-only |
| Notion Skills | `create_pages is_skill`, `upload_skill` | Can be used to publish an "Agent Guide" skill (optional) |
| Comments / suggested edits | `create_comment`, `create_suggested_edit` | Useful for human review of agent edits |
| Meetings & calendar | `create_meeting_note`, `calendar_*` | Optional integration with the Meetings database |
| DB sync | `dbsync_*` | `available_with_limit`. Requires a provider entitlement |

## Not available through MCP

- **Sharing and permissions** at the page, database, teamspace or property level, and guest invites.
- **Creating teamspaces.**
- **Database automations** and **buttons**.
- **Default template** and **recurring template** settings.
- **Sidebar placement / favorites** are possible only for the *calling user* (`update_sidebar_tabs`, `update_page_favorites`).
- **Wiki verification** (the "Verified" badge).

See `04-limitations.md` for the impact and workarounds.
