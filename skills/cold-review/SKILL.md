---
name: cold-review
description: Run an independent, zero-memory review of a proposed plan, finished code diff, or document with a fresh read-only subagent (plus optional external CLIs when enabled). Use when auditing a plan before approval, checking high-risk finished changes, running a cold review, or setting up external reviewers.
---

# Cold Review

A **cold reviewer** sees only the review packet and workspace files, never this conversation. This skill owns how reviewers are chosen, run, and reported.

When asked to enable, disable, or smoke-test external reviewers, read [references/setup.md](references/setup.md). For quantitative trading models or SQL changes, also read [references/quant-checks.md](references/quant-checks.md) and include the relevant checks under Questions.

## Steps

### 1. Build the review packet

Assemble a self-contained packet with three sections:

- **Material**: the full text under review (replace conversation-relative references like "as discussed" or "option B" with the actual content; omit credentials and your own expected verdict).
- **Context**: the workspace path and the repository files the reviewer should inspect directly.
- **Questions**: what to answer and the report language (default to the user's language).

Tell every reviewer to stay strictly read-only, never invoke skills or subagents, and cite `file:line` for every file claim.

### 2. Run the reviewers

- **Same-tool reviewer**: always start one fresh, read-only subagent of the current tool with only the packet. If no independent reviewer succeeds (for example, the host cannot start a fresh subagent and no external CLI returns a report), never substitute a self-review; write `Not independently reviewed: <reason>` at the top of the plan or report and continue.
- **External reviewers (`~/.cold-review-auto`)**: first check whether `~/.cold-review-auto` exists using a read-only file tool (treat missing or unreadable as disabled; never probe login shells or `printenv`).
  - **If `~/.cold-review-auto` does not exist**: do not invoke [scripts/cold_review.py](scripts/cold_review.py), do not run external CLIs, and do not write temporary files outside the workspace.
  - **If `~/.cold-review-auto` exists**: write the packet and report in a new temporary directory **outside the workspace**, then run the bundled runner (in the background where supported, in parallel with the same-tool subagent):

    ```bash
    python3 <skill-dir>/scripts/cold_review.py \
      --workspace <workspace-dir> \
      --packet <temp-dir>/packet.md \
      --out <temp-dir>/external.md \
      --me <claude|codex|agy|none>
    ```

    Pass `--me` naming the current host CLI (`claude`, `codex`, or `agy`), or `none` from other tools (such as GitHub Copilot). The runner skips `--me`, invokes every other installed supported CLI in parallel with hard read-only flags, stdin delivery, recursion protection (`COLD_REVIEW_ACTIVE`, exit `5`), and a 10-minute default timeout (`--timeout`). Exit codes: `0` (disabled or at least one succeeded), `1` (runtime/path error), `2` (usage error), `3` (enabled but zero reports returned), `5` (recursion blocked). Note that enabled external CLIs can read files outside the workspace directory on that machine; leave `~/.cold-review-auto` absent on machines whose content must stay with one provider.

### 3. Report separately

Wait for all started reviewers (a failed or missing CLI never blocks the others). Return:

- One report per reviewer (`same-tool subagent`, `claude`, `codex`, or `agy`), kept separate.
- Points of disagreement between reviewers, plus any skipped-self, missing, or failed CLIs.
- When acting directly for the user, give one line per finding with its reviewer and disposition (accepted, or rejected with reason), and quote blocking findings or disagreements verbatim.

## Review a proposed plan

Do not edit files or start implementation while reviewing a plan.

- **Material**: the original user request verbatim (never only a summary), and the full proposed plan.
- **Questions**: (1) Does the plan match the original user request? (2) Do referenced files, symbols, and behaviors actually exist? (3) List concrete defects with `file:line` citations, and identify any over-engineering that can be simplified or deleted.

Revise the plan for accepted findings before presenting it for user approval.

## Review finished code

- **Material**: the approved plan (or user request) verbatim, the code diff (`git diff HEAD` for uncommitted work, or `git diff <base>` for committed branch changes), and any relevant untracked new files.
- **Questions**: Does the code match the plan? Is anything missing, partly done, or unrequested? List concrete defects with `file:line` citations, plus anything that can be simplified or deleted.

Fix findings that depart from the plan and rerun project checks. Report remaining findings with recommendations and wait for the user to decide.
