---
name: training-curve-plot
description: Plot static PNG/SVG comparisons of ML training and evaluation curves with Matplotlib, highlighting a few selected candidates and controls, fading the rest into the background, and adding aligned baselines and checkpoint markers. Use when asked to plot, compare, or diagnose training runs, learning curves, monitor-vs-validation metrics, or experiment sweeps. HTML is optional.
---

# Training curve plots

Turn training records into PNG/SVG figures that are easy to read and state their comparison basis. Use Matplotlib. Skip HTML unless the user asks for interactivity. This skill owns presentation rules; the experiment owns metrics, samples, selection rules and data access.

## Terms

- **Run**: one training job. **Exposure**: cumulative examples a run has trained on.
- **Candidate**: a run chosen for emphasis. **Control**: a same-recipe comparison run.
- **Selected point**: the checkpoint exposure picked by the task's declared selection rule.
- **Contract**: the evaluation identity that makes two numbers comparable: sample, window, horizon or exit rule, metric and unit, weights, score and checkpoint source.
- **Monitor**: a metric on a sample drawn from the training population. **Valid**: a held-out validation metric.
- **Label**: the training target or supervision a run learns from.

## Steps

1. **Fix the question.** One figure answers one question: did training improve, which model is better, which factor helps, or do Monitor and Valid diverge. Done when the question fits in the title. Deliver one main comparison figure first; add diagnostic figures only for real follow-up questions.
2. **Fix the panels and scope.** Compare Labels under one architecture, architectures under one Label, or Monitor against Valid for one model, each in its own panel. Name the candidate scope (all models, a Label subset, an architecture subset) in the panel title. Done when every panel has one scope and one contract.
3. **Choose candidates.** Take the task's declared primary metric and selection rule; user-named models come first. Pick about 3–5 candidates, plus the controls and counter-examples that carry the story. Done when the legend stays readable and every highlighted run traces to the declared rule.
4. **Choose selected points.** Mark the checkpoint the rule actually picked, labelled "current best" while the run is live. When a panel re-evaluates under a shared metric, state whether it keeps each run's own selected checkpoint or reselects on the shared metric. Done when each dot sits on an actual record.
5. **Align baselines.** Draw a baseline line only after verifying sample identity, window, horizon, metric and unit, weights, score source and checkpoint source match the panel's contract. Done when each baseline has a verified match; mismatched trajectories go in as separately labelled background.
6. **Draw.** Apply the visual defaults below, optionally via the helper.
7. **Verify and deliver.** Open the PNG and check against the list at the end. Done when every item holds.

## What to emphasise

- Same-exposure recipe controls often explain more than the global top rank. Keep a mediocre control clearly visible. Draw an important counter-signal (primary metric improves while error worsens) as its own line.
- Keep all runs in the detailed source or table. Fading is visual de-emphasis; every run stays in the results.
- Keep runs with no metric or incomplete validation in a status table, labelled with their actual state.
- Use the best point the user cares about, taken from the declared rule. Take Test results only as a final report, never for choosing highlights.
- Report metric conclusions from metrics. Task completion, tracker status and engineering sign-off say nothing about metric quality, and offline gains are offline gains.
- Compare loss only within one normalisation scale; rank across Labels on a shared evaluation metric.

## Baselines and fair comparison

- A frozen old checkpoint is a neutral dashed line labelled with its identity and exposure. It is a fixed reference value, not the old model's trajectory under new exposure.
- Compare only at exposures where records exist. Leave missing points unfilled: no zero-fill, interpolation or extrapolation. A run that ended early ends at its last record. Break the line where a planned validation point is missing and say so.
- Show Monitor and Valid side by side for trend. Their absolute gap is not pure overfitting when dates or populations differ. State units, normalisation scale and target for any error comparison.

## Visual defaults

- X axis: exposure per model, labelled with its unit (million examples). Choose steps, validation index or elapsed time when the question calls for it. Each model keeps its own exposure axis; summing exposures across models misrepresents progress.
- Highlighted lines about 2–2.5 pt; background lines about 0.8–1 pt at alpha 0.10–0.20, with the background count stated. Light grid, white plot area, no top or right spines.
- Colour encodes one factor, consistent per model across panels. Line style adds A/B or Valid/Monitor. The legend lists highlighted models and baselines; the rest are summarised as a background count.
- Selected points are small dots. Baselines stay visible.
- Axis range covers every record and selected point, including late degradation and legitimate negative values. Error plots may start above zero with clear ticks. Log axes, clipping and dual axes need a stated reason on the figure.
- Use installed fonts. When CJK glyphs are unavailable, use short English labels in the figure and explain in the user's language in the reply. Avoid installing fonts or adding network dependencies.
- Title: comparison subject, scope, stage. Footnote: shared contract, selection rule, snapshot time, and any limit that affects the conclusion.

## Delivery and verification

- Save PNG (150–200 dpi) and SVG, and show the absolute paths. No web server.
- Add a compact table when useful: model or recipe, selected exposure, primary metric at that checkpoint, baseline delta, group metrics, status. Show "pending" where Test is not done.
- Keep lightweight numeric provenance: source identity or SHA, snapshot time. Read only the light metrics the task authorises. Leave training jobs and monitors untouched.
- Check: run count, key points, best markers, baselines, units, candidate scope, unfinished items. Look at the PNG for legend overlap, text size, negative values and the full late-stage trend.

## Optional helper

For a fresh installation, prepare Python using [INSTALL.md](INSTALL.md). When accepting JSON input, consult [references/input-format.md](references/input-format.md) for fields, units and missing-value semantics.

For the recurring "multi-model highlights + background + frozen baseline" figure, import `draw_curves` from [scripts/curve_style.py](scripts/curve_style.py). It only draws and validates input. The caller supplies reviewed highlight IDs, selected exposures, the contract and the data. Use plain Matplotlib for unusual figures, following the rules above.

`series` items carry `id`, `x`, `y`, `contract`, and optionally `label`, `color`, `linestyle`, `selected_x`. `None` in `y` marks an explicit gap and draws a line break. `baselines` items carry `label`, `value`, `contract`. A contract holds only the panel's evaluation meaning; keep training Labels out of a shared evaluation contract. The experiment defines the fields.

[scripts/plot_example.py](scripts/plot_example.py) renders [examples/demo.json](examples/demo.json), a synthetic dataset, to PNG and SVG:

```bash
python scripts/plot_example.py --output demo-output
```
