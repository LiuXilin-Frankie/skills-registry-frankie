---
name: cold-review
description: Run a zero-memory review of a plan, document, prompt, or finished code change with a fresh same-tool subagent plus any extra reviewers configured in COLD_REVIEW_CLI, and return every report separately. Use when another skill calls for a cold review, after carrying out an approved non-trivial plan, or when the user asks for an independent or cold review.
---

# Cold Review

A **cold reviewer** has the material under review and none of this conversation. This skill owns how reviewers are chosen, run, and reported. The caller owns the packet: what the reviewer gets and what it is asked.

## Steps

### 1. Build the packet

Assemble a self-contained packet with three parts:

- **Material**: the full text under review, or the command that shows it (for example `git diff <base>...HEAD`).
- **Context**: the workspace path and the files the reviewer should read itself.
- **Questions**: what the reviewer must answer, and the language of its report.

Replace conversation-relative references ("as discussed", "option B") with the content itself. Leave out the conversation, your own conclusions and expected verdict, and credentials or private tokens. Tell the reviewer to stay read-only and to cite `file:line` for every claim about a file.

### 2. Choose the reviewers

- **Same-tool reviewer**: always run one fresh, read-only subagent of the current tool with only the packet. If the tool cannot start a fresh subagent, stop and tell the user. A self-review is never reported as a cold review.
- **Extra reviewers**: read the environment variable `COLD_REVIEW_CLI`, a comma-separated list with one entry per extra reviewer:

  ```text
  COLD_REVIEW_CLI="<cli>:<model>[:<effort>],<cli>:<model>[:<effort>]"
  ```

  If the variable is unset in a non-login or GUI shell, check a login shell once (for example `bash -lc 'printf %s "${COLD_REVIEW_CLI:-}"'`) before treating it as unset. A reviewer the user names in the current message counts as one more entry. An entry may name the current tool's own CLI with a different model.

  Unset or empty means no extra reviewers. Each entry sends the packet, and the files its reviewer reads, to that CLI's provider.

For each entry:

- The model is required. An entry without one is skipped, so that no reviewer runs on an unplanned default model.
- The effort is optional. If the entry sets one and the CLI cannot set it, skip the entry instead of running at another effort.
- Take the flags from the CLI's own `--help`. Run it non-interactive, stateless, and read-only, and never grant write or shell approval. For example:

  ```bash
  claude -p --no-session-persistence \
    --tools "Read,Grep,Glob" --allowedTools "Read,Grep,Glob" \
    --model <model> --effort <effort> "<packet>"
  ```

  For Codex, start from `codex exec --sandbox read-only`.

### 3. Run

Start every reviewer with the same packet, in parallel where the tool allows it. A reviewer that is skipped, or that fails (missing CLI, authentication error, timeout, empty output), does not stop the others. Done when every reviewer has returned a report or has a recorded reason for not returning one.

### 4. Report

Hand back to the calling skill:

- One report per reviewer, labelled `same-tool subagent` or `<cli>:<model>:<effort>`. Keep the reports separate.
- The points on which the reviewers disagree.
- Every skipped or failed reviewer, with the reason.

When no skill called this one, give the user one line per finding, grouped by reviewer, with your recommended disposition. Show a full report when the user asks for it.

## Review finished code against its plan

After carrying out an approved plan, review the result before reporting the work as done.

- **Material**: the approved plan, verbatim, and the command that shows the final change.
- **Questions**: Does the code do what the plan says? Is anything in the plan missing or only partly done? Does the change include anything the plan did not ask for? Which defects does the change introduce?

Fix the findings that show the code departs from the plan, and rerun the project's checks. Report the remaining findings to the user with a recommendation, and leave them unchanged until the user decides.
