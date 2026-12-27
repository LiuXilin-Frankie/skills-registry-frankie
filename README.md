# Open Skill Registry

My personal harness archive: one source of truth for user-level skills, global instructions, and file-type rules across Claude Code, Codex, Copilot, and Antigravity.

In my mind, using AI better to work more efficiently and making AI-written code more readable and maintainable are the same thing. This repo exists to do both.

## How the workflow runs

Non-trivial work follows four stages. Global instructions enforce the approval, review, and safety gates; skills plug into each stage on demand.

```mermaid
flowchart TD
    U1(["User: state goal or request"]) --> M1["Agent: inspect repo & data (read-only)"]

    subgraph S1["Stage 1: Define What (Requirements & Specs)"]
        M1 --> D1{"Needs clarification or a spec?"}
        D1 -- "Unclear goals" --> GR["grilling: stress-test goals & trade-offs with User"]
        D1 -- "Model / spec change" --> DOC["quant-trading-model-doc / doc-coauthoring: update spec (builder check for new models)"]
    end

    D1 -- "Already clear" --> D2
    GR --> D2
    DOC --> D2

    subgraph S2["Stage 2: Plan How (Approach & Approval)"]
        D2{"Need two independent approaches?"}
        D2 -- "Yes (manual)" --> DP["dual-plan: independent Plan A + external/subagent Plan B -> verify & synthesize"]
        D2 -- "No" --> PL["Agent: draft implementation plan"]
        DP --> U2
        PL --> PR["Optional cold-review: audit plan when a wrong approach is costly"]
        PR --> U2{"User approves plan (and model doc diff)?"}
        U2 -- "Revise" --> PL
    end

    U2 -- "Approved" --> CODE

    subgraph S3["Stage 3: Implement & Refine"]
        CODE["Agent: execute plan end to end & run checks"] --> SIMP["Optional code-simplifier: simplify diff, prove same outputs"]
    end

    SIMP --> CR2

    subgraph S4["Stage 4: Risk-Based Review & Deliver"]
        CR2["Risk-based cold-review: check final diff for model, interface, or costly changes"]
        CR2 --> FIX{"Defects or drift from plan?"}
        FIX -- "Yes: fix & rerun checks" --> CODE
        FIX -- "No" --> U3(["User: receive report & remaining recommendations"])
    end

    HO["Side path - handoff-prompt: self-contained kickoff for a fresh session (subagent cold-read)"] -.-> U3
```

See [docs/skills.md](docs/skills.md) for when to use each skill, including standalone learning (`socratic-tutor`) and plotting skills.

## Repo structure

The repo has three parts:

1. Harness sources: what actually gets installed, in three levels:
   - instruction harness: `instructions/global.md`, installed as the always-on `CLAUDE.md`, `AGENTS.md`, `copilot-instructions.md`, or `GEMINI.md`;
   - rule harness: `instructions/rules/*.md`, installed per tool and scoped by `globs` (via a pointer list in Codex);
   - skill harness: `skills/` for locally maintained skills and `registry.json` as the manifest (including pinned third-party skills), loaded on demand from their descriptions.
2. Engineering files: `targets.json` declares the supported tools and paths, `scripts/build.py` renders the sources into `dist/`, `scripts/check.py` validates them, and `install/` performs the install.
3. Docs and guidelines: `docs/skills.md` for the skill catalog and selection guide, `docs/` for installation and maintenance, and `AGENTS.md` for agents working in this repo.

## The three harness levels

The levels differ in when the agent reads them. The more often something loads, the shorter it must be.

| Level | Loaded | Answers |
| --- | --- | --- |
| Global instructions | Every session | How should the agent work with me? |
| File-type rules | When a matching file is touched | How should this kind of file be written? |
| Skills | When a task calls for one | How is this specific job done well? |

### Global instructions

One short file, always on. It holds my working rules, not project knowledge:

- Planning and execution: no changes without approval. Once a plan is approved, finish it without asking at every step, and run one risk-based cold review for model, interface, or hard-to-undo changes.
- Coding: state assumptions, write the minimum, keep edits surgical, turn tasks into checkable goals.
- Communication: conclusion first, short ordinary replies (plans, reviews, and recaps exempt), tables for plans and comparisons.
- Research and experiments: no look-ahead information, justified parameters, experiments on a separate branch.
- Documents and handoffs: docs before code, and handoffs that a fresh agent can act on alone.
- Machine safety: never touch proxy, VPN, DNS, or firewall; never hide shell history, bypass execution policies, probe credentials, or touch live trading orders and production data without a direct instruction.

Project-specific rules do not belong here. They go in that project's own `AGENTS.md`.

### File-type rules

Style rules that load only for matching files, so they cost nothing the rest of the time:

- `python.md` for `*.py`, condensed from the Google Python Style Guide with numerical hygiene notes.
- `markdown.md` for `*.md`, condensed from the Google Markdown style guide.
- `html-css.md` for `*.html` and `*.css`, condensed from the Google HTML/CSS Style Guide.

A project's own formatter and linter configuration always wins over these files.

### Skills

Skills load their full instructions on demand; only their short descriptions stay in context. They follow the way I work:

1. Think and plan
   - `grilling`: stress-test a plan or idea with hard questions.
   - `dual-plan`: generate independent plans from two models, verify claims, and synthesize one (manual-only).
   - `socratic-tutor`: learn a topic through questions, and get assessed on it.
2. Write documents
   - `doc-coauthoring`: restructure or draft specs and decision documents without losing content.
   - `quant-trading-model-doc`: document a quant trading model before changing it.
   - `handoff-prompt`: hand the current work to a fresh agent.
   - `writing-for-agents`: write skills, `AGENTS.md`, and other files that agents read.
3. Review and simplify
   - `cold-review`: have zero-memory reviewers check a proposed plan, finished diff, or new model document (with optional quant/SQL checks and `~/.cold-review-auto` external CLIs).
   - `code-simplifier`: simplify recent changes without changing behavior.
4. Plot results
   - `training-curve-plot`: compare training and evaluation curves in one readable figure.
   - `data-visualization`: pick chart types and build Python plots with Matplotlib, Seaborn, or Plotly.
   - `lightweight-charts`: build interactive financial market charts with TradingView Lightweight Charts.

See the [skill catalog](docs/skills.md) for when to use each skill, and [registry.json](registry.json) for sources, pinned commits, and licenses.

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
.\install\install.ps1 -DryRun
.\install\install.ps1
```

The installer asks which tools to manage, prints every planned change, and waits for confirmation. It needs no Node.js, Python, or git. At the end it reports whether `~/.cold-review-auto` exists to enable external CLIs.

One warning: the archive fully owns the skills, instructions, and rules of each selected tool. Anything not in the archive is removed, after a backup. Read the [installation guide](docs/installation.md) before the first run.

## Principles

- One source, every tool. Write once, install everywhere.
- User-level only. The installer never touches a project.
- Pinned, not copied. The few third-party skills stay upstream, reviewed and pinned to a full commit SHA.
- Few and good. One primary skill per task, and only for tasks I do often.
- Public and generic. Nothing private, nothing machine-specific.

## Documentation

- [Skill catalog](docs/skills.md)
- [Installation](docs/installation.md)
- [Maintenance](docs/maintenance.md)
- [Agent guidelines](AGENTS.md)

## Good articles

- [The components of agent memory](https://www.anthropic.com/research/components-of-agent-memory)
- [How the Claude Code team does code review](https://claude.dev/blog/solving-code-review-at-anthropic/)

## License

This repository is available under the [MIT License](LICENSE), except where a subdirectory carries its own license. Third-party skills remain under their upstream licenses.