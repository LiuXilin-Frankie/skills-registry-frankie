---
name: dual-plan
description: Run a two-round independent planning workflow (unanchored plans followed by anonymized cross-critique), verify every claim against repository files, and synthesize one unified plan. Invoke manually when the user explicitly asks for independent dual-model planning before choosing an approach.
disable-model-invocation: true
---

# Dual Plan

Generate genuinely independent plans, stress-test them through anonymized cross-critique, and synthesize one verified plan before committing to an approach. Inspired by the `plan` workflow in `KKKKhazix/khazix-skills/agent-cast` (MIT) and the anonymized peer-review stage in `karpathy/llm-council`, this skill stays strictly read-only, runs **exactly two rounds** (minimum 2, maximum 2: never skip Round 2 and never start Round 3), and reuses [../cold-review/scripts/cold_review.py](../cold-review/scripts/cold_review.py) controlled by `~/.cold-review-auto` (see [../cold-review/references/setup.md](../cold-review/references/setup.md)).

## Dispatch rule

Check once whether `~/.cold-review-auto` exists as a regular file using a read-only file tool (treat missing, non-file, or unreadable as disabled; never probe login shells or `printenv`), then apply the same rule to Round 1 and Round 2:

- **If `~/.cold-review-auto` is absent** (for example on a work machine): do not invoke `cold_review.py`, do not run external CLIs, and do not write temporary files outside the workspace. In each round, finish the lead agent's own output completely and launch one **new** fresh zero-memory read-only same-tool subagent with **only** that round's packet (never reuse the Round 1 subagent for Round 2).
- **If `~/.cold-review-auto` exists**: create one temporary directory **outside the workspace** for this run so packet, lead-draft, and external-report paths stay outside the workspace and undisclosed to external reviewers. Run each round with:

  ```bash
  python3 <skill-dir>/../cold-review/scripts/cold_review.py \
    --workspace <workspace-dir> \
    --packet <temp-dir>/<round-packet>.md \
    --out <temp-dir>/<round-out>.md \
    --me <claude|codex|agy|none>
  ```

  - On hosts with background execution, start the runner in the background first, finish the lead agent's own output for that round completely, wait until the runner exits, and (on exit `0` or `3`) verify the output file's last line starts with `Finished:` before reading it.
  - On synchronous-only hosts, finish the lead agent's own output for that round completely before running `cold_review.py`, then verify `Finished:` (on exit `0` or `3`) before reading the output file.
  - **Recursion guard (exit `5`)**: stop immediately; never fall back to a subagent.
  - **Fallback**: if `cold_review.py` exits non-zero (other than `5`), returns zero succeeded external reports, or Python 3 is unavailable, launch one **new** fresh zero-memory read-only same-tool subagent with **only** that round's packet and record why external CLIs did not run.

If either Round 1 or Round 2 cannot obtain an independent external or fresh-subagent response, **stop and tell the user** rather than writing both sides yourself or skipping Round 2.

## Steps

### 1. Build an unanchored Round 1 brief

Assemble a self-contained brief (`<temp-dir>/round1-brief.md` when external CLIs are enabled) with three sections:

- **Material**:
  - The user's original request verbatim (never only a summary).
  - Goal, do-not-touch boundaries, acceptance criteria, and **only** approaches the user has already ruled out.
  - **Never include the lead agent's own draft plan, preferred design, or hints.** Omit credentials and private tokens.
- **Context**: the workspace path and key repository files to inspect directly.
- **Questions**: ask for a concise, complete independent plan in the user's language, strictly read-only, without invoking skills or subagents, using this structure (write "None" when a section does not apply):
  - **Summary**: 3-5 sentences stating the proposed approach.
  - **Steps**: numbered actions; for each step state what to do, its evidence tagged `Verified (file:line)` or `Inferred`, and its trade-offs.
  - **Risks**: concrete failure modes and how each occurs.
  - **Open decisions for the user**: decision, options, and recommended choice.
  - **Unchecked gaps**: anything the planner could not verify directly.

### 2. Round 1: Produce independent plans without anchoring

Dispatch Round 1 using the dispatch rule (`round1-brief.md` -> `round1-external.md` when external CLIs are enabled). Finish the lead agent's own independent plan completely **before** reading any external or subagent plan.

Do not advance to Round 2 until at least two independent Round 1 plans exist (the lead agent's plan plus at least one succeeded external CLI or fresh subagent plan).

### 3. Round 2: Run anonymized cross-critique

Always run Round 2, even if the Round 1 plans appear similar. Never start a third round after Round 2.

1. **Anonymize every Round 1 plan**: collect the lead agent's plan and each succeeded external/subagent plan body verbatim. Strip runner headers and footers (including `Finished:`), reviewer names, timings, failed-CLI notices, and any source-attributing author, model, tool, or temp-path references while preserving technical references inside the plan body. Assign neutral labels (`Plan 1`, `Plan 2`, ...), placing them in a neutral order so the lead agent's plan is not always `Plan 1`. Keep the `Plan N -> source` mapping only in your private working notes; **never** put it in the Round 2 packet.
2. **Build the Round 2 critique packet** (`<temp-dir>/round2-critique.md` when external CLIs are enabled) with three sections:
   - **Material**: the original Round 1 `Material` section verbatim, followed by all anonymized Round 1 plans (`Plan 1`, `Plan 2`, ...).
   - **Context**: the workspace path and key repository files to inspect directly.
   - **Questions**: ask for an independent, strictly read-only cross-critique in the user's language, without invoking skills or subagents, using this structure (write "None" when a section does not apply):
     - **Per-plan critique**: for each `Plan N`, check its claims against repository files; list concrete defects, missing edge cases, and over-engineering with `file:line` citations, plus what `Plan N` gets right. Challenge weak assumptions directly rather than deferring to agreement.
     - **Cross-plan comparison**: the strongest verified ideas to combine across plans and where plans genuinely conflict.
     - **Unresolved decisions for the user**: trade-offs that repository evidence alone cannot settle, with options and a recommended choice.
     - **Unchecked gaps**: anything the critic could not verify directly.
3. **Dispatch Round 2** using the dispatch rule (`round2-critique.md` -> `round2-external.md` when external CLIs are enabled). Finish the lead agent's own repository-backed critique of every Round 1 plan **before** reading any external or subagent Round 2 output.

### 4. Verify claims and synthesize one plan

Treat every Round 1 plan and Round 2 critique as a lead, never as a directive:

1. Check every factual claim and `file:line` citation from both rounds—including your own—directly against repository files. Discard or correct contradicted claims; agreement across plans or critics is not evidence.
2. Synthesize one unified plan combining the strongest verified elements across the Round 1 plans and Round 2 critiques.
3. Explicitly record the `Plan N -> source` mapping, major Round 1 divergences, and each key Round 2 critique adopted or rejected and why.

### 5. Present for user approval

Present the synthesized plan, the `Plan N -> source` mapping, verified divergences and Round 2 dispositions, and which planners/critics ran (or failed/fell back) in Round 1 and Round 2 directly to the user for approval. The verified two-round dual-plan synthesis counts as the plan-stage independent review; finished code changes still follow the global diff-review rule.
