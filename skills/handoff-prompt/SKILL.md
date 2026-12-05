---
name: handoff-prompt
description: Write a self-contained kickoff prompt that hands the current work to a fresh agent with no memory of this conversation. Use when the user asks for a handoff prompt, a prompt for a new session, model, or agent, or wants to continue the work elsewhere.
---

# Handoff Prompt

Write a prompt for a **cold reader**: an agent that has the repository but none of this conversation. Everything it needs to act comes from the prompt or from sources the prompt names. The prompt succeeds when the cold reader can start the right work without asking anything except the decisions you deliberately left open.

## Steps

### 1. Collect

Fill every slot below from the conversation and the repository. The step is done when each slot is filled or recorded as a gap.

- **Role and task**: who the reader is ("a new collaborator on <project> with no prior memory"), the one-sentence task, and the phase (design only, implementation, experiment, review).
- **Read first**: the files to read, in order, each with the sections that matter and why. Point to the project's `AGENTS.md` instead of restating its rules. Include external sources, such as an upstream repository to borrow from, with their URL and license. Check that every path and section heading exists.
- **Settled**: decisions already made, each stated as a fact with where it is recorded, or marked "recorded only in this prompt"; experiments already run and their outcome. These are what a cold reader would otherwise reopen. Add the current state the reader cannot see: the branch the work is on, and any job still running with how to check it.
- **Deliverables**: what to produce, in what form, whether it goes in the reply or a file (and which file), and where the work stops.
- **Working rules**: the gate (plan first and wait for approval, or execute); how to handle questions (look up facts in the repository; ask the user only about decisions, each with a recommended answer); environment and test commands; limits on pushing, new files, private data, and areas that must stay untouched, including uncommitted changes in the working tree.

### 2. Resolve gaps

Look up every factual gap yourself. Put the remaining gaps, which are decisions, to the user in one round, each with a recommended answer. If the user cannot be asked, or chooses to leave a decision open, list it in the prompt as an open decision and tell the cold reader to recommend an answer and wait for the user. The step is done when every slot is filled or names its open decisions.

### 3. Draft

Write the prompt in the language the user will use with the next agent; default to the user's current language. Use the slots as headings, in the order above. Aim for one screen: link to documents rather than pasting them, and spend extra length only on settled facts the cold reader cannot find in any file.

Every sentence must make sense to the cold reader. Replace conversation-relative references ("as discussed", "the plan above", "option B") with the content itself. State the target behaviour positively; keep prohibitions for hard limits, and pair each with what to do instead. Leave out credentials, tokens, and private data.

### 4. Cold-read test

When sub-agents are available, give a fresh one only the draft and the repository path. Ask it to list its first three actions and every question it would need answered before starting. Without sub-agents, write that list yourself as someone new to the project, with at least three questions, before judging whether the draft answers them.

Fix the draft until the list contains no question except the open decisions, and the first actions match what you intended. Report whether the test used a sub-agent or self-review.

### 5. Deliver

Return the final prompt in one fenced code block, followed by one line on the test result. Save it to a file only when the user asks.
