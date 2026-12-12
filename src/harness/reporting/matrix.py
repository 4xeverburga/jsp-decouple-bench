"""How much more one profile spends than another, pair by pair.

A cell is row over column: the ratio of their median costs on one task,
over the solves that passed — a failed tree's cost buys nothing. Across a
sample it is the geometric mean of those ratios on the tasks both
profiles passed, so a profile run only on the large task is not made to
look dear next to one run only on the small ones. A ratio, not a
difference: +100% one way is −50% the other, and both get one color.
"""

import csv
import math
from collections import defaultdict
from pathlib import Path
from statistics import median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

INK = "#191919"
MUTED = "#666666"
CHEAPER = "#257de0"
DEARER = "#ec4647"
EVEN = "#efefef"
# Color saturates at 4x either way; the label still says the full ratio.
SATURATION = math.log2(4)
COLUMNS = [
    "metric",
    "row_profile",
    "column_profile",
    "ratio",
    "percent",
    "tasks",
    "row_solves",
    "column_solves",
]


def draw(
    rows: list[dict],
    target: Path,
    title: str,
    metrics: list[tuple[str, str, str]],
) -> None:
    passed = [
        r
        for r in rows
        if r.get("gate") == "pass" and not r["profile"].startswith("fixture")
    ]
    cells = []
    for name, column, label in metrics:
        found = _cells(passed, column)
        cells.extend({"metric": name, **cell} for cell in found)
        if found:
            _figure(found, target / f"matrix-{name}.png", title, label)
    with (target / "matrix.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(cells)


def _cells(rows: list[dict], column: str) -> list[dict]:
    values = defaultdict(lambda: defaultdict(list))
    for row in rows:
        if row.get(column) not in (None, "", 0):
            values[row["profile"]][row["manifest"]].append(row[column])
    profiles = sorted(values)
    cells = []
    for mine in profiles:
        for theirs in profiles:
            if mine == theirs:
                continue
            shared = sorted(set(values[mine]) & set(values[theirs]))
            if not shared:
                continue
            logs = [
                math.log(
                    median(values[mine][task]) / median(values[theirs][task])
                )
                for task in shared
            ]
            ratio = math.exp(sum(logs) / len(logs))
            cells.append(
                {
                    "row_profile": mine,
                    "column_profile": theirs,
                    "ratio": round(ratio, 3),
                    "percent": round((ratio - 1) * 100, 1),
                    "tasks": len(shared),
                    "row_solves": sum(len(values[mine][t]) for t in shared),
                    "column_solves": sum(
                        len(values[theirs][t]) for t in shared
                    ),
                }
            )
    return cells


def _figure(cells: list[dict], path: Path, title: str, label: str) -> None:
    profiles = sorted(
        {c["row_profile"] for c in cells}
        | {c["column_profile"] for c in cells}
    )
    size = len(profiles)
    one_task = all(c["tasks"] == 1 for c in cells)
    colors = LinearSegmentedColormap.from_list("cost", [CHEAPER, EVEN, DEARER])
    grid = [[math.nan] * size for _ in profiles]
    for cell in cells:
        y = profiles.index(cell["row_profile"])
        x = profiles.index(cell["column_profile"])
        grid[y][x] = max(
            -SATURATION, min(SATURATION, math.log2(cell["ratio"]))
        )
    fig, ax = plt.subplots(figsize=(1.6 * size + 4, 0.9 * size + 2.2))
    ax.imshow(grid, cmap=colors, vmin=-SATURATION, vmax=SATURATION)
    for cell in cells:
        y = profiles.index(cell["row_profile"])
        x = profiles.index(cell["column_profile"])
        support = (
            f"n={cell['row_solves']} vs {cell['column_solves']}"
            if one_task
            else f"{cell['tasks']} task" + ("s" if cell["tasks"] > 1 else "")
        )
        ax.text(
            x,
            y,
            f"{cell['percent']:+.0f}%\n{support}",
            ha="center",
            va="center",
            color=INK,
            fontsize=9,
        )
    for diagonal in range(size):
        ax.text(diagonal, diagonal, "—", ha="center", va="center", color=MUTED)
    ax.set_xticks(range(size))
    ax.set_xticklabels(profiles, rotation=30, ha="right", color=INK)
    ax.set_yticks(range(size))
    ax.set_yticklabels(profiles, color=INK)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_xticks([i - 0.5 for i in range(1, size)], minor=True)
    ax.set_yticks([i - 0.5 for i in range(1, size)], minor=True)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="minor", length=0)
    fig.suptitle(
        f"{title}: {label}, row vs column (passed solves; "
        f"blue spends less, red more)",
        x=0.01,
        ha="left",
        color=INK,
        fontsize=11,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(path, dpi=150)
    plt.close(fig)
