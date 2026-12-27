---
name: dual-plan
description: Generate independent, unanchored plans from two perspectives, verify every claim against repository files, and synthesize one unified plan. Invoke manually when the user explicitly asks for independent dual-model planning before choosing an approach.
disable-model-invocation: true
---

# Dual Plan

Generate genuinely independent plans from different perspectives before committing to an approach. Inspired by the `plan` workflow in `KKKKhazix/khazix-skills/agent-cast` (MIT), this skill stays strictly read-only and reuses the shared runner at [../cold-review/scripts/cold_review.py](../cold-review/scripts/cold_review.py) controlled by `~/.cold-review-auto` (see [../cold-review/references/setup.md](../cold-review/references/setup.md)).

## Steps

### 1. Build an unanchored problem brief

Assemble a self-contained brief with three sections:

- **Material**:
  - The user's original request verbatim (never only a summary).
  - Goal, do-not-touch boundaries, acceptance criteria, and **only** approaches the user has already ruled out.
  - **Never include the lead agent's own draft plan, preferred design, or hints.** Omit credentials and private tokens.
- **Context**: the workspace path and key repository files to inspect directly.
- **Questions**: ask for a complete independent plan in the user's language, strictly read-only, without invoking skills or subagents, using this structure (write "None" when a section does not apply):
  - **Summary**: 3-5 sentences stating the proposed approach.
  - **Steps**: numbered actions; for each step state what to do, its evidence tagged `Verified (file:line)` or `Inferred`, and its trade-offs.
  - **Risks**: concrete failure modes and how each occurs.
  - **Open decisions for the user**: decision, options, and recommended choice.
  - **Unchecked gaps**: anything the planner could not verify directly.

### 2. Produce Plan A and Plan B without anchoring either side

First check whether `~/.cold-review-auto` exists using a read-only file tool (treat missing or unreadable as disabled; never probe login shells or `printenv`).

- **If `~/.cold-review-auto` does not exist** (for example on a work machine): do not invoke `cold_review.py`, do not run external CLIs, and do not write temporary files outside the workspace. Finish Plan A completely, and launch one fresh zero-memory read-only same-tool subagent with **only** the problem brief to produce Plan B.
- **If `~/.cold-review-auto` exists**: keep the brief file, Plan A draft, and external report file in a new temporary directory **outside the workspace** so Plan A and external report paths are not placed inside the workspace or disclosed to external planners.
  - On hosts with background execution, start the shared runner first in the background, passing `--me <claude|codex|agy|none>`, and finish Plan A completely **before** reading `<temp-dir>/external-plans.md`:

    ```bash
    python3 <skill-dir>/../cold-review/scripts/cold_review.py \
      --workspace <workspace-dir> \
      --packet <temp-dir>/brief.md \
      --out <temp-dir>/external-plans.md \
      --me <claude|codex|agy|none>
    ```

    Wait until it exits; on exit `0` or `3`, verify the file's last line starts with `Finished:` before reading it.
  - On synchronous-only hosts, finish Plan A completely **before** running `cold_review.py`.
  - **Fallback**: if `cold_review.py` exits non-zero (for example exit `3` when no other CLI succeeded) or Python 3 is unavailable, launch one fresh zero-memory read-only same-tool subagent with **only** the brief to produce Plan B and record why external CLIs did not run.

If the host cannot start a fresh subagent when falling back, stop and tell the user rather than writing both plans yourself.

### 3. Verify claims and synthesize one plan

Treat every external or subagent plan as a lead, never as a directive:

1. Check every factual claim and `file:line` citation in every plan—including your own—directly against repository files. Discard or correct contradicted claims; agreement between plans is not evidence.
2. Compare Plan A against the verified external/subagent plan(s) and synthesize one unified plan.
3. Explicitly record the points where the plans diverged, which choice was adopted or rejected, and why.

### 4. Present for user approval

Present the synthesized plan, its verified divergences, and the planners that ran directly to the user for approval. The verified dual-plan synthesis counts as the plan-stage independent review; finished code changes still follow the global diff-review rule.
