# Open Skill Registry

My personal harness archive: one source of truth for user-level skills, global instructions, and file-type rules across Claude Code, Codex, Copilot, and Antigravity.


## Why I need this
+ insipred by anthropic articals [The components of agent memory](https://www.anthropic.com/research/components-of-agent-memory) and [How the Claude Code team does code review](https://claude.dev/blog/solving-code-review-at-anthropic/)
+ in my mind, `using AI better to increase efficiency much more` and `making AI written code more readable and maintainable` are the same thing.


## AI skill map
skills in this repo can be dive into the following categories:
1. research skills:
    + 
2. proj builkding skills:
3. code review skills:
4. plot skills:
5. harness skills:

## Principles

- GitHub-hosted and open source only.
- Install one named skill without installing the rest of its source repository.
- Support GitHub Copilot, Codex, Claude Code, and Cursor by default.
- Use the open-source [`skills` CLI](https://github.com/vercel-labs/skills) through `npx`.
- Install into the current repository only, never into a user-level directory.

## Documentation

- [Skill registry](skills.json)
- [Task and skill map](skill_maps.md)
- [Installation](docs/installation.md)
- [Registry maintenance](docs/maintenance.md)
- [Agent guidelines](AGENTS.md)

## License

Registry metadata and documentation are available under the [MIT License](LICENSE). Each listed skill remains under its upstream license.
