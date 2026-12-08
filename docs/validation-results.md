# Functional Validation — 2026-12-08

The tests used 40 synthetic records, all titled `ZZ TEST …`, across 12 databases. Every expected value was checked live with rows-mode filters: a filter on the formula or rollup returns the record only when the value matches exactly. The MCP returns formula and rollup values as references, so they can't be read directly. **All synthetic records were moved to Trash after validation** (see the end of this report).

## Test fixture

| Area | Records | What they exercise |
|---|---|---|
| Organizations | Org A (Client, Active, Banking); Org B (all blanks) | Rollups, Industry Focus, blank handling |
| Opportunities | Open (100k × 0.5), Won (40k × 1), Lost (60k × 0.2), blank | Weighted Value, Open Value, Industry rollup |
| Projects | P1 Completed client engagement (2 services); P2 Active (1 service); P3 internal, no org | Invoiced, Collected, Progress, Is Delivered, Outcome Value |
| Tasks (on P2) | Done; overdue To Do; Cancelled past due; Blocked with no due date; due in future | Is Overdue, Progress |
| Invoices | Paid P1 30k; Sent overdue P1 20k; Paid P2 10k; Paid no-project 5k; Void 7k; Sent no due date 1k; Paid **no org** 2k; Draft 3k | Revenue aggregation, receivables, overdue |
| Agreement | SOW on P1 (INV-1, INV-2) | Invoiced to Date |
| Meetings | 2026-12-01 and 2026-10-01 on Org A | Last Interaction (latest date) |
| Knowledge | Methodology (published, stale); Reusable Asset (draft); Evergreen; Never reviewed; Blank cycle | Freshness, evidence counts |
| Outcomes / Content | 1 measured outcome; case study approved / unapproved | Outcomes Documented, Case Studies |
| Services | S1 claims Standardized; S2 claims Custom; S3 blank | Evidence Maturity, Maturity Check |
| Goals | Normal; no target; no baseline; decreasing metric | Progress edge cases |

## Results

| # | Check | Expected | Result |
|---|---|---|---|
| 1 | Org A Lifetime Revenue (Paid only, Void/Draft/Sent excluded) | 45,000 | ✅ |
| 2 | Org A Weighted Pipeline (open deals only) | 50,000 | ✅ |
| 3 | Org A Active Projects / Last Interaction / Industry Focus | 1 / 2026-12-01 / Primary | ✅ |
| 4 | Org B (blanks): Industry Focus empty, rollups 0 | empty / 0 / 0 | ✅ |
| 5 | Open Value is 0 for Won / Lost / blank deals; 50,000 for open | as stated | ✅ |
| 6 | Weighted Value: 50,000 (open), 12,000 (lost); blank deal reads 0, not empty | as stated | ✅ |
| 7 | Opportunity Industry rolls up from Organization | Banking | ✅ |
| 8 | P1 Collected 30,000; Is Delivered 1; Outcome Value 100,000 | as stated | ✅ |
| 9 | P2 Collected 12,000 (includes the org-less invoice); Is Active 1 | as stated | ✅ |
| 10 | Internal and active projects have Is Delivered = 0 | P2, P3 | ✅ |
| 11 | Task Is Overdue: only the past-due open task (not Done, Cancelled, no-date or future) | 1 task | ✅ |
| 12 | Invoice Is Overdue: only Sent + past due (not the Sent invoice with no due date) | INV-2 | ✅ |
| 13 | Agreement Invoiced to Date | 50,000 | ✅ |
| 14 | Goal Progress: 0.25; no target → 0; no baseline → 0.5; decreasing metric → 0.5 | as stated | ✅ |
| 15 | S1 evidence: Delivered 1, Revenue 42,000, Outcomes 1, Methodologies 1, Reusable Assets 0 (draft excluded), Case Studies 1 (unapproved excluded), Weighted Pipeline 50,000 | as stated | ✅ |
| 16 | S1 claims Standardized with Custom evidence | Maturity Check = "Blocked: Insufficient Evidence" | ✅ |
| 17 | S2 Custom claim with Custom evidence; Review Cycle None | "Supported"; Freshness "Evergreen" | ✅ |
| 18 | S3 blank | "Not Assessed"; Evidence "Emerging"; "Never Reviewed" | ✅ |
| 19 | Knowledge Freshness: Stale / Current / Evergreen / Never Reviewed / blank cycle → Never Reviewed | as stated | ✅ |
| 20 | Invoices and Agreements live under HQ › System › Restricted | ancestor path | ✅ |
| 21 | Title lookup returns exactly one row per synthetic record; `plan_upsert` re-run against live rows → 0 creates, 3 updates | as stated | ✅ |

## Defects found and fixed

| # | Defect | Impact | Fix (live and in YAML) | Re-verified |
|---|---|---|---|---|
| D1 | Dashboard **Weighted Pipeline** summed `Weighted Value` over every deal, including Won and Lost | Overstated: 102,000 vs a true 50,000 | Now sums `Open Value` (zero for closed deals) | config |
| D2 | Dashboard **Open Pipeline** summed `Open Value`, which is already weighted, while its caption said "unweighted" | Understated: 50,000 vs a true 100,000 | Now `Estimated Value` where Stage ≠ Complete | config |
| D3 | Org and Service rollup named "Open Pipeline" actually held weighted value | Misread in Client Health and Maturity Evidence | Renamed **Weighted Pipeline** on both | ✅ |
| D4 | Project **Invoiced** and Agreement **Invoiced to Date** included Void and Draft invoices | P2 showed 23,000 vs 13,000 actually billed | New invoice formula `Billed Amount` (Sent + Paid); both rollups now use it | ✅ 50,000 / 13,000 |
| D5 | Project **Progress** counted Cancelled tasks in the denominator | P2 showed 0.20 vs 0.25 | `Is Done` returns empty for Cancelled, so the average skips them | ✅ 0.25 |
| D6 | View filters on formula properties are silently dropped by the view DSL | Overdue views showed every row | Views filter on `Due Date` + Status; validator rejects formula filters | ✅ |

## Revenue aggregation: what adds up and what doesn't

- **Company total collected** = sum of invoice `Paid Amount` = 47,000. This is the only figure that is always complete.
- **By client** (`Lifetime Revenue`) is additive across clients, *provided each invoice has exactly one Organization*. The org-less test invoice (2,000) appeared under its project but not under any client. **Rule:** Organization is required on every invoice. The Phase 4 invoice template pre-fills it, and the weekly review checks for blanks.
- **By project** (`Collected`) excludes invoices without a project, such as retainers (5,000 here). That is correct, but project totals are not a company total.
- **By service** (`Attributed Revenue`, renamed from `Revenue Collected` on 2026-12-08) is *attribution*, not a split. A project delivering two offerings counts in full under each (S1 42,000 + S2 30,000 = 72,000 > 42,000 project revenue). Never sum it across services. No dashboard widget does.

## Confidentiality and permission boundaries

- ✅ Restricted data (Invoices, Agreements) sits under System › Restricted. Linked views and dashboard widgets enforce the source database's permissions.
- ⚠️ **Needs a second account to verify (Phase 5).** Organization and Project pages roll up restricted invoice amounts (Lifetime Revenue, Invoiced, Collected) and hold relations to restricted pages. Notion should hide pages a viewer can't access and leave them out of rollups, but this MCP connection has full access, so it can't show what a member without Restricted access sees. Check with a test member before inviting anyone. If the amounts leak, move those rollups off the shared databases.
- The `Confidentiality` property is a label, not enforcement. Synthetic invoices left it blank. Phase 4 templates pre-set Restricted on Invoices and Agreements.

## Side effects to know about

- **Record ID counters advanced.** Unique-ID counters don't reset after deletion, so the first real organization will be `DA-ORG-3`, the first real invoice `DA-INV-9`, and so on. IDs stay unique, and the gaps are harmless.
- Dashboard numbers can't be read through MCP (chart aggregates aren't exposed). D1 and D2 were verified from the per-row values above, and the widget configs were corrected. Glance at the two numbers once real data is in.

## Cleanup

All 40 `ZZ TEST` pages moved to Trash (restorable for 30 days). A post-cleanup workspace search for `ZZ TEST` returned 0 results.
