# Spec to Code

A portable specification-to-implementation audit skill adapted from Trail of Bits' `spec-to-code-compliance`. It checks documented requirements, traces enforcement through code, and reports consequential undocumented behavior without rewriting the specification or implementation.

## Install

This skill is part of [skills-registry-frankie](https://github.com/LiuXilin-Frankie/skills-registry-frankie). Install it with that repository's installer.

The skill name is `spec-to-code`. Every required prompt, reference, and helper is inside the installed directory. No Trail of Bits plugin, registered checker agent, or external workflow runtime is required.

## Use

Ask your agent:

> Use spec-to-code to audit src/model against docs/model-spec.md. Check formulas, units, prediction-time information boundaries, fallback paths, and each documented SQL dialect/version guarantee. Produce evidence and an explicit coverage report. Do not modify code or requirements.

The core workflow needs file reading, search, and report output. When fresh subagents are available and permitted, it uses independent checker and refuter contexts. Otherwise it stops and asks; if you accept, it runs in **basic mode**, clearly marking findings as not independently verified.

Python 3 is optional for record validation; the helper uses only the standard library:

```sh
python3 <installed-skill-directory>/scripts/validate_report.py <audit-output>/records.json
```

The validator catches missing requirement results, unsupported verdicts, absent search evidence, and inconsistent declared reviewer identities. Missing Python does not block the audit; manual record checking is the documented fallback. [SKILL.md](SKILL.md) states what a passing validation does and does not establish.

## Compatibility

The skill uses only ordinary agent tools. The archive installs it for Claude Code, Codex, GitHub Copilot, and Antigravity. Independent mode depends on the host's actual subagent capability and session permissions; basic mode runs only after you accept it. Full audits have not been tested end to end in any of them.

To run the validator's unit tests, run this from the skill directory:

```sh
python3 -m unittest discover -s tests -v
```

## Provenance and license

Adapted from **Trail of Bits / Omar Inuwa**, under **CC-BY-SA-4.0**. This derivative uses the same license; see [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md) for the pinned upstream revision and modifications. This project is maintained independently by LiuXilin-Frankie and does not imply upstream endorsement.
