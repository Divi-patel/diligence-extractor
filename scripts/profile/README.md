# scripts/profile — Asset profile assembler (planned)

Combines outputs from [`../pdf/`](../pdf/) and [`../tabular/`](../tabular/) into a single per-asset deliverable: `outputs/<asset>/asset_profile.md`.

## Status

**Not yet implemented.** Folder placeholder. The profile **schema** lives in [`../../docs/asset_profile_schema.md`](../../docs/asset_profile_schema.md) and is the design target this module builds toward.

## What it should do

For each `<asset>` in `data/`:

1. **Read the navigator inventory** from `outputs/<asset>/catalog/` and `outputs/<asset>/navigation.md` (produced by [`../navigator/`](../navigator/))
2. **Read PDF extractions** from `outputs/<asset>/extraction/pdfs/` (produced by the pdf pipeline)
3. **Read tabular extractions** from `outputs/<asset>/extraction/tabular/` (produced by the tabular pipeline)
4. **Resolve entities** — match plant/operator/counterparty names across documents (internal-only; not connected to renewablesinfo public-data IDs)
5. **Assemble** the profile per the schema
6. **Tag every fact with provenance** — source doc / page / cell — so reviewers can trace any number back to its origin
7. **Flag gaps** — what's missing or unclear; what needs another document or data source

## Output shape (per `asset_profile_schema.md`)

```
outputs/<asset>/
├── navigation.md          # from scripts/navigator/
├── catalog/               # files.jsonl + summary.json from scripts/navigator/
├── extraction/
│   ├── pdfs/              # pipeline-converted markdown (from scripts/pdf)
│   └── tabular/           # parsed Excel/CSV (from scripts/tabular)
└── asset_profile.md       # the deliverable
```

The asset profile is the **only artifact a reviewer needs to read** to understand what the diligence data room says about an asset — with every claim traceable back to a source.
