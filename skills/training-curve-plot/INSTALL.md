# Prepare Python and run

The archive installer copies this skill but does not install its Python dependency.

## Run the example

Python 3.12 is recommended. Create the virtual environment **outside** the installed skill directory (for example under `~/.venvs/training-curve-plot` or inside your project) so reinstalling the archive does not delete it:

```bash
python3.12 -m venv ~/.venvs/training-curve-plot
~/.venvs/training-curve-plot/bin/python -m pip install -r <skill-directory>/requirements-lock-py312.txt
~/.venvs/training-curve-plot/bin/python <skill-directory>/scripts/plot_example.py --output demo-output
```

This writes `demo-output.png` and `demo-output.svg`. On Windows, create the environment with `py -3.12 -m venv "$env:USERPROFILE\.venvs\training-curve-plot"` and use `Scripts\python.exe`. The example data is synthetic.

For Python 3.13 or newer, use `requirements.txt` instead of the Python 3.12 lock file so that pip can select compatible transitive dependencies. These Python versions require separate verification. If `python3.12` is unavailable, install Python 3.12 or select an available interpreter explicitly.

To plot your own records, pass `--input /path/to/your.json` in the [input format](references/input-format.md).

## Dependencies

Matplotlib only. `requirements.txt` lists the direct dependency; `requirements-lock-py312.txt` pins the full Python 3.12 closure, and other Python versions may need a fresh resolve. Plotting needs no network, GPU, tracking service, or other skill.
