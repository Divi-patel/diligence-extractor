# scripts/tabular — Excel / CSV ingestion (planned)

Sister module to [`../pdf/`](../pdf/). Handles the **born-structured** dimension of diligence data: spreadsheets, CSVs, and any tabular files the seller provides in the data room.

## Status

**Not yet implemented.** Folder placeholder — module shape and scope live in [`../../docs/architecture.md`](../../docs/architecture.md) and [`../../docs/asset_profile_schema.md`](../../docs/asset_profile_schema.md).

## Source inventory done — read this first

Before designing this module, read [`../../docs/tabular_data_inventory.md`](../../docs/tabular_data_inventory.md). The Lockport data room has been catalogued (760+ Excel files): high-value sources identified (MOR Excel, GADS Rollup, DMNC, Trial Balances, Index), modeling-input gaps from the renewablesinfo profile mapped to specific files, and Python recipes provided for the highest-leverage computations.

The inventory tells you **what to build first**: index file → navigation.md, then MOR ingestor (heat rate), then GADS Rollup ingestor (EFORd), then DMNC, then Trial Balances. Daily logs and spare parts are deferrable.

## What it should do

For each Excel / CSV file in `data/<asset>/`:

1. **Inventory** — map each workbook's sheets, named ranges, and data shapes (a structured analog of `pdf/triage.py`)
2. **Parse** — read with `openpyxl` / `pandas` honoring formulas, merged cells, header detection
3. **Normalize** — extract logical tables (financial model assumptions, capacity tables, generation history) into typed dataframes
4. **Validate** — schema check against expected column types and sanity-check numeric ranges
5. **Store** — write to `outputs/<asset>/extraction/tabular/` as parquet + a manifest entry

## Why this is a separate module from `pdf/`

| Aspect | PDF | Tabular |
|---|---|---|
| Source | unstructured documents | already-structured workbooks |
| Tooling | markitdown, docling, OCR | openpyxl, pandas, duckdb |
| Failure modes | layout, OCR, watermarks | schema drift, units, encoding, merged cells |
| Output | Markdown chunks | parquet tables + JSON manifest |

Both feed into the same downstream artifact (`outputs/<asset>/asset_profile.md`), but the extraction stack is genuinely different.

## When to start building this

Currently the seller-provided Excel files in `data/lockport/` haven't been catalogued. First task when this module gets prioritized: inventory all `*.xlsx` / `*.xls` / `*.csv` files in the three asset folders to understand the shape of the work.
