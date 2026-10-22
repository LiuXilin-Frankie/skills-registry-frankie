# training-curve-plot

An agent skill for readable ML training and evaluation curves. Highlight candidates and controls, retain background runs, mark actual selected checkpoints, and compare only compatible baselines. Exports PNG and SVG using Matplotlib.

![Synthetic training curves with highlighted candidates, controls and a baseline](examples/preview.png)

## Install

Requires Node.js 22 or newer for the installer. After version `0.1.0` is published to npm, run from your project:

```bash
npx training-curve-plot@0.1.0 install
```

This copies the skill to `.agents/skills/training-curve-plot`. For Claude Code:

```bash
npx training-curve-plot@0.1.0 install --dir .claude/skills
```

Use `--dir <skills-directory>` for another agent's skill directory; the installer appends `training-curve-plot`. Paths containing spaces must be quoted. Installation refuses to overwrite an existing destination. To upgrade, move the old skill folder aside and install the new version. To uninstall, remove only that installed skill folder after saving any local edits.

Alternatively, `npm install -D training-curve-plot@0.1.0` downloads the npm package; then run `npx training-curve-plot install` to copy the skill into the agent's directory. There are no npm runtime dependencies or automatic install hooks. Python dependencies are a separate step.

Before publication, try the local source with `node bin/cli.js install --dir /path/to/test-skills`, or install a local tarball built with `npm pack`.

## Prepare Python and try it

Python 3.12 is recommended. From your project on macOS/Linux:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r .agents/skills/training-curve-plot/requirements-lock-py312.txt
.venv/bin/python .agents/skills/training-curve-plot/scripts/plot_example.py --output plots/demo
```

This creates `plots/demo.png` and `plots/demo.svg`. On Windows, use `py -3.12 -m venv .venv` and `.venv\Scripts\python.exe`. Adjust the skill path if you used a different `--dir`. See [INSTALL.md](INSTALL.md) for standalone use and other Python versions.

Then ask your agent:

> Use $training-curve-plot to compare the runs in metrics.json. Highlight model A and its control, use the supplied selected checkpoints, and export PNG and SVG.

中文示例：使用 $training-curve-plot 比较这批实验，突出模型 A 和对照，使用已选定的 checkpoint，输出 PNG 和 SVG。

## Your own data

Supply a local JSON file using the [input format](references/input-format.md) or adapt [demo.json](examples/demo.json):

```bash
.venv/bin/python .agents/skills/training-curve-plot/scripts/plot_example.py --input metrics.json --output plots/comparison
```

The helper draws supplied data; it does not fetch tracker records, rank models, select checkpoints, or infer missing observations. Use `null` to break a line. All plotted series and baselines must have the same declared evaluation contract. The helper checks contract equality; the caller must verify the underlying evaluation actually matches. CSV and tracker exports need conversion first. The example CLI accepts JSON up to 2 MiB; larger datasets can use the Python helper directly. Plotting works offline after dependencies are installed.

## Development and release

```bash
npm test
python3 -m unittest discover -s tests -p 'test_*.py'
npm pack --dry-run
npm pack
```

Run Python tests in an environment with `requirements.txt` installed. Installer tests include packing and installing a tarball into a temporary project. CI additionally renders an example from the installed skill on Linux, macOS and Windows with Python 3.12. A passing CI run is required before claiming those platforms are verified.

Before publishing, inspect the tarball, run the checks, verify the package name is still available, and authenticate as the intended npm owner. `npm publish --access public` publishes a new version; `npm pack` alone does not. The initial package name is `training-curve-plot`; no npm name is reserved by this repository. GitHub repository metadata can be added when the public repository URL is confirmed.

## License

[MIT](LICENSE).
