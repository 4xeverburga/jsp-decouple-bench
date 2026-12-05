"""Two figures per sample: how often each profile passed, and at what cost.

Fixtures are left out: they are controls, not solvers. Pass and fail are
told apart by fill, not by color, so the dots read in grayscale too.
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
    ("solve_working_s", "solve time (min)", 1 / 60),
    ("output_tokens", "output tokens (k)", 1 / 1000),
    ("diff_lines", "diff lines (+/−)", 1),
]


def draw(rows: list[dict], target: Path, judge: str) -> None:
    by_sample = defaultdict(list)
    for row in rows:
        if not row["profile"].startswith("fixture"):
            by_sample[row["sample"]].append(row)
    for sample, group in sorted(by_sample.items()):
        _gate(group, target / f"{sample}-gate.png", sample, judge)
        _effort(group, target / f"{sample}-effort.png", sample, judge)


def _style(ax) -> None:
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(MUTED)
    ax.tick_params(colors=MUTED, length=0)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def _gate(rows: list[dict], path: Path, sample: str, judge: str) -> None:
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
        f"{sample}: solves passing every gate, scored by {judge}",
        x=0.01,
        ha="left",
        color=INK,
        fontsize=11,
    )
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _effort(rows: list[dict], path: Path, sample: str, judge: str) -> None:
    profiles = sorted({row["profile"] for row in rows})
    fig, axes = plt.subplots(
        1,
        len(EFFORT),
        sharey=True,
        figsize=(12, 0.5 * len(profiles) + 1.8),
    )
    for ax, (column, label, scale) in zip(axes, EFFORT):
        for row in rows:
            value = row.get(column)
            if value in (None, ""):
                continue
            y = profiles.index(row["profile"])
            gate = row.get("gate") or "unscored"
            ax.scatter(
                value * scale,
                y,
                s=48,
                linewidths=1.5,
                edgecolors=SERIES if gate in ("pass", "fail") else MUTED,
                facecolors=SERIES if gate == "pass" else "white",
                marker="o" if gate in ("pass", "fail") else "X",
                zorder=3,
            )
        ax.set_xlabel(label, color=MUTED)
        ax.set_xlim(left=0)
        _style(ax)
    axes[0].set_yticks(range(len(profiles)))
    axes[0].set_yticklabels(profiles, color=INK)
    axes[0].set_ylim(-0.6, len(profiles) - 0.4)
    handles = [
        plt.Line2D(
            [],
            [],
            marker="o",
            linestyle="",
            markersize=7,
            markerfacecolor=SERIES,
            markeredgecolor=SERIES,
            label="passed",
        ),
        plt.Line2D(
            [],
            [],
            marker="o",
            linestyle="",
            markersize=7,
            markerfacecolor="white",
            markeredgecolor=SERIES,
            label="failed",
        ),
        plt.Line2D(
            [],
            [],
            marker="X",
            linestyle="",
            markersize=7,
            markerfacecolor="white",
            markeredgecolor=MUTED,
            label="error / not scored",
        ),
    ]
    fig.legend(handles=handles, loc="upper right", frameon=False, ncol=3)
    fig.suptitle(
        f"{sample}: what each solve cost, scored by {judge}",
        x=0.01,
        ha="left",
        color=INK,
        fontsize=11,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(path, dpi=150)
    plt.close(fig)
