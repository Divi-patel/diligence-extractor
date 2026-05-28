# Curated Reference Map

This page collects short external references for diligence-extractor methodology. These are pointers, not authority for any specific deal finding. Deal findings must come from the data room or reviewed downstream sources.

## Document Parsing And OCR

| Reference | Why it matters here |
|---|---|
| [Docling documentation](https://docling-project.github.io/docling/) | Local document conversion, advanced PDF understanding, reading order, table structure, OCR support, and structured exports. Useful as a local-first parsing backbone candidate. |
| [Docling full-page OCR example](https://docling-project.github.io/docling/examples/full_page_ocr/) | Useful when scanned pages need explicit OCR routing instead of native text extraction. |
| [Mistral OCR processor](https://docs.mistral.ai/capabilities/OCR/basic_ocr) | Reference point for OCR APIs that return page markdown, table/image metadata, page dimensions, and optional confidence scores. |

## Structured Extraction

| Reference | Why it matters here |
|---|---|
| [OpenAI Structured Outputs](https://platform.openai.com/docs/guides/structured-outputs) | Useful for schema-constrained extraction once sources are selected and provenance is attached. |

Structured outputs should constrain field shape. They do not solve source selection, OCR quality, evidence of absence, or source-page validation.

## Tool Protocols And Agents

| Reference | Why it matters here |
|---|---|
| [Model Context Protocol specification](https://modelcontextprotocol.io/specification/2024-11-05/basic) | Useful reference for how models can interact with tools, prompts, and resources through explicit protocol layers. |

For confidential diligence, tool protocols should be paired with permissions, named workflows, audit logs, and clear "do not auto-write" boundaries.

## Repo References

| Local reference | Why it matters |
|---|---|
| [Industry-first vs use-case-first discussion](../../discussions/01_industry_vs_use_case_first_extraction.md) | Strategic foundation for use-case-first, platform-second extraction. |
| [Framework north star](../../plans/framework_north_star.md) | Long-horizon view of inventory, extraction, entity resolution, knowledge representation, and investigation workflow. |
| [Navigator architecture](../../navigator_architecture.md) | Current implementation boundary for inventory, search, OCR, evidence, and model-facing outputs. |
| [PDF nuances](../../nuances.md) | Real PDF conversion failure-mode catalog. |
| [Lockport OCR quality audit](../../findings/lockport/04_ltsa_ocr_quality_audit.md) | OCR quality labels that protect Phase 4 findings. |
| [Lockport LTSA contract-stack assessment](../../findings/lockport/05_ltsa_contract_stack_assessment.md) | First contract-stack case study for model-facing diligence output. |
