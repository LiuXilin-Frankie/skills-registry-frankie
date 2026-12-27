# Quant Trading Model Doc

An Agent Skill for writing and maintaining quant trading model documentation. It makes model inputs, outputs, formulas, calibration procedures, information boundaries, and fallback rules explicit and reproducible.

Use it to document a new model, fill gaps in existing documentation, or update documentation when model parameters or logic change.

[Source on GitHub](https://github.com/LiuXilin-Frankie/skills-registry-frankie/tree/main/skills/quant-trading-model-doc)

## Installation

This skill is part of [skills-registry-frankie](https://github.com/LiuXilin-Frankie/skills-registry-frankie). Install it with that repository's installer.

## Usage Examples

After installation, ask your agent to:

- "Document this pricing model based on the existing code."
- "I want to change the model's calibration window. Update the affected documentation first."
- "Check whether another person could reproduce this model from its documentation."

## How It Works

- Reads existing code and documentation, distinguishing confirmed facts, proposed values, and unknowns.
- Updates documentation in proportion to the change, with particular attention to information boundaries and fallback rules.
- Checks documentation completeness, runs a cold-reviewer builder check for new models, and lists items that need confirmation.
- Requests approval of the relevant documentation before changing code that affects model results. A single approval of a plan together with its model-document diff approves the document, and users can explicitly opt out.

This skill does not execute trades. Documentation completeness does not establish model correctness.

## Requirements

- **Usage:** An AI coding tool that supports Agent Skills.
- **Document validation:** Python 3, with no third-party Python packages required.

## Document Validation

From a clone of this repository, run:

```bash
python3 skills/quant-trading-model-doc/scripts/check_doc.py /path/to/model-document.md
```

The checker reports missing or empty sections, empty tables, broken local file links, and proposed values without reasons. It also lists unresolved items for review. It does not verify formulas or model correctness.

## License

Licensed under the [MIT License](LICENSE).
