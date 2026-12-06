---
name: cold-review
description: Run a zero-memory review of a plan, document, prompt, or finished code change with a fresh same-tool subagent plus any extra reviewers configured in COLD_REVIEW_CLI, and return every report separately. Use when another skill calls for a cold review, after carrying out an approved non-trivial or multi-file plan, when the user asks for an independent or cold review, or when the user asks to set up, change, or test the reviewers.
---

# Cold Review

A **cold reviewer** has the material under review and none of this conversation. This skill owns how reviewers are chosen, run, and reported. The caller owns the packet: what the reviewer gets and what it is asked.

## Steps

### 1. Build the review packet

Assemble a self-contained packet with three parts:

- **Material**: the full text under review. For a code change, include the diff text itself, because a reviewer without a shell cannot run a command. `git diff <base>` covers committed and uncommitted changes to tracked files; add the content of new untracked files.
- **Context**: the workspace path and the files the reviewer should read itself.
- **Questions**: what the reviewer must answer, and the language of its report. Default to the user's language.

Replace conversation-relative references ("as discussed", "option B") with the content itself. Leave out the conversation, your own conclusions and expected verdict, and credentials or private tokens. Tell the reviewer to stay read-only and to cite `file:line` for every claim about a file.

### 2. Choose the reviewers

- **Same-tool reviewer**: always run one fresh, read-only subagent of the current tool with only the packet. If the tool cannot start a fresh subagent, stop and tell the user that the review has not run. Never review the material yourself instead. The calling work continues only when the user says so.
- **Extra reviewers**: read the environment variable `COLD_REVIEW_CLI`, a comma-separated list with one entry per extra reviewer:

  ```text
  COLD_REVIEW_CLI="<cli>:<model>[:<effort>],<cli>:<model>[:<effort>]"
  ```

  If the variable is unset in a non-login or GUI shell, check a login shell once (for example `bash -lc 'printf %s "${COLD_REVIEW_CLI:-}"'`) before treating it as unset. An entry may name the current tool's own CLI with a different model.

  Unset or empty means no extra reviewers. Each entry sends the packet, and the files its reviewer reads, to that CLI's provider. To set or test the variable, see [Set up and check the reviewers](#set-up-and-check-the-reviewers).

For each entry:

- The model is required. Skip an entry without a model, because a default model brings unplanned cost.
- The effort is optional. If the entry sets an effort that the CLI cannot set or does not accept, skip the entry instead of running at another effort.
- Take the flags from the CLI's own `--help`. Run it non-interactive and read-only, without saving a session where the CLI allows it. Never grant write access.
- Pass the packet on standard input. Never place it inside a command-line argument, because the shell would expand the backticks and `$(...)` it contains. For example:

  ```bash
  claude -p --no-session-persistence --strict-mcp-config \
    --tools "Read,Grep,Glob" --allowedTools "Read,Grep,Glob" \
    --model <model> --effort <effort> <<'PACKET'
  <packet>
  PACKET
  ```

  For Codex, start from `codex exec --sandbox read-only` and take the model, effort, and standard-input options from its `--help`.

  For Antigravity CLI (`agy`), read the packet from standard input with `--input-format text` (without `-p`, which takes a positional argument) and enforce read-only with `--settings` deny rules (explicit `deny` returns a tool error so the reviewer continues with built-in read/search tools, whereas leaving tools at `Ask` via `--mode plan` or defaults causes headless soft-deny to abort the turn with no output, and `--sandbox` still allows shell writes in the workspace):

  ```bash
  agy --input-format text --disable-slash-commands \
    --settings '{"agentMode":"","toolPermission":"request-review","permissions":{"deny":["write_file(*)","command(*)","mcp(*)","read_url(*)","execute_url(*)"]}}' \
    --model <model> --effort <effort> <<'PACKET'
  <packet>
  PACKET
  ```

### 3. Run the reviewers

Start every reviewer with the same packet, in parallel where the tool allows it. A reviewer that is skipped, or that fails (missing CLI, authentication error, timeout, empty output), does not stop the others. Done when every reviewer has returned a report or has a recorded reason for not returning one.

### 4. Report the reviews

Hand back to the calling skill:

- One report per reviewer, labelled `same-tool subagent` or `<cli>:<model>[:<effort>]`. Keep the reports separate.
- The points on which the reviewers disagree.
- Every skipped or failed reviewer, with the reason.

When no skill called this one, give the user one line per finding, grouped by reviewer, with your recommended disposition. Show a full report when the user asks for it.

## Review finished code against its plan

After carrying out an approved plan that changed files, review the result before reporting the work as done.

- **Material**: the approved plan, verbatim, and the diff of the final change.
- **Questions**: Does the code do what the plan says? Is anything in the plan missing or only partly done? Does the change include anything the plan did not ask for? Which defects does the change introduce?

Fix the findings that show the code departs from the plan, and rerun the project's checks. Report the remaining findings to the user with a recommendation, and leave them unchanged until the user decides.

## Set up and check the reviewers

Run this when the user asks to set up, change, or test the reviewers. The archive installer points here at the end of each run.

### 1. Show the current setting

Read `COLD_REVIEW_CLI`, including the login-shell check from step 2 above, and list its entries. Find where the value is set: the shell startup files (for example `~/.bashrc`, `~/.profile`, `~/.zshrc`), or the user environment variables and `$PROFILE` on Windows. Search those files for the two variable names instead of reading them whole, because startup files often hold credentials. Report every place, because the same variable is often set in more than one file. If `PLAN_REVIEW_CLI` is set, tell the user that it was renamed to `COLD_REVIEW_CLI` and is no longer read.

### 2. Confirm the setting

Ask the user whether to keep the setting or change it. For a change, get the CLI and the model of every entry from the user, and the effort when the user wants one. Never choose a model for the user. Show the exact line and each file it goes into, or for a Windows environment variable the exact command and its scope, and write only after the user confirms. Update every place found in step 1, and remove a leftover `PLAN_REVIEW_CLI` line when the user agrees.

### 3. Test every reviewer

Each test sends one fixed sentence, `Reply with the single word OK.`, and no repository content. It calls the model once, so it has a small cost.

- **Same-tool reviewer**: start one fresh subagent with that sentence. If the tool cannot start one, record the reviewer as failed and continue with the entries.
- **Each entry**: do not test an entry that a review would skip; record why it is skipped. For the others, run the CLI with the same flags a review would use, and that sentence on standard input. Run it from a directory outside any repository, such as the home directory, because a CLI started inside a repository also sends that project's instruction files. Pass the model and effort from the setting being tested, because a newly written value reaches the environment only in a new shell.

A same-tool reviewer passes when it replies OK. An entry passes when its CLI exits with status 0 and replies OK. Record the error text of a reviewer that fails.

### 4. Report the setup

Give the user one line per reviewer: its label, passed or failed, and the reason for a failure. Say which entries a review would skip, and why. Remind the user that a changed value takes effect in new shells and new agent sessions.
