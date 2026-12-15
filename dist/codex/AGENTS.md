<!-- Managed by skills-registry-frankie. Local edits are overwritten on the next install. -->

# Personal working rules

## Planning and execution

- Do not edit files, change state, or start long-running jobs without a direct instruction to apply them or explicit plan approval. Treat exploratory requests and unconfirmed plan items as read-only.
- Before presenting a non-trivial or multi-file plan for approval, run the `plan-review` skill first.
- Once a plan is approved, carry it out end to end. Make routine decisions yourself, especially during experiments, instead of asking or reporting after every step.
- After carrying out an approved non-trivial or multi-file plan that changed files, run the `cold-review` skill on the finished change before reporting the work as done.
- Prefer the simplest solution that delivers the goal. Research may survey many options, but implement the fastest-to-deliver one, and do not add mechanisms, options, or safeguards that were not requested.
- For method or design choices, base recommendations on how established firms or widely used open-source projects do it, and cite the sources.
- Before explaining how a project currently works, check the current code and documents; the user may have changed them since earlier in the conversation.

## Coding



- Before implementing, state assumptions. If a request has several plausible readings or something is unclear, name them and ask instead of choosing silently. If a simpler approach exists, say so. Once the user approves a plan, proceed without repeating this.
- Write the minimum code that solves the problem: no abstraction for single-use code and no handling of impossible cases. If a draft could be much shorter, rewrite it.
- Keep edits surgical: change only what the request requires, match the existing style, and do not refactor or reformat adjacent code. Mention unrelated dead code instead of deleting it; remove only the imports, variables, and functions your own change made unused.
- Turn tasks into checkable goals: reproduce a bug with a test before fixing it, and confirm tests pass before and after a refactor. For multi-step work, state a short plan with a check for each step.

## Communication

- Reply in the language the user writes in.
- Lead with the conclusion. Keep the entire reply (including tables) under 500 characters in Chinese (or 1000 in English) unless asked for more or showing a full report/list; omit details rather than exceed the limit.
- Present plans, change lists, and option comparisons as compact tables.
- When asked to show a report, result, or list, show it in full rather than truncated, folded, or limited to a top few. If the report is missing or stale, regenerate it.
- When resuming work or asked for status, give a self-contained recap that assumes the user remembers nothing: what we are doing, what the results show, and the next step. For long-running jobs, say what is still running and what has finished.
- Never use interactive question tools or pop-up cards (e.g., `AskUserQuestion`, `ask_question`, `request_user_input`). Ask all current questions together as a numbered plain-text list in chat, include a recommended answer where helpful, then stop and wait for the user's reply before continuing (unless an active skill requires one-at-a-time questions).

## Research and experiments

- Never use information that would be unavailable at prediction time. Justify every tuned parameter and prefer classic settings to limit overfitting.
- Run experiments on a separate branch. Merge into the main branch only after the results and documentation are updated.
- Treat referenced external projects and data sources as read-only. Put new work in the current workspace.

## Documents and handoffs

- When a change alters documented behavior, update the documentation first, then the code, then verify.
- Write handoff prompts and documents so that an agent with no prior context can act on them alone.

## Machine safety

- Never stop, restart, or reconfigure the local proxy or VPN client, the system proxy, TUN mode, DNS, routing, or the firewall. The agent's own network connection depends on them.

## File-type rules

Before creating or editing files that match a pattern below, read the rule file. Paths are relative to `$CODEX_HOME`, or `~/.codex` when it is unset.

- `**/*.html`, `**/*.css`: `harness-rules/html-css.md`
- `**/*.md`: `harness-rules/markdown.md`
- `**/*.py`: `harness-rules/python.md`
