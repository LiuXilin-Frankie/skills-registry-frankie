---
name: plan-review
description: Run an independent, zero-memory review of a proposed plan against the original user request and repository files. Use before presenting a non-trivial or multi-file plan for user approval, or when the user asks to review, sanity-check, or cross-check a plan.
---

# Plan Review

Have cold reviewers, agents with repository read access and no memory of this conversation, audit a proposed plan before the user approves it. This skill produces findings and a revised plan only; do not edit files or start implementation.

## Steps

### 1. Build the plan review packet

Assemble the material and context for the [`cold-review` skill](../cold-review/SKILL.md) in three clearly separated sections:

- **Original user request**: quote the user's actual request verbatim (or faithfully with all constraints), never only the author's summary.
- **Proposed plan**: the full plan to be reviewed.
- **Files to check**: relevant repository file paths the reviewer should inspect directly.

### 2. Run the cold review

Follow the `cold-review` skill with that packet. Ask each reviewer for a complete report in the user's language that answers three questions:

1. **What problem this plan solves**: state what the plan aims to solve and check whether it matches the original user request.
2. **How it solves it**: summarize the proposed mechanism and verify that referenced files, symbols, and behaviors actually exist.
3. **Other issues**: report concrete defects with `file:line` citations, grouped into **Factual mismatches**, **Gaps / risks**, and **Simpler alternatives / suggestions**.

### 3. Revise the plan and report

Decide on each finding, then revise the plan for the findings you accept. Present:

- The reviewers that ran, and any that were skipped or failed.
- The revised plan.
- One line per finding with its reviewer and its disposition: accepted, or rejected with the reason.
- The reviewer's own words for any finding that would block the plan, and for any point on which reviewers disagree.

Show a full report when the user asks for it.
