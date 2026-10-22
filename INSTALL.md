# Install and run

## Install the skill

Requires Node.js 22 or newer. After the npm release is published, run from the project that should use the skill:

```bash
npx training-curve-plot@0.1.0 install
```

This installs to `.agents/skills/training-curve-plot`. For Claude Code, add `--dir .claude/skills`; other agents can use `--dir <skills-directory>`. Existing destinations are never overwritten. Move the old folder aside to upgrade, or remove that skill folder to uninstall. Python dependencies are not installed automatically. `agents/openai.yaml` is optional Codex UI metadata.

Before npm publication, use `node bin/cli.js install` from the source checkout, or run the executable from a locally installed npm tarball.

## Run the example

Python 3.12 recommended. Run the following from the installed skill folder (normally `.agents/skills/training-curve-plot`) or the source checkout:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock-py312.txt
.venv/bin/python scripts/plot_example.py --output demo-output
```

This writes `demo-output.png` and `demo-output.svg`. On Windows create the environment with `py -3.12 -m venv .venv` and use `.venv\Scripts\python.exe`. The example data is synthetic.

For Python 3.13 or newer, use `requirements.txt` instead of the Python 3.12 lock file so pip can select compatible transitive dependencies. These Python versions require separate verification. If `python3.12` is unavailable, install Python 3.12 or select an available interpreter explicitly.

To plot your own records, pass `--input /path/to/your.json` using the [input format](references/input-format.md) or `examples/demo.json`:

- `highlights` lists the models to emphasise.
- `selected_x` is the already-selected checkpoint exposure; the script never reselects the best.
- Every series and baseline `contract` must match the panel's evaluation contract.
- Use `null` for a missing value so the line breaks.

## Dependencies

Matplotlib only. `requirements.txt` lists the direct dependency; `requirements-lock-py312.txt` pins the full Python 3.12 closure (other Python versions may need a fresh resolve); `DEPENDENCIES.json` records versions and their relationships. Plotting needs no network, GPU, tracking service or other skill.
