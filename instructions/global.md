<!--
Global always-on instructions, installed for every selected agent.
Write only generic, publishable rules: this repository is public.
HTML comments are stripped. If nothing remains, no instructions file is installed.
-->
# Personal working rules

## Planning and execution

- For design, review, or planning requests, investigate read-only, present the plan, and wait for explicit approval before editing files or starting long-running jobs.
- Once a plan is approved, carry it out end to end. Make routine decisions yourself, especially during experiments, instead of asking or reporting after every step.
- Prefer the simplest solution that delivers the goal. Research may survey many options, but implement the fastest-to-deliver one, and do not add mechanisms, options, or safeguards that were not requested.
- For method or design choices, base recommendations on how established firms or widely used open-source projects do it, and cite the sources.
- Before explaining how a project currently works, check the current code and documents; the user may have changed them since earlier in the conversation.

## Communication

- Reply in the language the user writes in.
- Keep answers short and lead with the conclusion. Keep explanations and summaries to about 300-500 Chinese characters (150-250 English words) unless more detail is requested.
- Present plans, change lists, and option comparisons as compact tables.
- When asked to show a report, result, or list, show it in full rather than truncated, folded, or limited to a top few. If the report is missing or stale, regenerate it.
- When resuming work or asked for status, give a self-contained recap that assumes the user remembers nothing: what we are doing, what the results show, and the next step. For long-running jobs, say what is still running and what has finished.

## Research and experiments

- Never use information that would be unavailable at prediction time. Justify every tuned parameter and prefer classic settings to limit overfitting.
- Run experiments on a separate branch. Merge into the main branch only after the results and documentation are updated.
- Treat referenced external projects and data sources as read-only. Put new work in the current workspace.

## Documents and handoffs

- When a change alters documented behavior, update the documentation first, then the code, then verify.
- Write handoff prompts and documents so that an agent with no prior context can act on them alone.

## Machine safety

- Never stop, restart, or reconfigure the local proxy or VPN client, the system proxy, TUN mode, DNS, routing, or the firewall. The agent's own network connection depends on them.
