# Skill Map

This file maps common tasks to the skills used to perform them. For sources, pinned versions, and licenses, use [registry.json](registry.json). Follow the [installation workflow](docs/installation.md) when installing or updating skills.

- Use one primary skill per task.
- Include only frequently performed tasks.

## Task List

1. Write agent instructions, skills, and agent-facing documents
2. Review code changes
3. Simplify code
4. Plot training and evaluation curves
5. Document quant trading models
6. Stress-test plans and clarify decisions
7. Learn and assess quantitative concepts
8. Restructure requirements and design documents
9. Audit specification and code consistency
10. Hand work off to a fresh agent
11. Independently review a proposed plan
12. Run a cold review of a document or finished code
13. Create general Python data visualizations
14. Build interactive financial market charts
15. Generate independent plans from multiple models

### 1. Write agent instructions, skills, and agent-facing documents

- Skill: `writing-for-agents`
- Notes: Covers skills, `AGENTS.md`, `CLAUDE.md`, and other documents agents read, including creating and maintaining a project's `AGENTS.md`. Skill-specific mechanics are bundled in `SKILL-MECHANICS.md`.

### 2. Review code changes

- Skill: `code-review`
- Specification: Pass the specification as a path, or let the skill find it from issue references in commit messages or under `docs/`, `specs/`, or `.scratch/`. If no specification exists, the Spec review is skipped and reported as unavailable.
- Issue tracker: The skill suggests running `setup-matt-pocock-skills` when no issue tracker is configured. That skill is not in the archive; ignore the suggestion and supply the specification path. Specifications held in GitHub or GitLab issues need `gh` or `glab`.
- Standards: The Standards review searches only the repository. Also name the installed file-type rule for the language as a standards source.
- Requirements: Parallel sub-agent support.
- Notes: Compares changes with both repository standards and the originating specification.

### 3. Simplify code

- Skill: `code-simplifier`
- Source: [skills/code-simplifier](skills/code-simplifier/SKILL.md)
- Use for: Simplifying the code changed in a session, or a named diff, while its behavior stays identical. Use `code-review` to find defects.
- Requirements: The project's own tests. For numeric or model code, a fixed input sample whose outputs can be compared before and after.
- Example prompt: "Use code-simplifier to simplify the Python code changed in this session. Preserve public interfaces, exception behavior, and results, and show that the outputs match."

### 4. Plot training and evaluation curves

- Skill: `training-curve-plot`
- Source: [skills/training-curve-plot](skills/training-curve-plot/SKILL.md)
- Use for: Comparing model training runs, experiment sweeps, and Monitor versus validation metrics in quantitative research workflows.
- Requirements: Python and Matplotlib; Python 3.12 is recommended. Install Python dependencies separately using the bundled [setup instructions](skills/training-curve-plot/INSTALL.md#run-the-example).
- Notes: Highlights candidates and controls, retains background runs, marks actual selected checkpoints, and exports PNG and SVG. Supply the selection rule and verify matching evaluation samples, windows, horizons, metrics, units, weights, and score/checkpoint sources before comparing baselines. Preserve missing observations as gaps.
- Data scope: The bundled helper renders supplied local JSON; it does not fetch tracker records, rank models, or select checkpoints. Convert CSV and tracker exports first, and keep training jobs and monitors untouched.
- Example prompt: "Use training-curve-plot to compare the runs in metrics.json. Highlight model A and its control, mark the supplied selected checkpoints, compare only baselines with matching evaluation contracts, and export PNG and SVG."

### 5. Document quant trading models

- Skill: `quant-trading-model-doc`
- Source: [skills/quant-trading-model-doc](skills/quant-trading-model-doc/SKILL.md)
- Use for: Writing new quant trading model documents, filling documentation gaps, and updating specifications before changing formulas, calibration parameters, data windows, filters, or fallback rules.
- Requirements: Installed by the archive installer; Node.js is not required. The bundled document checker requires Python 3 with no third-party packages. The builder check runs through `cold-review`.
- Approval: Obtain approval of the relevant document in the current conversation before model-affecting changes, unless the user explicitly opts out or an already approved plan names the parameter and its value or range. Read-only exploration is allowed; a refactor claimed to preserve model output requires a named input sample and matching outputs as evidence.
- Validation: Run `python3 <installed-skill-directory>/scripts/check_doc.py <model-document.md>`, resolve blocking findings, and review semantic completeness. The checker validates structure and local links; passing does not establish model correctness.
- Scope: Model documentation rather than generic software design documents, PRDs, API documentation, or architecture reviews. The skill does not execute trades.
- Example prompt: "Use quant-trading-model-doc to document this trading model from its code and authoritative contracts. Cover calibration, prediction-time information boundaries, and fallback rules, identify unknowns, and request document approval before changing model behavior."

### 6. Stress-test plans and clarify decisions

- Skill: `grilling`
- Source: [grilling](https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md)
- Use for: Challenging assumptions and clarifying requirements, research plans, evaluation choices, or implementation designs before committing to them.
- Invocation: Triggers when the user asks to be grilled or to stress-test a plan. It can also be invoked by name (for example, `/grilling` in agents supporting slash commands).
- Requirements: Fresh sub-agents to investigate facts available from the environment. No issue tracker is needed.
- Completion: Continues until all decision branches are resolved, then waits for the user's confirmation of shared understanding before acting. The skill does not itself prescribe a specification template or an implementation workflow.
- Example prompt: "Use grilling to stress-test this options model research plan. Clarify the hypothesis, information boundaries, evaluation metrics, and acceptance criteria. Investigate facts available in the repository, ask me about unresolved decisions, and wait for confirmation of shared understanding before implementation."

### 7. Learn and assess quantitative concepts

- Skill: `socratic-tutor`
- Source: [janestreet/agent_skills](https://github.com/janestreet/agent_skills/blob/master/socratic-tutor/SKILL.md)
- Use for: Structured learning and assessment of probability, statistics, options model concepts, and research methods when the user explicitly asks to be taught, quizzed, or drilled. Use `grilling` instead when the task is to challenge a research plan or clarify decisions.
- Requirements: A conversational agent that supports `SKILL.md`; no required skill dependencies, bundled scripts, or external services. Relevant tools are optional for checking practical exercises.
- Controls: `show progress`, `harder`, `easier`, and `just tell me` adjust the session. `save state` emits a compact progress block; paste it after `resume from:` in a later session to continue. This is manual state transfer, not automatic persistent storage or scheduled review.
- Scope: A general tutoring method, not a supplied quantitative curriculum or trading model. One-off explanation questions should receive normal answers without starting the tutoring loop.
- Provenance: Published by [Jane Street's official GitHub organization](https://github.com/janestreet); its [company website](https://www.janestreet.com/) identifies it as a research-driven trading firm. The public skill does not identify an individual author or establish that author's specific quantitative role.
- Example prompt: "Use socratic-tutor to teach me static no-arbitrage constraints on an option volatility surface. Diagnose my current understanding first, ask one question at a time, and test whether I can independently explain the constraints and identify violations."

### 8. Restructure requirements and design documents

- Skill: `doc-coauthoring`
- Source: [skills/doc-coauthoring](skills/doc-coauthoring/SKILL.md)
- Use for: Restructuring, consolidating, or drafting requirements, technical specifications, research plans, and decision documents from existing material. Use `writing-for-agents` for agent instructions, `quant-trading-model-doc` for defining or validating model-specific contracts, and `handoff-prompt` for kickoff prompts.
- Requirements: The `cold-review` skill for the cold-read test. No scripts.
- Scope: Document organization and reader comprehension do not establish model correctness. Changes to formulas, calibration, filters, or fallback rules belong to the model documentation workflow.
- Example prompt: "Use doc-coauthoring to restructure this options model specification from its existing content. Preserve every requirement, formula, parameter, unit, boundary condition, exception, rationale, and open question. Report the coverage and run a cold-read test."

### 9. Audit specification and code consistency

- Skill: `spec-to-code`.
- Source: [skills/spec-to-code](skills/spec-to-code/SKILL.md), adapted from Trail of Bits' `spec-to-code-compliance`. [Attribution and changes](skills/spec-to-code/NOTICE.md) record the upstream revision and author, Omar Inuwa.
- Use for: Auditing authoritative model specifications, design documents, or SQL version contracts against a scoped implementation. Use `code-review` for routine change-based reviews and `doc-coauthoring` for restructuring documents.
- Requirements: Ordinary file reading, search, and report output. All required prompts, references, and the optional validator are bundled in the skill directory. No external plugin workflow, registered checker agent, or other skill is required. Python 3 is optional for standard-library record validation; manual checking is the documented fallback.
- Compatibility: Independent mode requires permitted fresh subagents in the active host. Without them the skill stops and asks before running basic mode. Full audits have not been tested end to end in any tool.
- Independent review: Use a fresh checker per requirement and fresh code/specification refuters for divergences when supported. Otherwise, after the user accepts, perform sequential basic review and label findings as not independently verified. The extra reviewers of `cold-review` are not used.
- Outputs: `REPORT.md`, `records.json`, and per-requirement analyses in a new non-conflicting audit directory. Run `python3 <installed-skill-directory>/scripts/validate_report.py <audit-output>/records.json` when Python is available.
- Quantitative project guidance: Check approved formulas, units, tolerances, rounding, calibration/prediction boundaries, missing data, thresholds, fallback paths, and each claimed SQL dialect/version. Static review of one engine cannot establish multi-version behavior; report unavailable runtime checks explicitly.
- Review boundary: Produce findings without changing code or specifications. Preserve desired but unimplemented requirements and surface conflicting documents. Model-affecting repairs follow the project's approval rules and `quant-trading-model-doc` workflow. Agreement between documentation and code does not establish numerical correctness.
- License: CC-BY-SA-4.0 for the adaptation, with upstream attribution retained. The metadata-only registry remains MIT.
- Example prompt: "Use spec-to-code to audit src/model against docs/model-spec.md. Trace formulas, units, information boundaries, fallbacks, and each stated SQL version contract. Report requirement-to-code evidence, undocumented behavior, contradictions, and unchecked scope. Use independent review when available and ask before any fallback. Do not change code or specifications."

### 10. Hand work off to a fresh agent

- Skill: `handoff-prompt`
- Source: [skills/handoff-prompt](skills/handoff-prompt/SKILL.md)
- Use for: Continuing work in a new session, another tool, or a different model; writing the kickoff prompt for a design, implementation, or experiment phase.
- Requirements: The `cold-review` skill for the cold-read test.
- Output: One prompt in a code block, in the language the user will use with the next agent. It is saved to a file only on request.
- Example prompt: "Use handoff-prompt to write the kickoff prompt for a new session that designs the rolling-training pipeline. Design only; list the open decisions."

### 11. Independently review a proposed plan

- Skill: `plan-review`
- Source: [skills/plan-review](skills/plan-review/SKILL.md)
- Use for: Having zero-memory reviewers audit a proposed plan against the original user request and repository files before approving it. Use `grilling` instead for interactive questioning with the user, and `code-review` for reviewing code diffs.
- Requirements: The `cold-review` skill, which chooses and runs the reviewers.
- Example prompt: "Use plan-review to independently check this proposed plan against my original request and the repo files before we edit anything."

### 12. Run a cold review of a document or finished code

- Skill: `cold-review`
- Source: [skills/cold-review](skills/cold-review/SKILL.md)
- Use for: Having zero-memory reviewers check a document, a prompt, or the finished code of an approved plan. `plan-review`, `dual-plan`, `handoff-prompt`, `doc-coauthoring`, and `quant-trading-model-doc` run their reviews through it. Use `code-review` for a review against repository standards and an issue-tracker specification.
- Requirements: A fresh read-only subagent in the active tool, plus Python 3 (standard library only; use `python` or `py -3` on Windows) for the bundled runner `scripts/cold_review.py`. If the host (for example some GitHub Copilot setups) cannot start a fresh subagent, the skill stops and tells the user instead of self-reviewing. If Python 3 is unavailable on a machine, build the packet manually, run the same-tool subagent, and—only when `COLD_REVIEW_CLI=auto`—follow the `Run without Python` fallback commands in `SKILL.md`.
- Extra reviewers: Off by default. Set `COLD_REVIEW_CLI=auto` on a personal machine to discover installed CLIs among `claude`, `codex`, and `agy`, skip the current host (`--me`), and run the remaining installed CLIs in parallel using each CLI's own configured default model and effort. Any other non-empty value (including legacy `<cli>:<model>[:<effort>]` strings) exits `1` with a migration message. The runner enforces hard read-only flags, `cwd` set to the workspace, packet text on stdin, recursion protection (`COLD_REVIEW_ACTIVE`), a 10-minute default timeout (`COLD_REVIEW_TIMEOUT`) with process-group cleanup, and a 60-second heartbeat.
- Setup: The installer prints the current setting at the end of each run. Ask the agent to "use cold-review to check my reviewer setup" to see whether `COLD_REVIEW_CLI` is set to `auto` or unset, change it after confirmation, and test every installed CLI with a one-sentence call (`COLD_REVIEW_CLI=auto python3 .../cold_review.py test` from a neutral non-git directory).
- Data scope: When `COLD_REVIEW_CLI=auto` is set, every installed supported CLI (`claude`, `codex`, `agy`) other than the host—including any supported CLI installed later—receives the reviewed material and the workspace files it reads. Leave `COLD_REVIEW_CLI` unset on work machines whose content must stay with one provider; the runner exits cleanly without scanning the machine or sending data externally. Untracked files are listed as paths by default and included only when explicitly passed via `--include-file`.
- Output: One report per reviewer, kept separate, with the points of disagreement and every failed, skipped-self, or missing CLI (plus any exit-1 configuration error).
- Example prompt: "Use cold-review on the finished change against the plan I approved, and show me each reviewer's findings."

### 13. Create general Python data visualizations

- Skill: `data-visualization`
- Use for: General exploratory, reporting, and analytical charts in Python (Matplotlib, Seaborn, and Plotly), including chart selection, layout, color palettes, and accessibility checks. Use `training-curve-plot` for ML training and evaluation curve comparisons and `lightweight-charts` for interactive financial market charts.
- Requirements: Python with Matplotlib, Seaborn, or Plotly installed in the active environment.
- Tool limits: Upstream frontmatter sets `user-invocable: false`, so in Claude Code it triggers automatically from task matching rather than as a `/data-visualization` slash command.
- Example prompt: "Use data-visualization to choose the right Python chart for this dataset and plot a clean, publication-ready figure with clear labels and units."

### 14. Build interactive financial market charts

- Skill: `lightweight-charts`
- Use for: Interactive HTML5 canvas financial charts using TradingView Lightweight Charts v5 (candlesticks, OHLC, line/area series, volume panes, trade markers, synchronized panes, and standalone HTML or React/Vue views).
- Requirements: Browser for viewing standalone HTML output, or Node.js/web toolchain when embedding in a frontend app.
- Notes: Collapses non-trading session gaps natively on the time axis and encodes intentional missing intervals with whitespace points (`{ time }` without `value`) instead of `NaN`.
- Scope: 2D canvas time-series charts only; does not cover Python Matplotlib figures, matrix heatmaps, or 3D volatility surfaces. Paths in the skill's upstream repo lookup table are absent in a standalone install; rely on its bundled v5 recipes.
- Example prompt: "Use lightweight-charts to generate a standalone HTML candlestick and volume chart for this intraday OHLCV dataset, with trade markers and whitespace points for missing bars."

### 15. Generate independent plans from multiple models

- Skill: `dual-plan`
- Source: [skills/dual-plan](skills/dual-plan/SKILL.md)
- Use for: Producing genuinely independent, unanchored plans when the direction is open, multiple architectures exist, or design mistakes are costly. Use `grilling` to resolve open questions with the user first, and `plan-review` to audit a drafted plan before approval.
- Requirements: The `cold-review` skill and Python 3 (standard library only; `python` or `py -3` on Windows). When `COLD_REVIEW_CLI=auto` is set, runs every other installed supported CLI in parallel via `../cold-review/scripts/cold_review.py` using each CLI's default model. When `COLD_REVIEW_CLI` is unset (such as a Copilot-only work machine), invalid (exit `1`), or finds no working external CLIs (exit `2`), falls back to one fresh zero-memory read-only same-tool subagent.
- Invocation and tool limits: Intended for explicit manual invocation only. `SKILL.md` sets `disable-model-invocation: true` (supported by Claude Code, GitHub Copilot, and Google Antigravity, though Copilot and Antigravity skill loading remain pending end-to-end verification in [installation.md](docs/installation.md#pending-verification)). OpenAI Codex ignores `disable-model-invocation` in `SKILL.md` frontmatter and relies on the narrow description wording rather than a tool-specific sidecar file.
- Cost and workflow note: After verifying and synthesizing the plans, the resulting plan still passes through `plan-review` before user approval, so machines with `COLD_REVIEW_CLI=auto` make two external calls per planned task unless the user declines the second external call.
- Example prompt: "Use dual-plan to generate independent plans for refactoring our option volatility calibration pipeline, verify the claims against the codebase, and synthesize one unified plan showing where the approaches diverged."
