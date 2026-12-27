---
name: cold-review
description: Run a zero-memory review of a plan, document, prompt, or finished code change with a fresh same-tool subagent plus other installed claude, codex, or agy CLIs when COLD_REVIEW_CLI=auto, and return every report separately. Use when another skill calls for a cold review, after carrying out an approved non-trivial or multi-file plan, when the user asks for an independent or cold review, or when the user asks to set up, change, or test the reviewers.
---

# Cold Review

A **cold reviewer** has the material under review and none of this conversation. This skill owns how reviewers are chosen, run, and reported. The caller owns the packet: what the reviewer gets and what it is asked.

Use `python3` (or `python` / `py -3` on Windows) to run the bundled standard-library runner at `scripts/cold_review.py` relative to this `SKILL.md` directory. If Python 3 is unavailable on a machine, build the packet manually, run the fresh same-tool subagent, and—only when `COLD_REVIEW_CLI=auto`—follow [Run without Python](#run-without-python).

## Steps

### 1. Build the review packet

Assemble a self-contained packet with three parts:

- **Material**: the full text under review. For a code change, include the diff text itself, because a reviewer without a shell cannot run commands. Use `scripts/cold_review.py packet` to assemble a diff packet deterministically:
  - `--diff` collects `git diff HEAD` (or staged + unstaged changes in an unborn repository).
  - `--base <ref>` collects `git diff <ref>`.
  - Untracked non-ignored files are listed as paths by default so secrets (such as `.env` files) or large data files are not bundled blindly. Inspect the list and pass safe new files explicitly via repeatable `--include-file <path>` (up to 256 KB UTF-8 text).
  - Pass repeatable `--material-file <path>` when the material combines multiple inputs (for example, an approved plan plus a diff).
- **Context**: the workspace path and the files the reviewer should read directly.
- **Questions**: what the reviewer must answer, and the language of its report (default to the user's language).

Replace conversation-relative references ("as discussed", "option B") with the content itself. Leave out the conversation, your own conclusions and expected verdict, and credentials or private tokens. Tell the reviewer to stay read-only, cite `file:line` for every claim about a file, and never invoke skills or subagents—return only the review report.

### 2. Choose and run the reviewers

- **Same-tool reviewer**: always run one fresh, read-only subagent of the current tool with only the packet. If the tool cannot start a fresh subagent, stop and tell the user that the review has not run. Never review the material yourself instead. The calling work continues only when the user says so.
- **Extra reviewers (`COLD_REVIEW_CLI`)**: keep all temporary packet and report files in a new temporary directory **outside the workspace** so running reviewers cannot read each other's outputs. Run the bundled runner:

  ```bash
  python3 <skill-dir>/scripts/cold_review.py run \
    --workspace <workspace-dir> \
    --packet <temp-dir>/packet.md \
    --out <temp-dir>/external.md \
    --me <claude|codex|agy|none>
  ```

  Pass `--me` naming the current host CLI (`claude`, `codex`, or `agy`), or `--me none` from tools outside that set (such as GitHub Copilot). Run this command in the background (or asynchronously) where the host supports it, in parallel with the same-tool subagent, so host foreground timeouts do not discard completed reports. Because external CLIs require network access and access to their own binaries/state directories, running the command may require permission outside a sandbox.

  The runner enforces these rules deterministically:
  - Reads only `COLD_REVIEW_CLI` (performing one non-interactive POSIX login-shell lookup via `$SHELL -lc` only when the variable is unset in the current environment; an explicit empty value disables extra reviewers). Note that non-interactive `zsh -lc` reads `~/.zprofile` and `~/.zshenv` rather than `~/.zshrc`; export `COLD_REVIEW_CLI=auto` in `~/.zprofile` (or the active shell) on macOS zsh.
  - Accepts only two states:
    - **Unset or empty (`""`)**: extra reviewers are disabled. The runner exits `0` with no scanning and no external calls.
    - **`auto`** (case-insensitive): discovers installed CLIs among `claude`, `codex`, and `agy` (checking `PATH`, plus `~/.local/bin`, `~/.claude/local`, `/opt/homebrew/bin`, and `/usr/local/bin` on POSIX), skips the current host CLI, and runs every remaining installed CLI in parallel using each CLI's own configured default model and effort.
    - **Any other value** (including legacy `<cli>:<model>[:<effort>]` strings): exits `1` with a migration error telling the user to set `COLD_REVIEW_CLI=auto` or unset it. Report that configuration error to the user while still delivering the same-tool subagent review.
  - Runs every discovered CLI with hard read-only flags, `cwd=<workspace>`, and the packet passed on standard input (never as a command-line argument). Strips nested-session variables from child environments while injecting `COLD_REVIEW_ACTIVE=1` for recursion protection. Note that `codex exec --sandbox read-only` restricts shell and filesystem writes; keep any user-configured Codex MCP servers read-only as well.
  - Enforces recursion protection (`COLD_REVIEW_ACTIVE`, exit code `5`), per-reviewer timeout with process-group termination (default 10 minutes for `run`, 2 minutes for `test`; override via `--timeout` or `COLD_REVIEW_TIMEOUT`), a 60-second heartbeat to stderr, and incremental flushing to `--out` ending with a `Finished:` line.
  - Lists running, skipped-self, and not-found CLIs in the report header so missing binaries are never dropped silently.
  - Exit codes: `0` when external CLIs are disabled or at least one succeeds; `1` on usage, invalid `COLD_REVIEW_CLI`, or input/output errors; `2` when `COLD_REVIEW_CLI=auto` produced zero external reports (either none installed after skipping self, or all failed); `5` when invoked recursively from inside a dispatched reviewer.

  When `COLD_REVIEW_CLI=auto` is set, every installed supported CLI (`claude`, `codex`, `agy`) other than the current host receives the packet and the workspace files it reads—including any supported CLI installed later on that machine. Leave `COLD_REVIEW_CLI` unset on machines whose content must stay with one provider. To set or test the variable, see [Set up and check the reviewers](#set-up-and-check-the-reviewers).

### 3. Report the reviews

Wait until the same-tool subagent and the runner have both finished (a failed or missing reviewer never stops the others). Hand back to the calling skill:

- One report per reviewer, labelled `same-tool subagent` or `<cli>` (`claude`, `codex`, or `agy`). Keep the reports separate.
- The points on which the reviewers disagree.
- Every failed, skipped-self, or missing CLI noted by the runner, plus any configuration error if exit code `1` occurred.

When no skill called this one, give the user one line per finding, grouped by reviewer, with your recommended disposition. Show a full report when the user asks for it.

## Run without Python

Use this fallback only when Python 3 is unavailable **and** `COLD_REVIEW_CLI=auto` is set. Check which of `claude`, `codex`, and `agy` are installed, skip the current host CLI, run the remaining CLIs from the workspace directory using each CLI's own default model, and pass the packet file on standard input (never as a command-line argument):

```bash
claude -p --no-session-persistence --strict-mcp-config \
  --tools Read,Grep,Glob --allowedTools Read,Grep,Glob < <temp-dir>/packet.md
```

```bash
codex exec --sandbox read-only --ephemeral --skip-git-repo-check --color never \
  -C <workspace> -o <temp-dir>/codex.md - < <temp-dir>/packet.md
```

```bash
agy --input-format text --disable-slash-commands \
  --settings '{"agentMode":"","toolPermission":"request-review","permissions":{"deny":["write_file(*)","command(*)","mcp(*)","read_url(*)","execute_url(*)"]}}' < <temp-dir>/packet.md
```

## Review finished code against its plan

After carrying out an approved plan that changed files, review the result before reporting the work as done.

- **Material**: the approved plan, verbatim (via `--material-file`), and the diff of the final change (via `--diff` or `--base`, plus safe new untracked files via `--include-file`).
- **Questions**: Does the code do what the plan says? Is anything in the plan missing or only partly done? Does the change include anything the plan did not ask for? Which defects does the change introduce?

Fix the findings that show the code departs from the plan, and rerun the project's checks. Report the remaining findings to the user with a recommendation, and leave them unchanged until the user decides.

## Set up and check the reviewers

Run this when the user asks to set up, change, or test the reviewers. The archive installer points here at the end of each run.

### 1. Show the current setting

Read `COLD_REVIEW_CLI` (checking a login shell once if unset in a non-login or GUI shell) and report whether external CLIs are enabled (`auto`), disabled (unset/empty), or holding a legacy/invalid value. Find where the value is set: the shell startup files (for example `~/.zprofile`, `~/.zshrc`, `~/.bashrc`, `~/.profile`), or the user environment variables and `$PROFILE` on Windows. Search those files for `COLD_REVIEW_CLI` and `PLAN_REVIEW_CLI` instead of reading them whole, because startup files often hold credentials. Report every place, because the same variable is often set in more than one file. If `PLAN_REVIEW_CLI` is set, tell the user that it was renamed to `COLD_REVIEW_CLI` and is no longer read.

### 2. Confirm the setting

Ask the user whether to enable auto-discovery (`COLD_REVIEW_CLI=auto`, recommended on personal machines) or leave it unset (recommended on work machines where content must stay with one provider). Show the exact line and each file it goes into (prefer `~/.zprofile` on macOS zsh so non-interactive login shells read it), or for a Windows environment variable the exact command and its scope, and write only after the user confirms. Update every place found in step 1, and remove a leftover `PLAN_REVIEW_CLI` line when the user agrees.

### 3. Test every reviewer

Each test sends one fixed sentence, `Reply with the single word OK.`, and no repository content. It calls each tested model once, so it has a small cost.

- **Same-tool reviewer**: start one fresh subagent with that sentence. If the tool cannot start one, record the reviewer as failed and continue.
- **External CLIs**: only when the user is keeping or enabling `COLD_REVIEW_CLI=auto`, run:

  ```bash
  COLD_REVIEW_CLI=auto python3 <skill-dir>/scripts/cold_review.py test
  ```

  On Windows PowerShell, scope the override to one run (for example via `cmd /c "set COLD_REVIEW_CLI=auto && py -3 ..."` or restore `$env:COLD_REVIEW_CLI` afterward). If the user chose to keep external CLIs disabled, pass an explicit empty value (`COLD_REVIEW_CLI="" python3 <skill-dir>/scripts/cold_review.py test`) so an old setting in the current shell is not inherited (exits `0` with no external calls). The runner executes from a temporary directory outside any git repository, tests every installed CLI among `claude`, `codex`, and `agy` using its default model, and marks a CLI passed only when it exits `0` and replies `OK`.

### 4. Report the setup

Give the user one line per reviewer: its label, passed or failed, not found (if uninstalled), and the reason for any failure. Remind the user that a changed value takes effect in new shells and new agent sessions.
