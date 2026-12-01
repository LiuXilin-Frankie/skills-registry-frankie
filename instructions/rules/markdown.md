---
description: Markdown writing conventions
globs: ["**/*.md"]
---
<!-- Condensed from the Google Markdown style guide (CC BY 3.0): https://google.github.io/styleguide/docguide/style.html -->
# Markdown

- Keep documentation minimal: a few accurate documents beat a sprawling set.
- For new human-facing documents, use this layout unless the file type has its own: one H1 (close to the filename), a 1-3 sentence introduction for a newcomer, H2 and deeper sections, and optionally a "See also" section. Do not restructure existing documents or agent files (`AGENTS.md`, `CLAUDE.md`, `SKILL.md`) to fit it.
- Use ATX headings (`#`). Give every new heading a unique, fully descriptive name ("Foo example", not "Example").
- Use real numbers in numbered lists (1., 2., 3.).
- Use fenced code blocks and always declare the language; do not use indented code blocks. Split a long single shell command across lines with a trailing backslash so it still pastes as one command; do not add backslashes between separate commands.
- Link text must describe the target; never "here", "link", or the bare URL. Drop unnecessary URL parameters.
- Use a table only for short, uniform data compared across rows and columns; otherwise use lists or subheadings.
- Prefer plain Markdown over HTML.
- Prefer "If A, do B" over "Do B if A", and "Do C because D" over "D, so C", so readers can skip.
