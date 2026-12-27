---
description: Python coding conventions
globs: ["**/*.py"]
---
<!-- Condensed from the Google Python Style Guide (CC BY 3.0): https://google.github.io/styleguide/pyguide.html. The rules on shallow nesting and forwarding functions are additions (PEP 20, "Flat is better than nested"; Ousterhout's "pass-through methods"). -->
# Python

Follow the surrounding code and the project's formatter and linter configuration; they override this file. Match the formatter's style in code you write, and do not reformat untouched lines.

## Language rules
- Imports: `import x` for packages and modules; `from x import y` only where `y` is a module. Names from `typing`, `collections.abc`, and `typing_extensions` are exempt. Use `as` only for name conflicts, long or generic names, or standard abbreviations (`np`). Prefer absolute imports.
- Exceptions: prefer built-ins (`ValueError` for a violated precondition); custom ones inherit from an existing class and end in `Error`. Never use `assert` for validation or logic; it is fine in pytest tests and for sanity checks that could be removed without breaking the code. Never use a bare `except:` or catch `Exception`, except to re-raise or at a top-level isolation point. Keep `try` bodies minimal and use `finally` for cleanup.
- Do not nest a function unless it closes over a local value other than `self` or `cls`. Framework-required inner classes (`Meta`, `Config`) are fine. If a helper must be hidden, use a module-level `_name`.
- Comprehensions: at most one `for` and one `if`; otherwise write a loop. Optimize for readability, not conciseness.
- Use a conditional expression only when each part fits on one line, and a lambda only when it is short; otherwise use an `if` statement or a `def`.
- No mutable or call-evaluated default arguments; default to `None` and create inside.
- Use implicit falsiness for sequences (`if seq:`), but test `is None` for None, including defaults (`if x is None: x = []`, not `x = x or []`). Compare known integers explicitly (`i % 10 == 0`), but not `len()` results (`if not users:`). NumPy arrays can raise in a boolean context; use `.size`. Never `== False`.
- When adding or changing a public function, annotate its signature. Manage files, sockets, and similar resources with `with`.
- Numerical and time-series code: align indexes explicitly, use as-of joins to prevent look-ahead leakage, keep timezones explicit, handle `NaN` propagation deliberately, and set explicit random seeds for reproducible runs.

## Style rules
- Keep functions focused. Consider splitting past about 40 lines only where it clarifies; do not split just to shorten, and do not restructure existing long functions unless the task needs it.
- In code you write, keep nesting shallow: use early returns, guard clauses, and `continue` instead of nested `if`/`else`; extract a block only when it has a clear name and purpose.
- Do not write a function whose body only forwards to another call (`return other(...)`) unless it adds logic, validation, a necessary rename, or a stable public interface.
- Executable modules put logic in `main()` behind `if __name__ == '__main__'`; importing a module must not run I/O or heavy work.
- Names are descriptive: no abbreviations made by deleting letters and no needless type in the name (`id_to_name_dict`). Single letters only for counters, `e`, `f`, and established mathematical notation (cite the source in a comment). Related classes and functions share a module.
- Non-test modules start with a docstring describing contents and usage.
- Docstrings use `"""`: a one-line summary (at most 80 characters, ends with a period), a blank line, then details. Required for public APIs, non-trivial functions, and non-obvious logic. They let a caller use the function without reading its body and describe behavior, not implementation (put that in comments). Use `Args:`, `Returns:` (omit if it returns None), `Raises:` unless the name and signature make a one-line docstring sufficient; do not list exceptions raised for API misuse. Omit docstrings that only restate the name.
- Comment tricky code (intent or approach); never restate what the code does.
