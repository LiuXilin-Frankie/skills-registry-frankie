# Installation

The installer applies this archive to user-level (global) agent configuration. There is no project-level installation. Read [Ownership](#ownership) and [Security](#security) before running it.

## Supported tools

[targets.json](../targets.json) is the authoritative list of tools, paths, and formats. Paths are relative to the home directory (`%USERPROFILE%` on Windows); an environment variable, when set, replaces the tool's base directory.

| Tool | Skills | Always-on instructions | File-type rules |
| --- | --- | --- | --- |
| Claude Code (CLI and IDE extensions) | `~/.claude/skills` | `~/.claude/CLAUDE.md` | `~/.claude/rules/*.md` (`paths`) |
| Codex (CLI and IDE extension) | `~/.agents/skills` | `~/.codex/AGENTS.md` | Not supported natively: rule files go to `~/.codex/harness-rules/`, and `AGENTS.md` lists them |
| GitHub Copilot (VS Code and Copilot CLI) | `~/.copilot/skills` | `~/.copilot/copilot-instructions.md` | `~/.copilot/instructions/*.instructions.md` (`applyTo`), [not yet verified](#pending-verification) |
| Google Antigravity (App, IDE, and CLI) | `~/.gemini/config/skills` | `~/.gemini/GEMINI.md` | `~/.gemini/config/rules/*.md` (`trigger: glob`), [not yet verified](#pending-verification) |

Base directory overrides: `CLAUDE_CONFIG_DIR` (Claude Code), `CODEX_HOME` (Codex, except its skills directory), and `COPILOT_HOME` (Copilot).

## Requirements

- Internet access to `codeload.github.com`, which serves the pinned third-party skills.
- macOS and Linux: `bash`, `tar`, and `curl` or `wget`.
- Windows: Windows PowerShell 5.1 or PowerShell 7, and `tar` (included since Windows 10 version 1803).
- Node.js, npm, Python, and git are not needed to install. Get the repository with `git clone` or by downloading the ZIP archive from GitHub.

## Run the installer

From the repository root:

```bash
bash install/install.sh                 # macOS and Linux
```

```powershell
powershell -ExecutionPolicy Bypass -File install\install.ps1   # Windows
```

Both scripts behave the same way:

1. Ask which tools to manage on this machine. The choice is not saved; each run asks again. Pass `--tools claude-code,codex` (`-Tools claude-code,codex` on Windows) or `all` to skip the question.
2. Stage all skills: copy the local ones from `skills/` and download third-party ones at their pinned commits. Nothing is changed yet.
3. Print every planned change as `add`, `replace`, or `remove`, with a warning when Codex has an `AGENTS.override.md` that hides `AGENTS.md`.
4. Ask for confirmation. `--dry-run` (`-DryRun`) stops before this step.
5. Back up every item that will be replaced or removed, then apply the changes.
6. Print the current `COLD_REVIEW_CLI` setting (`auto` to enable installed external CLIs, or unset to disable them), and say how to set, change, or test it. The installer never changes the variable or calls a reviewer. The skill changes the variable only after the user confirms, and tests the reviewers when the user asks. This step also runs after a dry run, a cancelled run, and a run with nothing to change.

Installing is not frequent, so there is no update mode: run the installer again after the archive changes.

### For agents running the installer

- Ask the user which tools to select, then run a dry run and show the planned changes. Answer the confirmation prompt only after the user approves that plan.
- If a script fails, stop. Diagnose the error, fix the script in this repository, and run it again. Never finish an installation by copying or deleting files by hand.

## Ownership

For each selected tool, the archive fully owns the skills directory, the instructions file, and the rules directory listed in [targets.json](../targets.json):

- Entries that are not in the archive are removed, including skills installed by other means. Add a skill to [registry.json](../registry.json) to keep it.
- When the archive has no always-on instructions or no file-type rules, the corresponding file or rule entries are removed.
- Never touched: entries whose names start with `.`, Claude Code's reserved `synced` directory, and tools that were not selected in this run. Unselected tools may still hold content from an earlier install; the installer lists them.
- Outside the scope of the archive: plugins, MCP servers, hooks, permissions, and settings files.
- Do not install user-level skills with `npx skills add -g`; the next install removes them. On a machine that used it before, delete `~/.agents/.skill-lock.json`, its tracking file, which no supported tool reads.

Backups go to `~/.skills-registry-frankie-backups/<timestamp>/`, mirroring each item's absolute path. To restore an item, copy it back. A removed symbolic link is recorded as the link itself on macOS and Linux, and as a `.symlink.txt` note on Windows.

## Shared directories

Copilot CLI reads `~/.agents/skills` (the Codex skills directory) in addition to `~/.copilot/skills`. When both Codex and Copilot are selected, Copilot CLI may see each skill twice; see [pending verification](#pending-verification).

## Pending verification

Tested on 2026-12-01:

- `install.sh` on macOS, against a scratch home directory and on the maintainer's machine for Claude Code and Codex.
- `install.ps1` with PowerShell 7 on macOS against a scratch home directory; its results matched `install.sh` exactly.

Not yet tested:

1. `install.ps1` on Windows with Windows PowerShell 5.1.
2. `install.sh` on Linux.
3. Whether Copilot applies `~/.copilot/instructions/*.instructions.md` with `applyTo` at user level, in VS Code and in Copilot CLI.
4. Whether Antigravity applies `~/.gemini/config/rules/*.md` with `trigger: glob` at user level.
5. Whether Copilot CLI shows duplicate skills when both `~/.copilot/skills` and `~/.agents/skills` contain them.
6. Skills loading in Copilot and Antigravity.

For items 3 and 4, add a rule with a distinctive instruction (for example, "End every reply about Python files with the word PYRULE"), install, and ask the tool to edit a Python file in any project. If a tool ignores its rule file, set its `rules.mode` to `pointer` in [targets.json](../targets.json), as Codex uses, and rebuild. Record the outcome here and in `targets.json` (`rules.tested`).

## Security

Skills may contain executable scripts or instructions that invoke tools. Inclusion in the archive confirms a source and metadata review, not a security guarantee. The installer only copies files; it never runs downloaded content. Third-party skills are pinned to a full commit SHA, so an upstream change cannot alter what is installed until the registry is updated.
