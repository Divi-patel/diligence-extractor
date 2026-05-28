# `docs/discussions/`

> **What this folder is:** a working space for open exploration of concepts, strategies, product framing, and architecture choices before they become plans, ADRs, or methodology.
>
> **What it is not:** a committed roadmap or durable methodology guide. Roadmaps live in `docs/plans/`; reusable methodology lives in `docs/learning_logs/`; decisions live in future `docs/adr/` or `docs/decisions/`; implementation details live near code.

## Why This Folder Exists

Some project questions need thinking before implementation. For this repo, the most important ones are not just technical. They are strategic:

- Should this become a broad document-AI product or a narrow energy-diligence system?
- What is generic infrastructure, and what is asset-class-specific judgment?
- When is RAG enough, and when do we need structured extraction?
- How do we keep model-facing outputs evidence-backed instead of plausible-looking?

Those questions should not live only in chat. They should be written down while still raw, with open questions and unresolved tensions visible.

## Discussion Doc Shape

A good discussion doc usually includes:

- **Status:** open, reference, graduated, or rejected.
- **Prompt:** what question triggered the discussion.
- **Starting viewpoint:** the user's current intuition, bias, or hypothesis.
- **Response / critique:** the assistant's view, including where it agrees, disagrees, or reframes the question.
- **Position:** the current working view.
- **Argument:** where the idea is right, where it is risky, and what would change our mind.
- **Techniques / references:** relevant tools, papers, protocols, or frameworks.
- **Implications:** how this would affect this repo.
- **Open questions:** what we do not know yet.
- **Graduation path:** what would move this into a plan, ADR, or methodology.

The doc does not need to resolve its own questions. It should make the questions sharper.

When a discussion becomes a reusable lesson, graduate the lesson into `docs/learning_logs/` and leave the discussion as the historical conversation record. For example, the industry-first vs use-case-first discussion now feeds the diligence-extractor mental-model learning logs.

## Current Discussion Docs

| # | Topic | Status |
|---:|---|---|
| 01 | Industry-first vs use-case-first AI extraction strategy | Open |
