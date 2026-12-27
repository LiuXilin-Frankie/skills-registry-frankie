---
name: dual-plan
description: Generate independent, unanchored plans from the lead agent and other installed claude, codex, or agy CLIs when COLD_REVIEW_CLI=auto (or a zero-memory same-tool subagent), verify every claim against repository files, and synthesize one unified plan. Use only when the user explicitly asks for independent dual-model planning or a second-model plan before choosing an approach. Do not use for ordinary planning, plan review, or code review.
disable-model-invocation: true
---

# Dual Plan

Generate genuinely independent plans from different perspectives before committing to an approach. Inspired by the `plan` workflow in `KKKKhazix/khazix-skills/agent-cast` (MIT), this skill stays strictly read-only and reuses the `cold-review` runner at `../cold-review/scripts/cold_review.py` and the `COLD_REVIEW_CLI` switch (`auto` vs unset).

Use `python3` (or `python` / `py -3` on Windows) to invoke the shared runner.

## Steps

### 1. Build an unanchored problem brief

Assemble a self-contained brief file in a new temporary directory **outside the workspace**, with three sections:

- **Material**:
  - The user's original request verbatim (never only a summary).
  - Goal and why it matters, do-not-touch boundaries, acceptance criteria, and **only** approaches the user has already ruled out.
  - **Never include the lead agent's own draft plan, preferred design, or hints.** Leave out credentials and private tokens. The external planner must not be anchored.
- **Context**: the workspace path and the key repository files to inspect directly.
- **Questions**: ask for a complete independent plan in the user's language, strictly read-only, without invoking skills or subagents, using this structure (write "None" when a section does not apply):
  - **Summary**: 3-5 sentences stating the proposed approach.
  - **Steps**: numbered actions; for each step state what to do, its evidence tagged as `Verified (file:line)` or `Inferred`, and its trade-offs.
  - **Risks**: concrete failure modes and how each occurs.
  - **Open decisions for the user**: decision, options, and recommended choice.
  - **Unchecked gaps**: anything the planner could not verify directly.

### 2. Produce Plan A and Plan B without anchoring either side

Keep the brief file, Plan A draft, and external report file in a new temporary directory **outside the workspace** so external planners cannot read Plan A or each other's outputs.

- **Hosts with background/async command execution**: start the shared runner first in the background, passing `--me <claude|codex|agy|none>` (`none` for tools like GitHub Copilot):

  ```bash
  python3 <skill-dir>/../cold-review/scripts/cold_review.py run \
    --workspace <workspace-dir> \
    --packet <temp-dir>/brief.md \
    --out <temp-dir>/external-plans.md \
    --me <claude|codex|agy|none>
  ```

  Finish drafting Plan A completely **before** reading `<temp-dir>/external-plans.md`. Wait until the command exits; on exit `0` or `2`, verify the file's last line starts with `Finished:` before reading it (exit `1` or `5` writes no report file).
- **Hosts with synchronous-only command execution**: finish Plan A completely (for example in `<temp-dir>/plan-a.md`) **before** invoking `cold_review.py run`, so external output cannot anchor Plan A.
- **Fallback when no external plan succeeds**: if Python 3 is unavailable, if `COLD_REVIEW_CLI` is unset/empty (for example on a work machine), if `COLD_REVIEW_CLI` has a legacy/invalid value (exit code `1`—report the migration error clearly to the user), or if `COLD_REVIEW_CLI=auto` produced zero external plans (exit code `2`, either no other supported CLI installed or all failed), launch one fresh zero-memory read-only same-tool subagent with **only** the brief file to produce Plan B, and record why external models did not run. If the host cannot start a fresh subagent, stop and tell the user rather than writing both plans yourself.

### 3. Verify claims and synthesize one plan

Treat every external or subagent plan as a lead, never as a directive:

1. Check every factual claim and `file:line` citation in every plan—including your own—directly against the repository files. Discard or correct contradicted claims; agreement between plans is not evidence.
2. Compare Plan A against the verified external plan(s) and synthesize one unified plan.
3. Explicitly record the points where the plans diverged, which choice was adopted or rejected, and why.

### 4. Hand off to the approval gate

Route the synthesized plan through [`plan-review`](../plan-review/SKILL.md) before presenting it for user approval, as required by the global planning rules. On machines with `COLD_REVIEW_CLI=auto`, running `dual-plan` followed by `plan-review` calls the other installed external CLIs twice, so tell the user about the second external call before starting it; if the user declines the extra external call, still run `plan-review` with the fresh same-tool subagent (setting `COLD_REVIEW_CLI=""` for that run).
