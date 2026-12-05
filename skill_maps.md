# Skill Map

This file maps common tasks to the skills used to perform them. For sources, pinned versions, and licenses, use [registry.json](registry.json). Follow the [installation workflow](docs/installation.md) when installing or updating skills.

- Use one primary skill per task.
- Include only frequently performed tasks.

## Task List

1. Maintain agent instruction files
2. Write skills and agent-facing documents
3. Review code changes
4. Simplify code
5. Plot training and evaluation curves
6. Document quant trading models
7. Stress-test plans and clarify decisions
8. Learn and assess quantitative concepts
9. Restructure requirements and design documents
10. Audit specification and code consistency
11. Discover new skills
12. Capture lessons continuously
13. Distill shared principles from skills into rules
14. Hand work off to a fresh agent
15. Independently review a proposed plan

### 1. Maintain agent instruction files

- Skill: `agents-md`
- Notes: First attempts to condense `AGENTS.md` to 60 lines. This may remove some original content.

### 2. Write skills and agent-facing documents

- Skill: `writing-for-agents`
- Notes: Covers skills, `AGENTS.md`, `CLAUDE.md`, and other documents agents read. Skill-specific mechanics are bundled in `SKILL-MECHANICS.md`.

### 3. Review code changes

- Skill: `code-review`
- First-use setup: Explicitly run `setup-matt-pocock-skills` once in the target project before review, unless equivalent issue-tracker configuration is already available. Installing the skill does not run setup.
- Setup source: [setup-matt-pocock-skills](https://github.com/mattpocock/skills/blob/main/skills/engineering/setup-matt-pocock-skills/SKILL.md)
- Setup scope: Asks where requirements are tracked, prepares `docs/agents/issue-tracker.md` and `docs/agents/domain.md`, and adds pointers to `AGENTS.md` or `CLAUDE.md` in the target project. Triage labels are skipped when `triage` is not installed. Local Markdown requirements are supported alongside GitHub and GitLab. The registry installs setup as one named skill, including its bundled templates; installation does not run initialization.
- Requirements: Parallel sub-agent support and access to the configured tracker (`gh` for GitHub, `glab` for GitLab, or local Markdown files).
- Notes: Compares changes with both repository standards and the originating specification.
- Missing specification: Skip the Spec review and report that no specification is available.

### 4. Simplify code

- Skill: `code-simplifier`
- Source: [getsentry/skills](https://github.com/getsentry/skills/blob/main/skills/code-simplifier/SKILL.md)
- Notes: Improves readability and maintainability while preserving behavior. Defaults to recently modified code unless a broader scope is requested.
- Python usage: Upstream includes JS/TS/React-specific conventions and references `CLAUDE.md`. When using it for Python, explicitly follow the project's Python conventions and tool configuration, disregard language-specific rules that do not apply, and preserve interfaces, exception behavior, and results. Verify changes with the project's relevant checks and tests.
- Example prompt: "Use code-simplifier to simplify the Python code changed in this session. Follow this project's Python conventions and tool configuration, ignore JS/TS/React-only rules, and preserve public interfaces, exception behavior, and results."

### 5. Plot training and evaluation curves

- Skill: `training-curve-plot`
- Source: [skills/training-curve-plot](skills/training-curve-plot/SKILL.md)
- Use for: Comparing model training runs, experiment sweeps, and Monitor versus validation metrics in quantitative research workflows.
- Requirements: Python and Matplotlib; Python 3.12 is recommended. Install Python dependencies separately using the bundled [setup instructions](skills/training-curve-plot/INSTALL.md#run-the-example).
- Installation: Installed from this repository by the archive installer; it does not depend on publication of the npm package.
- Notes: Highlights candidates and controls, retains background runs, marks actual selected checkpoints, and exports PNG and SVG. Supply the selection rule and verify matching evaluation samples, windows, horizons, metrics, units, weights, and score/checkpoint sources before comparing baselines. Preserve missing observations as gaps.
- Data scope: The bundled helper renders supplied local JSON; it does not fetch tracker records, rank models, or select checkpoints. Convert CSV and tracker exports first, and keep training jobs and monitors untouched.
- Example prompt: "Use training-curve-plot to compare the runs in metrics.json. Highlight model A and its control, mark the supplied selected checkpoints, compare only baselines with matching evaluation contracts, and export PNG and SVG."

### 6. Document quant trading models

- Skill: `quant-trading-model-doc`
- Source: [skills/quant-trading-model-doc](skills/quant-trading-model-doc/SKILL.md)
- Use for: Writing new quant trading model documents, filling documentation gaps, and updating specifications before changing formulas, calibration parameters, data windows, filters, or fallback rules.
- Requirements: Installed by the archive installer; Node.js is not required. The bundled document checker requires Python 3 with no third-party packages. The builder check uses a fresh sub-agent when available, with direct review as the fallback.
- Workflow: Read existing code and authoritative documents, distinguish facts from `PROPOSED` values and `TBD` items, and document data contracts, naming, formulas, calibration, information boundaries, deterministic fallbacks, and validation examples. Scale documentation to the change and re-check information boundaries and fallback rules after each change.
- Approval: Obtain approval of the relevant document in the current conversation before model-affecting changes, unless the user explicitly opts out or an already approved plan names the parameter and its value or range. Read-only exploration is allowed; a refactor claimed to preserve model output requires a named input sample and matching outputs as evidence.
- Validation: Run `python3 <installed-skill-directory>/scripts/check_doc.py <model-document.md>`, resolve blocking findings, and review semantic completeness. The checker validates structure and local links; passing does not establish model correctness.
- Scope: Model documentation rather than generic software design documents, PRDs, API documentation, or architecture reviews. The skill does not execute trades.
- Example prompt: "Use quant-trading-model-doc to document this trading model from its code and authoritative contracts. Cover calibration, prediction-time information boundaries, and fallback rules, identify unknowns, and request document approval before changing model behavior."

### 7. Stress-test plans and clarify decisions

- Skill: `grill-me`, with its required `grilling` dependency.
- Sources: [grill-me](https://github.com/mattpocock/skills/blob/main/skills/productivity/grill-me/SKILL.md) and [grilling](https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md).
- Use for: Challenging assumptions and clarifying requirements, research plans, evaluation choices, or implementation designs before committing to them.
- Invocation: Explicitly invoke `grill-me` (for example, `/grill-me` in agents supporting slash commands). Upstream disables automatic model invocation for this wrapper with `disable-model-invocation: true`; it delegates to `grilling`.
- Requirements: Both skills must be installed; both are registry entries, so the full-registry installer includes the dependency. The workflow calls for skill invocation and fresh sub-agents to investigate facts available from the environment. Neither skill requires `setup-matt-pocock-skills` or an issue tracker.
- Workflow: Map decisions and their dependencies, ask all currently answerable questions in each round with recommended answers, and wait for the user's responses before asking dependent questions. Research discoverable facts instead of asking the user to supply them.
- Completion: Continue until all decision branches are resolved, then wait for the user's confirmation of shared understanding before acting. The skill does not itself prescribe a specification template or an implementation workflow.
- Example prompt: "Use grill-me to stress-test this options model research plan. Clarify the hypothesis, information boundaries, evaluation metrics, and acceptance criteria. Investigate facts available in the repository, ask me about unresolved decisions, and wait for confirmation of shared understanding before implementation."

### 8. Learn and assess quantitative concepts

- Skill: `socratic-tutor`
- Source: [janestreet/agent_skills](https://github.com/janestreet/agent_skills/blob/master/socratic-tutor/SKILL.md)
- Use for: Structured learning and assessment of probability, statistics, options model concepts, and research methods when the user explicitly asks to be taught, quizzed, or drilled. Use `grill-me` instead when the task is to challenge a research plan or clarify decisions.
- Requirements: A conversational agent that supports `SKILL.md`; no required skill dependencies, bundled scripts, or external services. Relevant tools are optional for checking practical exercises.
- Workflow: Split the topic into subskills, diagnose the starting level with 3-5 questions, track mastery at levels 0-5, and teach one question at a time. Require multiple independent checks before raising levels, interleave review, and finish with a mixed assessment. The default target is 4/5; full mastery targets 5/5.
- Controls: `show progress`, `harder`, `easier`, and `just tell me` adjust the session. `save state` emits a compact progress block; paste it after `resume from:` in a later session to continue. This is manual state transfer, not automatic persistent storage or scheduled review.
- Scope: A general tutoring method, not a supplied quantitative curriculum or trading model. One-off explanation questions should receive normal answers without starting the tutoring loop.
- Provenance: Published by [Jane Street's official GitHub organization](https://github.com/janestreet); its [company website](https://www.janestreet.com/) identifies it as a research-driven trading firm. The public skill does not identify an individual author or establish that author's specific quantitative role.
- Example prompt: "Use socratic-tutor to teach me static no-arbitrage constraints on an option volatility surface. Diagnose my current understanding first, ask one question at a time, and test whether I can independently explain the constraints and identify violations."

### 9. Restructure requirements and design documents

- Skill: `doc-coauthoring`
- Source: [getsentry/skills](https://github.com/getsentry/skills/blob/main/skills/doc-coauthoring/SKILL.md)
- Use for: Co-authoring and reorganizing requirements, technical specifications, research plans, and decision documents after repeated edits. Use `writing-for-agents` for agent instructions and `quant-trading-model-doc` for defining or validating model-specific contracts.
- Workflow: Gather existing context, establish a document structure, refine sections through targeted edits, and test the result with an independent reader for ambiguity, assumptions, contradictions, and missing context. For restructuring, use the existing document as the baseline and scope brainstorming and new content to the user's request.
- Requirements: No required skill dependencies or bundled executable scripts. External document connectors are optional for local Markdown work.
- Compatibility: The archive installs it for Claude Code, Codex, GitHub Copilot, and Google Antigravity. Map upstream `create_file` and `str_replace` references to the active agent's file creation and targeted editing tools. Use local Markdown when artifacts are unavailable. Compatibility was reviewed at the source level for an earlier target set (Claude Code, Codex, Copilot, Cursor); the workflow has not been tested end to end in any agent, and Antigravity has not been reviewed.
- Reader testing: Use a fresh sub-agent with only the document and reader questions when available. Otherwise use the upstream manual fallback with a separate, fresh conversation. Report deferred reader testing explicitly; self-review is not independent reader testing.
- Preservation requirements (project-specific, not an upstream guarantee): Inventory the original requirements and map each to its new location. Preserve formulas, parameter values, units, constraints, information boundaries, exceptions, rationale, and unresolved items. Merge only semantically equivalent duplicates; list conflicts without silently choosing a requirement. Preserve intended requirements even when current code does not implement them. Verify coverage after restructuring and report unresolved omissions or meaning changes.
- Scope: Document organization and reader comprehension do not establish model correctness. Structural cleanup must preserve model semantics; changes to formulas, calibration, filters, or fallback rules belong to the model documentation workflow.
- Provenance and license: Sentry attributes the skill to Anthropic. At the 2026-11-12 source review, its workflow matched [Anthropic's version](https://github.com/anthropics/skills/blob/main/skills/doc-coauthoring/SKILL.md), with an added attribution section. The registry records [Sentry's Apache-2.0 declaration](https://github.com/getsentry/skills/blob/main/LICENSE), not independent verification of the full upstream authorization chain.
- Example prompt: "Use doc-coauthoring to restructure this options model specification from its existing content. Preserve every requirement, formula, parameter, unit, boundary condition, exception, rationale, and open question. Map original requirements to their new locations, flag conflicts, and run an independent reader check using the tools available in this agent."

### 10. Audit specification and code consistency

- Skill: `spec-to-code`.
- Source: [skills/spec-to-code](skills/spec-to-code/SKILL.md), adapted from Trail of Bits' `spec-to-code-compliance`. [Attribution and changes](skills/spec-to-code/NOTICE.md) record the upstream revision and author, Omar Inuwa.
- Use for: Auditing authoritative model specifications, design documents, or SQL version contracts against a scoped implementation. Use `code-review` for routine change-based reviews and `doc-coauthoring` for restructuring documents.
- Requirements: Ordinary file reading, search, and report output. All required prompts, references, and the optional validator are bundled in the skill directory. No external plugin workflow, registered checker agent, or other skill is required. Python 3 is optional for standard-library record validation; manual checking is the documented fallback.
- Compatibility: Before the move into this repository, project-scoped installation was verified for GitHub Copilot, Codex, Claude Code, and Cursor. Full audits have not been tested end to end in any application, and Antigravity has not been tested. Basic mode is the portable baseline; independent mode requires permitted fresh subagents in the active host. See [validation evidence](skills/spec-to-code/VALIDATION.md).
- Workflow: Inventory authoritative documents and code versions, quote individually checkable requirements, trace enforcement and exceptions, inspect consequential undocumented behavior, and report requirement-to-code evidence. Preserve unchecked items and unreadable documents rather than silently capping coverage.
- Independent review: Use a fresh checker per requirement and fresh code/specification refuters for divergences when supported. Otherwise perform sequential basic review and label findings as not independently verified. This adaptation does not reproduce the upstream plugin's runtime-enforced orchestration or response schemas.
- Outputs: `REPORT.md`, `records.json`, and per-requirement analyses in a new non-conflicting audit directory. Run `python3 <installed-skill-directory>/scripts/validate_report.py <audit-output>/records.json` when Python is available. It validates record structure, declared reviewer separation, and coverage accounting; it cannot establish code correctness, actual reviewer independence, or execution truth.
- Quantitative project guidance: Check approved formulas, units, tolerances, rounding, calibration/prediction boundaries, missing data, thresholds, fallback paths, and each claimed SQL dialect/version. Static review of one engine cannot establish multi-version behavior; report unavailable runtime checks explicitly.
- Review boundary: Produce findings without changing code or specifications. Preserve desired but unimplemented requirements and surface conflicting documents. Model-affecting repairs follow the project's approval rules and `quant-trading-model-doc` workflow. Agreement between documentation and code does not establish numerical correctness.
- License: CC-BY-SA-4.0 for the adaptation, with upstream attribution retained. The metadata-only registry remains MIT.
- Example prompt: "Use spec-to-code to audit src/model against docs/model-spec.md. Trace formulas, units, information boundaries, fallbacks, and each stated SQL version contract. Report requirement-to-code evidence, undocumented behavior, contradictions, and unchecked scope. Use independent review when available and disclose any fallback. Do not change code or specifications."

### 11. Discover new skills

- Skill: `find-skills`
- Source: [vercel-labs/skills](https://github.com/vercel-labs/skills/blob/264925dcddcbb32e38a1f159556ff50d377d2915/skills/find-skills/SKILL.md)
- Use for: Searching for an existing skill before writing one, following the selection criteria in [AGENTS.md](AGENTS.md).
- Archive rule: The skill suggests `npx skills add` commands. Do not run them for user-level installs: the archive fully owns the user-level skill directories, so the next install removes anything not in [registry.json](registry.json). Add a chosen skill to the registry and run the installer instead.
- Example prompt: "Use find-skills to look for a skill that reviews pandas code for look-ahead bias. Recommend candidates, but do not install them."

### 12. Capture lessons continuously

- Skill: `continuous-learning-v2`
- Source: [affaan-m/ECC](https://github.com/affaan-m/ECC/blob/4adeee6732a12d1540f49a4d50a38ce8c97f9a53/skills/continuous-learning-v2/SKILL.md)
- Use for: Recording corrections, error fixes, and repeated workflows from future Claude Code sessions as confidence-scored instincts, then clustering them into candidate skills or rules. It complements one-off session distillation; it cannot read past sessions.
- Requirements: Bash, Python 3, and git. Its scripts assume the Claude Code path `~/.claude/skills/continuous-learning-v2/`, so it is effectively Claude Code-only.
- Archive limit: Observation runs through `PreToolUse` and `PostToolUse` hooks in Claude Code settings. The archive does not manage hooks, so the installed skill stays passive until those hooks are added separately. The background observer, which starts Claude subprocesses and uses API credits, is off by default in `config.json`.
- Archive rule: Treat evolved skills and promoted instincts as proposals. Move accepted ones into this repository (`skills/`, `instructions/`, or `registry.json`) rather than leaving them in the skill's own data directory, where the archive does not track them.
- Privacy: Observations, including prompts and tool output with credentials redacted, are stored locally under `~/.local/share/ecc-homunculus/`. Never commit them to this public repository.
- Provenance: Author [Affaan Mustafa](https://affaanmustafa.com/) describes himself as co-lead of compute trading at Jump Trading after Jump acquired his startup Itô; this is self-reported and not independently verified, and the role concerns compute markets rather than options research.
- Example prompt: "Use continuous-learning-v2 to show my current instincts for this project and suggest which ones are ready to promote. Do not write any files yet."

### 13. Distill shared principles from skills into rules

- Skill: `rules-distill`
- Source: [affaan-m/ECC](https://github.com/affaan-m/ECC/blob/4adeee6732a12d1540f49a4d50a38ce8c97f9a53/skills/rules-distill/SKILL.md)
- Use for: Finding principles that recur in two or more installed skills and proposing them as file-type or global rules, with evidence and a verdict per candidate.
- Requirements: Bash and `jq`; the ability to start sub-agents.
- Archive rule: By default it reads and edits `~/.claude/rules`, which the archive overwrites. Pass this repository's rules directory instead (`bash ~/.claude/skills/rules-distill/scripts/scan-rules.sh <repo>/instructions/rules`), apply approved changes to `instructions/`, then rebuild and reinstall. Rule files here need the archive's `description` and `globs` frontmatter.
- Provenance: Same author as `continuous-learning-v2`; see that entry.
- Example prompt: "Use rules-distill on the installed skills. Compare candidates against this repository's instructions/rules and instructions/global.md, propose changes with evidence, and wait for my approval before editing."

### 14. Hand work off to a fresh agent

- Skill: `handoff-prompt`
- Source: [skills/handoff-prompt](skills/handoff-prompt/SKILL.md)
- Use for: Continuing work in a new session, another tool, or a different model; writing the kickoff prompt for a design, implementation, or experiment phase.
- Workflow: Fill five slots (role and task, read first, settled decisions, deliverables, working rules), look up factual gaps, ask the user only about decisions, draft, then run a cold-read test with a fresh sub-agent or a self-review.
- Output: One prompt in a code block, in the language the user will use with the next agent. It is saved to a file only on request.
- Example prompt: "Use handoff-prompt to write the kickoff prompt for a new session that designs the rolling-training pipeline. Design only; list the open decisions."

### 15. Independently review a proposed plan

- Skill: `plan-review`
- Source: [skills/plan-review](skills/plan-review/SKILL.md)
- Use for: Having a zero-memory reviewer audit a proposed plan against the original user request and repository files before approving it. Use `grill-me` instead for interactive questioning with the user, and `code-review` for reviewing code diffs.
- Requirements: A fresh read-only subagent in the active tool (default). If the host (for example some GitHub Copilot setups) cannot spawn a fresh subagent, the skill stops and tells the user instead of self-reviewing.
- Cross-vendor review: Disabled by default so repository content is never sent to another vendor automatically. Enable locally via `PLAN_REVIEW_CLI` (for example `claude` or `codex`) or by explicitly naming another CLI in the prompt; requires that CLI to be installed and authenticated.
- Example prompt: "Use plan-review to independently check this proposed plan against my original request and the repo files before we edit anything."
