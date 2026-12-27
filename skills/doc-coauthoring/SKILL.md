---
name: doc-coauthoring
description: Restructure, consolidate, or draft a requirements, design, research-plan, or decision document from existing material without losing content. Use when asked to reorganize or clean up a document that has grown through repeated edits, merge several documents into one, or write up a specification or decision from notes and code. Not for agent instruction files, quant model documents, or handoff prompts.
---

# Doc Coauthoring

Produce a document that a **cold reader**, someone who has the document and none of this conversation, can act on. When the work starts from existing documents, every requirement in them either survives the rewrite or is reported as dropped.

Use `writing-for-agents` for skills and `AGENTS.md`, `quant-trading-model-doc` for model contracts, and `handoff-prompt` for kickoff prompts.

## Steps

### 1. Collect

Read the source material first: the existing documents, the code they describe, and the documents they link to. Identify the reader and what the reader must do with the document. Look up facts yourself. Put decisions to the user in one round, each with a recommended answer. Done when the purpose, the reader, the sources, and the open decisions are listed.

### 2. Inventory

Skip this step when there is no source document. Otherwise list every requirement, decision, formula, parameter value, unit, constraint, exception, rationale, and open question in the sources, each with its location. Keep requirements that the current code does not implement. Record a disagreement between sources as a conflict. Done when every section of every source is accounted for.

### 3. Outline

Propose the outline: each heading with one line on what it holds and which inventory items go there. Get the user's approval once. After approval, write to the end without checking in section by section.

### 4. Write

Write into the approved outline, following the project's documentation conventions and the installed Markdown rule.

- Move formulas, values, units, and boundary conditions verbatim.
- Merge only items that mean the same thing.
- Resolve a conflict only on the user's decision; otherwise list it as open.
- State each fact once and link to it from elsewhere.
- Edit the file in place with targeted edits, and keep the full text out of the reply.

### 5. Check coverage

Map every inventory item to its new location, or mark it dropped with the reason. List every change of meaning. Done when no item is unmapped.

### 6. Cold-read test

Give only the finished document and the repository path to one fresh, read-only same-tool subagent. Ask it what it would do with the document, what is ambiguous, what knowledge the document assumes, and where it contradicts itself. Fix what the test finds in one pass; any fix that changes meaning goes back to the user. If the host cannot start a fresh subagent, write `Not cold-read: <reason>` in the delivery note and continue.

### 7. Deliver

Report the file path, the coverage result (items mapped, items dropped, conflicts), the open decisions, and whether the cold-read test ran.

## Boundary

A well-organized document is not a correct one. Changes to formulas, calibration, filters, or fallback rules belong to the project's model-change workflow, not to a restructuring.
