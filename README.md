# Open Skill Registry

My personal harness archive: one source of truth for user-level skills, global instructions, and file-type rules across Claude Code, Codex, Copilot, and Antigravity.

In my mind, using AI better to work more efficiently and making AI-written code more readable and maintainable are the same thing. This repo exists to do both.

## How the workflow runs

Non-trivial work follows four stages. Global instructions enforce the gates; skills plug into each stage on demand.

```mermaid
flowchart TD
    U1(["User: state goal or request"]) --> M1["Agent: inspect repo & data (read-only)"]

    subgraph S1["Stage 1: Define What (Requirements & Specs)"]
        M1 --> D1{"Needs clarification or a spec?"}
        D1 -- "Unclear goals" --> GR["grilling: stress-test goals & trade-offs with User"]
        D1 -- "Model / spec change" --> DOC["quant-trading-model-doc / doc-coauthoring: update spec (cold-read & User approval before model edits)"]
    end

    D1 -- "Already clear" --> D2
    GR --> D2
    DOC --> D2

    subgraph S2["Stage 2: Plan How (Approach & Gate)"]
        D2{"Need two independent approaches?"}
        D2 -- "Yes (manual)" --> DP["dual-plan: independent Plan A + external/subagent Plan B -> verify & synthesize"]
        D2 -- "No" --> PL["Agent: draft implementation plan"]
        DP --> PR["plan-review -> cold-review (global.md gate, optional COLD_REVIEW_CLI=auto)"]
        PL --> PR
        PR --> U2{"User approves plan?"}
        U2 -- "Revise" --> PL
    end

    U2 -- "Approved" --> CODE

    subgraph S3["Stage 3: Implement & Refine"]
        CODE["Agent: execute plan end to end & run checks"] --> SIMP["Optional code-simplifier: simplify diff, prove same outputs"]
    end

    SIMP --> OPT

    subgraph S4["Stage 4: Audit & Deliver"]
        OPT["Optional audit: code-review (standards/spec) or spec-to-code (contract compliance)"] --> CR2["cold-review (global.md gate): check final diff vs approved plan"]
        CR2 --> FIX{"Defects or drift from plan?"}
        FIX -- "Yes: fix & rerun checks" --> CODE
        FIX -- "No" --> U3(["User: receive report & remaining recommendations"])
    end

    HO["Side path - handoff-prompt: self-contained kickoff for a fresh session (checked via cold-review)"] -.-> U3
```

See [skill_maps.md](skill_maps.md) for details on each skill, including standalone learning (`socratic-tutor`) and plotting skills.

## Repo structure

The repo has three parts:

1. Harness sources: what actually gets installed, in three levels:
   - instruction harness: `instructions/global.md`, installed as the always-on `CLAUDE.md`, `AGENTS.md`, `copilot-instructions.md`, or `GEMINI.md`;
   - rule harness: `instructions/rules/*.md`, installed per tool and scoped by `globs` (via a pointer list in Codex);
   - skill harness: `skills/` for locally maintained skills and `registry.json` as the manifest (including pinned third-party skills), loaded on demand from their descriptions.
2. Engineering files: `targets.json` declares the supported tools and paths, `scripts/build.py` renders the sources into `dist/`, `scripts/check.py` validates them, and `install/` performs the install.
3. Docs and guidelines: `docs/skills.md` as the catalog, `skill_maps.md` for task → skill mapping, `docs/` for installation and maintenance, and `AGENTS.md` for agents working in this repo.

## The three harness levels

The levels differ in when the agent reads them. The more often something loads, the shorter it must be.

| Level | Loaded | Answers |
| --- | --- | --- |
| Global instructions | Every session | How should the agent work with me? |
| File-type rules | When a matching file is touched | How should this kind of file be written? |
| Skills | When a task calls for one | How is this specific job done well? |

### Global instructions

One short file, always on. It holds my working rules, not project knowledge:

- Planning and execution: no changes without approval. Once a plan is approved, finish it without asking at every step, then have the result reviewed.
- Coding: state assumptions, write the minimum, keep edits surgical, turn tasks into checkable goals.
- Communication: conclusion first, short replies, tables for plans and comparisons.
- Research and experiments: no look-ahead information, justified parameters, experiments on a separate branch.
- Documents and handoffs: docs before code, and handoffs that a fresh agent can act on alone.
- Machine safety: never touch the proxy, VPN, DNS, or firewall.

Project-specific rules do not belong here. They go in that project's own `AGENTS.md`.

### File-type rules

Style rules that load only for matching files, so they cost nothing the rest of the time:

- `python.md` for `*.py`, condensed from the Google Python Style Guide.
- `markdown.md` for `*.md`, condensed from the Google Markdown style guide.
- `html-css.md` for `*.html` and `*.css`, condensed from the Google HTML/CSS Style Guide.

A project's own formatter and linter configuration always wins over these files.

### Skills

Skills are loaded on demand, so they cost nothing until a task calls for one. They follow the way I work:

1. Think and plan
   - `grilling`: stress-test a plan or idea with hard questions.
   - `plan-review`: have zero-memory reviewers check a plan before I approve it.
   - `socratic-tutor`: learn a topic through questions, and get assessed on it.
   - `dual-plan`: generate independent plans from two models, verify claims, and synthesize one (manual-only).
2. Write documents
   - `doc-coauthoring`: restructure or draft specs and decision documents without losing content.
   - `quant-trading-model-doc`: document a quant trading model before changing it.
   - `handoff-prompt`: hand the current work to a fresh agent.
   - `writing-for-agents`: write skills, `AGENTS.md`, and other files that agents read.
3. Review work
   - `cold-review`: have zero-memory reviewers check a document or finished code. The other skills run their reviews through it.
   - `code-review`: review changes against repo standards and the original spec.
   - `spec-to-code`: audit whether the code does what the spec says.
   - `code-simplifier`: simplify recent changes without changing behavior.
4. Plot results
   - `training-curve-plot`: compare training and evaluation curves in one readable figure.
   - `data-visualization`: pick chart types and build Python plots with Matplotlib, Seaborn, or Plotly.
   - `lightweight-charts`: build interactive financial market charts with TradingView Lightweight Charts.

The [task and skill map](skill_maps.md) says which skill to use for which task. The [skill catalog](docs/skills.md) lists sources, pinned commits, and licenses.

## How a change reaches my machines

1. Edit a source: `instructions/`, `skills/`, or `registry.json`.
2. Run `python3 scripts/build.py` to render `dist/`, and `python3 scripts/check.py` to validate.
3. Commit, pull on each machine, and run the installer.

## Install

```bash
bash install/install.sh --dry-run
bash install/install.sh
```

```powershell
powershell -ExecutionPolicy Bypass -File install\install.ps1 -DryRun
powershell -ExecutionPolicy Bypass -File install\install.ps1
```

The installer asks which tools to manage, prints every planned change, and waits for confirmation. It needs no Node.js, Python, or git. At the end it shows whether `COLD_REVIEW_CLI` is enabled (`auto`) or unset.

One warning: the archive fully owns the skills, instructions, and rules of each selected tool. Anything not in the archive is removed, after a backup. Read the [installation guide](docs/installation.md) before the first run.

## Principles

- One source, every tool. Write once, install everywhere.
- User-level only. The installer never touches a project.
- Pinned, not copied. The few third-party skills stay upstream, reviewed and pinned to a full commit SHA.
- Few and good. One primary skill per task, and only for tasks I do often.
- Public and generic. Nothing private, nothing machine-specific.

## Documentation

- [Skill catalog](docs/skills.md)
- [Task and skill map](skill_maps.md)
- [Installation](docs/installation.md)
- [Maintenance](docs/maintenance.md)
- [Agent guidelines](AGENTS.md)

## Good articles

- [The components of agent memory](https://www.anthropic.com/research/components-of-agent-memory)
- [How the Claude Code team does code review](https://claude.dev/blog/solving-code-review-at-anthropic/)

## License

This repository is available under the [MIT License](LICENSE), except subdirectories that carry their own license, such as `skills/spec-to-code/` (CC-BY-SA-4.0). Third-party skills remain under their upstream licenses.