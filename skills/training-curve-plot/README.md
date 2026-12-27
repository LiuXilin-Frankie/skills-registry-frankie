# training-curve-plot

An agent skill for readable ML training and evaluation curves. Highlight candidates and controls, retain background runs, mark actual selected checkpoints, and compare only compatible baselines. Exports PNG and SVG using Matplotlib.

![Synthetic training curves with highlighted candidates, controls and a baseline](examples/preview.png)

## Install and try it

This skill is part of [skills-registry-frankie](https://github.com/LiuXilin-Frankie/skills-registry-frankie). Install it with that repository's installer, then follow [INSTALL.md](INSTALL.md) to prepare Python and render the example.

Then ask your agent:

> Use training-curve-plot to compare the runs in metrics.json. Highlight model A and its control, use the supplied selected checkpoints, and export PNG and SVG.

## Plot your own data

Supply a local JSON file in the [input format](references/input-format.md), or adapt [demo.json](examples/demo.json).

The helper draws supplied data; it does not fetch tracker records, rank models, select checkpoints, or infer missing observations. The helper checks that contracts are equal; the caller must verify that the underlying evaluations actually match. CSV and tracker exports need conversion first. Plotting works offline after dependencies are installed.

## Run the tests

Run this from the skill directory, in an environment with `requirements.txt` installed:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -p 'test_*.py'
```

## License

[MIT](LICENSE).
