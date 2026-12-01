"""Matplotlib presentation helpers; no IO, ranking, checkpoint selection or networking."""
from collections.abc import Mapping
from numbers import Real
import math


def _number(value):
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError("curve coordinates and baseline values must be numbers")
    if not math.isfinite(value):
        raise ValueError("nonfinite metric; represent an explicit missing point with None")
    return value


def _contract(item, contract):
    if not isinstance(item.get("contract"), Mapping) or dict(item["contract"]) != dict(contract):
        raise ValueError("evaluation contract differs; use a separate panel")


def draw_curves(ax, series, *, highlights, contract, baselines=(), title="",
                xlabel="Successful exposure per model", ylabel="Metric",
                x_scale=1.0, background_alpha=0.14):
    """Draw series, explicit highlights, selected points and aligned baselines.

    x_scale changes displayed units only. All x values and selected_x stay in raw
    input units. Contracts are caller-defined comparable evaluation identities.
    None breaks a line; NaN and infinity fail rather than silently disappearing.
    Returns artists for additional presentation, never selected model IDs.
    """
    series = list(series)
    baselines = list(baselines)
    if not isinstance(contract, Mapping) or not contract:
        raise ValueError("declare a nonempty evaluation contract")
    if _number(x_scale) <= 0 or not 0 < background_alpha <= 1:
        raise ValueError("invalid display scale or background alpha")
    if any(not isinstance(row, Mapping) for row in series):
        raise ValueError("series entries must be objects")
    ids = [row.get("id") for row in series]
    if (not series or any(not isinstance(key, str) or not key.strip() for key in ids)
            or len(set(ids)) != len(ids)):
        raise ValueError("series IDs must be unique and nonempty")
    if isinstance(highlights, str):
        raise ValueError("highlights must be an array of series IDs")
    highlights = set(highlights)
    if not highlights <= set(ids):
        raise ValueError("highlight ID absent from supplied series")
    prepared = []
    # Validate first: a rejected baseline must not leave a partial plot.
    for row in series:
        _contract(row, contract)
        xs = [_number(v) for v in row["x"]]
        ys = [None if v is None else _number(v) for v in row["y"]]
        if not xs or len(xs) != len(ys) or any(b <= a for a, b in zip(xs, xs[1:])):
            raise ValueError("curve points need matching lengths and increasing exposures")
        chosen = row.get("selected_x")
        if chosen is not None:
            _number(chosen)
            if chosen not in xs or ys[xs.index(chosen)] is None:
                raise ValueError("selected checkpoint must be an actual finite record")
        prepared.append((row, xs, ys))
    for baseline in baselines:
        _contract(baseline, contract)
        _number(baseline["value"])

    ax.set_facecolor("white")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(alpha=0.16)
    artists = {"curves": {}, "markers": {}, "baselines": []}
    highlight_index = 0
    for row, xs, ys in sorted(prepared, key=lambda r: r[0]["id"] in highlights):
        foreground = row["id"] in highlights
        default_color = f"C{highlight_index % 10}" if foreground else "#94a3b8"
        if foreground:
            highlight_index += 1
        line, = ax.plot(
            [v / x_scale for v in xs],
            [math.nan if v is None else v for v in ys],
            color=row.get("color", default_color),
            linestyle=row.get("linestyle", "-"),
            linewidth=2.2 if foreground else 0.9,
            alpha=1.0 if foreground else background_alpha,
            label=row.get("label", row["id"]) if foreground else "_nolegend_",
            zorder=3 if foreground else 1,
        )
        artists["curves"][row["id"]] = line
        chosen = row.get("selected_x")
        if foreground and chosen is not None:
            i = xs.index(chosen)
            artists["markers"][row["id"]] = ax.scatter(
                [chosen / x_scale], [ys[i]], color=line.get_color(), s=28, zorder=5)
    for baseline in baselines:
        artists["baselines"].append(ax.axhline(
            baseline["value"], color=baseline.get("color", "#334155"),
            linewidth=1.6, linestyle=":", label=baseline["label"], zorder=2))
    ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
    background_count = len(series) - len(highlights)
    if background_count:
        ax.text(0.01, 0.99, f"{background_count} background curves retained",
                transform=ax.transAxes, va="top", fontsize=8, color="#64748b")
    if highlights or baselines:
        ax.legend(fontsize=8, loc="best")
    return artists
