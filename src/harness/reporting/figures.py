"""Figures of one sample: how often each profile passed, at what cost.

Each cost is a violin with a box inside it: the box reads with two
solves, the violin only once there are enough to have a shape.

Only pass and fail count toward a rate: a verdict missing or in error was
not measured. Fixtures are left out: they are controls, not solvers. Pass
and fail are told apart by fill, not by color, so the dots read in
grayscale too.
"""

from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

INK = "#191919"
MUTED = "#666666"
GRID = "#e6e6e6"
SERIES = "#257de0"
EFFORT = [
    ("solve-time.png", "solve_working_s", "solve time (min)", 1 / 60),
    ("output-tokens.png", "output_tokens", "output tokens (k)", 1 / 1000),
    ("diff-lines.png", "diff_lines", "diff lines (+/−)", 1),
]


def draw(rows: list[dict], target: Path, sample: str) -> None:
    solvers = [r for r in rows if not r["profile"].startswith("fixture")]
    if not solvers:
        return
    _gate(solvers, target / "gate.png", sample)
    for name, column, label, scale in EFFORT:
        _violin(solvers, target / name, sample, column, label, scale)


def _style(ax) -> None:
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(MUTED)
    ax.tick_params(colors=MUTED, length=0)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def _gate(rows: list[dict], path: Path, sample: str) -> None:
    tally = defaultdict(lambda: [0, 0])
    for row in rows:
        if row.get("gate") in ("pass", "fail"):
            tally[row["profile"]][1] += 1
            tally[row["profile"]][0] += row["gate"] == "pass"
    if not tally:
        return
    profiles = sorted(tally, key=lambda p: (tally[p][0] / tally[p][1], p))
    rates = [tally[p][0] / tally[p][1] for p in profiles]
    fig, ax = plt.subplots(figsize=(8, 0.5 * len(profiles) + 1.4))
    ax.barh(profiles, rates, color=SERIES, height=0.5)
    for y, profile in enumerate(profiles):
        passed, total = tally[profile]
        ax.text(
            rates[y] + 0.02,
            y,
            f"{passed}/{total}",
            va="center",
            color=INK,
            fontsize=9,
        )
    ax.set_xlim(0, 1.15)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
    _style(ax)
    ax.tick_params(axis="y", colors=INK)
    fig.suptitle(
        f"{sample}: solves passing every gate",
        x=0.01,
        ha="left",
        color=INK,
        fontsize=11,
    )
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _violin(
    rows: list[dict],
    path: Path,
    sample: str,
    column: str,
    label: str,
    scale: float,
) -> None:
    by_profile = defaultdict(list)
    for row in rows:
        if row.get(column) not in (None, ""):
            by_profile[row["profile"]].append(row)
    if not by_profile:
        return
    profiles = sorted(by_profile)
    fig, ax = plt.subplots(figsize=(9, 0.7 * len(profiles) + 1.6))
    for y, profile in enumerate(profiles):
        group = by_profile[profile]
        values = [row[column] * scale for row in group]
        # A kernel density needs spread: one value, or one repeated, has
        # none, and is drawn as its dots alone.
        if len(set(values)) > 1:
            body = ax.violinplot(
                values,
                positions=[y],
                orientation="horizontal",
                widths=0.8,
                showextrema=False,
                showmedians=False,
            )
            for shape in body["bodies"]:
                shape.set_facecolor(SERIES)
                shape.set_edgecolor(SERIES)
                shape.set_alpha(0.18)
        ax.boxplot(
            values,
            positions=[y],
            orientation="horizontal",
            widths=0.25,
            showfliers=False,
            patch_artist=True,
            boxprops={"facecolor": "white", "edgecolor": INK, "lw": 1},
            medianprops={"color": INK, "lw": 2},
            whiskerprops={"color": INK, "lw": 1},
            capprops={"color": INK, "lw": 1},
            zorder=2,
        )
        for i, (row, value) in enumerate(zip(group, values)):
            offset = (i % 5 - 2) * 0.06
            ax.scatter(value, y + offset, zorder=3, **_dot(row))
    ax.set_yticks(range(len(profiles)))
    ax.set_yticklabels(
        [f"{p}  (n={len(by_profile[p])})" for p in profiles], color=INK
    )
    ax.set_ylim(-0.6, len(profiles) - 0.4)
    ax.set_xlim(left=0)
    ax.set_xlabel(label, color=MUTED)
    _style(ax)
    fig.legend(handles=_legend(), loc="upper right", frameon=False, ncol=3)
    fig.suptitle(
        f"{sample}: {label} per solve",
        x=0.01,
        ha="left",
        color=INK,
        fontsize=11,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _dot(row: dict) -> dict:
    gate = row.get("gate") or "unscored"
    measured = gate in ("pass", "fail")
    return {
        "s": 40,
        "linewidths": 1.5,
        "edgecolors": SERIES if measured else MUTED,
        "facecolors": SERIES if gate == "pass" else "white",
        "marker": "o" if measured else "X",
    }


def _legend() -> list:
    shown = [
        ("o", SERIES, SERIES, "passed"),
        ("o", "white", SERIES, "failed"),
        ("X", "white", MUTED, "error / incomplete / not scored"),
    ]
    return [
        plt.Line2D(
            [],
            [],
            marker=marker,
            linestyle="",
            markersize=7,
            markerfacecolor=face,
            markeredgecolor=edge,
            label=text,
        )
        for marker, face, edge, text in shown
    ]
