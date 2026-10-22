"""Render a self-contained demo or an explicit local JSON file to PNG/SVG."""
import argparse
import json
from pathlib import Path

try:
    import matplotlib
except ModuleNotFoundError:
    raise SystemExit("Matplotlib is missing. Install requirements.txt with this Python interpreter; see INSTALL.md.")
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from curve_style import draw_curves


def reject_constant(value):
    raise ValueError("nonfinite JSON constant: " + value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path,
                        default=Path(__file__).resolve().parents[1] / "examples/demo.json")
    parser.add_argument("--output", type=Path, default=Path("demo-output"),
                        help="Output prefix; .png and .svg are appended")
    args = parser.parse_args()
    fig = None
    try:
        if args.input.stat().st_size > 2 * 1024**2:
            raise ValueError("example JSON exceeds the 2MiB lightweight-record budget")
        data = json.loads(args.input.read_text(encoding="utf-8"), parse_constant=reject_constant)
        if not isinstance(data, dict):
            raise ValueError("input must be a JSON object")
        for field in ("series", "highlights"):
            if not isinstance(data.get(field), list):
                raise ValueError(f"{field} must be a JSON array")
        if not isinstance(data.get("baselines", []), list):
            raise ValueError("baselines must be a JSON array")
        fig, ax = plt.subplots(figsize=(11, 5.5))
        draw_curves(ax, data["series"], highlights=data["highlights"],
                    contract=data["contract"], baselines=data.get("baselines", []),
                    title=data.get("title", "Training trajectories"),
                    xlabel=data.get("xlabel", "Successful exposure per model"),
                    ylabel=data.get("ylabel", "Metric"), x_scale=data.get("x_scale", 1.0))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        if fig is not None:
            plt.close(fig)
        parser.error(f"Invalid input: {error}. See references/input-format.md.")
    if data.get("footer"):
        fig.text(0.015, 0.01, data["footer"], fontsize=8, wrap=True)
    fig.tight_layout(rect=[0, 0.055, 1, 1])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    paths = []
    for extension in ("png", "svg"):
        path = Path(str(args.output) + "." + extension)
        fig.savefig(path, dpi=170, metadata={"Date": None, "Creator": "training-curve-plot"} if extension == "svg" else {"Software": "training-curve-plot"})
        paths.append(str(path.resolve()))
    plt.close(fig)
    print(json.dumps({"outputs": paths, "series": len(data["series"])}))


if __name__ == "__main__":
    main()
