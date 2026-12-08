# ingest/

**Everything in this folder except this README is git-ignored.** Seed files hold financial, contractual, contact and client data: never commit or share them.

Structured seed files for loading real company context into Notion. Format, required properties, accepted values, upsert keys and relationship resolution: `docs/09-context-ingestion-spec.md`.

Validate before loading:

```bash
python3 scripts/schema_tool.py ingest-validate ingest/
```

Only real, sourced facts. Leave unknown fields out. No credentials, no unauthorized client data.
