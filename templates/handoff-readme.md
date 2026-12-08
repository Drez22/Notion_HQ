# Drezdan Analytics OS — Context Ingestion Pack

Reference files for compiling business context into seed files that load into the Notion operating system. Generated from the repository (`python3 scripts/schema_tool.py handoff`); regenerate after any schema change.

| File | What it is | Authority |
|---|---|---|
| `01-context-ingestion-spec.md` | File format, required properties, accepted values, upsert keys, relationship resolution, per-database reference | **Start here** |
| `02-database-schema.yaml` | The authoritative schema: every database, property, option, relation, formula and rollup | Source of truth |
| `03-data-model-reference.md` | The same schema rendered as readable tables | Rendered from 02 |
| `04-ingest-rules.yaml` | Machine-readable ingestion rules (keys, required fields, formats) used by the validator | Source of truth |
| `05-approved-service-offerings.yaml` | The 20 approved service offerings. The catalog is closed: ingestion can update these, not add new ones | Approved |
| `06-governance-and-conventions.md` | Naming, confidentiality levels, access gate, agent rules | Approved |
| `07-maturity-evidence-criteria.md` | Maturity stages, evidence gates and exact formulas | Extracted from 02 and 08 |
| `08-service-model-and-taxonomy.md` | Service lines, offerings, industries, engagement and pricing models | Approved |

## Rules for compiling context

1. **Only sourced facts.** Every value must trace to a real source (Sheets, Drive, contracts, invoices, email, the founder). If unknown, leave the field out. No estimates presented as facts, no example or placeholder records.
2. **Exact vocabulary.** Use the exact property names and option values in `01`. Anything else is rejected.
3. **One file per database**, named `NN-<database>.yaml`, in the format shown in `01` § File structure.
4. **Links by title.** Refer to related records by their exact title (e.g. `Organization: [Acme Lending LLC]`).
5. **No secrets.** No passwords, API keys or tokens anywhere. No client data a client hasn't authorized us to hold.
6. **Revenue is never allocated** across service offerings. Record amounts on invoices and agreements only.
7. **Goals periods** are `FY2024`, `2025-H1` or `2026-Q3` for any year.

## Handling the files

The completed seed files contain financial, contractual, contact and client information. Keep them in `ingest/` inside the repository, which Git ignores, or in a private Drive folder. Never commit or share them. Run the validator before anything is loaded:

```
python3 scripts/schema_tool.py ingest-validate ingest/
```
