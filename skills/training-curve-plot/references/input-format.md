# JSON input for the example renderer

Use this format when running `scripts/plot_example.py --input <file>`. Paths are local; JSON must be UTF-8 and no larger than 2 MiB. The complete synthetic example is [demo.json](../examples/demo.json).

```json
{
  "contract": {"sample": "validation-v1", "metric": "accuracy", "unit": "percent"},
  "highlights": ["model-A"],
  "series": [{
    "id": "model-A",
    "x": [1000000, 2000000, 3000000],
    "y": [72, null, 78],
    "selected_x": 3000000,
    "contract": {"sample": "validation-v1", "metric": "accuracy", "unit": "percent"}
  }],
  "baselines": [{
    "label": "Frozen reference",
    "value": 70,
    "contract": {"sample": "validation-v1", "metric": "accuracy", "unit": "percent"}
  }],
  "x_scale": 1000000,
  "xlabel": "Exposure (million examples)",
  "ylabel": "Validation accuracy (%)",
  "title": "Model A on validation-v1",
  "footer": "Synthetic example. Checkpoint supplied by the caller."
}
```

| Field | Required | Meaning |
| --- | --- | --- |
| `contract` | Yes | Nonempty object defining the panel's evaluation identity. Include relevant sample, metric, unit, weighting, window and evaluation rules. |
| `series` | Yes | Nonempty array of runs. |
| `highlights` | Yes | Array of run IDs to emphasize. May be empty. Unknown IDs fail. |
| `baselines` | No | Array of objects with `label`, finite numeric `value`, and matching `contract`; optional Matplotlib `color`. |
| `title`, `xlabel`, `ylabel`, `footer` | No | Display text. Label axes with actual units. |
| `x_scale` | No | Positive divisor for displayed x coordinates; default `1`. Raw input units remain unchanged. |

Each series requires a unique nonempty string `id`, a nonempty strictly increasing numeric `x` array, a same-length `y` array of numbers or `null`, and a matching `contract`. Optional fields are `label`, Matplotlib `color`, `linestyle`, and `selected_x`.

`selected_x` must equal an actual x coordinate with a nonmissing y value, in raw input units. It marks the checkpoint already chosen by your selection rule, not necessarily the largest y value. Markers appear on highlighted runs only. Negative metrics are allowed. NaN, infinity, booleans and numeric strings are rejected as coordinates.

Contract objects must match the panel contract exactly, including fields and values; object key order is irrelevant. Equality does not prove scientific comparability. The caller must review the source data and supply an accurate contract. Put different evaluation populations or units in separate panels.

Omitting a record does not tell the helper that validation was missed. Insert its x value with `null` in y to create a visible gap. No values are interpolated or filled in. Default highlight colors cycle through distinct colors; supply explicit colors for consistent run colors across panels.

## Common errors

- **Evaluation contract differs:** review evaluation meaning; use separate panels for incompatible series. Do not relabel mismatched data just to pass validation.
- **Selected checkpoint must be an actual finite record:** use a recorded raw x value whose y is not `null`.
- **Matching lengths and increasing exposures:** pair every x with a y and order records by strictly increasing x; resolve duplicates according to the data source.
- **No module named matplotlib:** install the requirements using the same Python interpreter that runs the script.
