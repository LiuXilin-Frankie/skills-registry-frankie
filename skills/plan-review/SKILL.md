---
name: plan-review
description: Run an independent, zero-memory review of a proposed plan against the original user request and repository files, via a native read-only subagent or opt-in cross-vendor CLI (such as Claude or Codex). Use before presenting a non-trivial or multi-file plan for user approval, or when the user asks to review, sanity-check, or cross-check a plan.
---

# Plan Review

Have a **cold reviewer**—an agent with repository read access and no memory of this conversation—audit a proposed plan before the user approves it. This skill produces findings and a revised plan only; do not edit files or start implementation.

## Steps

### 1. Build the cold review packet

Assemble a self-contained packet with three clearly separated sections, replacing any conversation-relative references ("as discussed", "option B") with explicit content:

- **Original user request**: quote the user's actual request verbatim (or faithfully with all constraints), never only the author's summary.
- **Proposed plan**: the full plan to be reviewed.
- **Files to check**: relevant repository file paths the reviewer should inspect directly.

Exclude chat history, prior rationales not in the plan, and credentials or private tokens.

### 2. Choose the reviewer backend

- **Default (safe, same-tool)**: launch a fresh, read-only native subagent with only the cold review packet and workspace path. If the current tool cannot spawn a fresh subagent, stop and tell the user; never present a self-review as a zero-memory review.
- **Opt-in cross-vendor CLI**: use an external CLI **only** when the user explicitly requests it in the current message OR has set the local environment variable `PLAN_REVIEW_CLI` (for example `claude` or `codex`) to a different vendor than the active tool. If `PLAN_REVIEW_CLI` is unset in a non-login or GUI shell, check a login shell once (for example `bash -lc 'printf %s "${PLAN_REVIEW_CLI:-}"'`) before assuming it is unset. Never invoke another vendor's CLI automatically just because it exists on `PATH`.
  - Verify the binary exists (`command -v`) and run it in a read-only, stateless mode (for example `claude -p --no-session-persistence --tools "Read,Grep,Glob" --allowedTools "Read,Grep,Glob"`, or `codex exec --sandbox read-only`). Never enable write approval.
  - On failure (missing CLI, auth error, timeout, or empty output), report the error and fall back to a native fresh subagent unless the user asked exclusively for that CLI.

### 3. Review prompt

Instruct the cold reviewer to read the listed repository files directly, stay strictly read-only, and return a complete report (not truncated to brief chat limits) answering three questions in the user's language:

1. **What problem this plan solves**: state what the plan aims to solve and check whether it matches the original user request.
2. **How it solves it**: summarize the proposed mechanism and verify that referenced files, symbols, and behaviors actually exist.
3. **Other issues**: report concrete defects with `file:line` citations, grouped into **Factual mismatches**, **Gaps / risks**, and **Simpler alternatives / suggestions**.

### 4. Report

Decide on each finding, then revise the plan for the findings you accept. Present:

- The reviewer backend that ran (for example `native read-only subagent` or `external CLI: claude`).
- The revised plan.
- One line per finding with its disposition: accepted, or rejected with the reason.
- The reviewer's own words for any finding that would block the plan.

Show the full report when the user asks for it.
