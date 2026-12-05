---
name: code-simplifier
description: Simplify recently changed code for clarity and maintainability without changing what it does. Use when asked to simplify, clean up, or tidy code, refactor for readability, or polish the changes made in this session.
---

# Code Simplifier

Make the code in scope easier to read and maintain while its behavior stays identical. This skill owns the scope, the order of standards, and the evidence that nothing changed. The standards themselves live in the project and in the installed rules.

## Steps

### 1. Fix the scope

Default to the code changed in this session, or the diff the user names. Widen it only when the user asks. Done when you can list the files and functions in scope.

### 2. Find the standards

Read them in this order; an earlier source wins over a later one:

1. The project's `AGENTS.md` or `CLAUDE.md`, and its formatter, linter, and type-checker configuration.
2. The installed file-type rule for the language, when one exists.
3. The style of the surrounding code.

### 3. Record the baseline

Before editing, run the project's tests that cover the scope. For numeric or model code, also name a fixed input sample and save its outputs. When no test covers the scope, the saved sample is the baseline.

### 4. Simplify

Simplify toward the reader: less nesting, fewer branches, names that say what a thing holds, one place for each piece of logic, no abstraction with a single use, and no comment that restates the code. When the compact form and the explicit form differ in readability, choose the explicit one.

Keep these identical:

- Public interfaces and signatures.
- Which exceptions are raised, and when.
- Numeric results, including evaluation order, data types, and rounding.
- Output and log formats that other code or people read.
- Every line outside the scope.

When a simplification would change any of them, leave the code as it is and list the idea as a suggestion.

### 5. Verify

Rerun the same tests and the same input sample. Numeric outputs must match the baseline exactly, or within a tolerance the project documents. Revert any edit that fails. Done when the tests pass and the outputs match.

### 6. Report

Give one line per change, then the evidence (commands run, input sample, result), then the suggestions you did not apply.
