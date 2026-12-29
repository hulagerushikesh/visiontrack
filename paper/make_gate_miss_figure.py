"""Draw the paper's Fig. 2 (missed crossings by vehicle size and speed) at column width.

Writes docs/figures/gate-miss-by-size.png and, for the paper, the same picture as a
.pdf, where the text stays sharp at any zoom. Reads the committed result file. The
wider picture in docs/GATE_MISS_EXPLANATION.md shows the same points; its text is
too small to read once it is shrunk to one column.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["pdf.fonttype"] = 42  # TrueType text; arXiv advises against Type 3
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RESULT = ROOT / "experiments" / "gate_miss_explanation_v1_result.json"
OUT = ROOT / "docs" / "figures" / "gate-miss-by-size.png"
# Shape as well as colour, so the figure also reads in grey print.
STYLE = {
    "aspect": ("aspect ratio", "#e8590c", "o"),
    "centre_y": ("up-down position", "#18a999", "^"),
    "height": ("height", "#7048e8", "s"),
    None: ("no refusal found", "#adb5bd", "D"),
}
PANELS = {"GRAM-RTM": "GRAM-RTM motorway", "SVMOT": "SVMOT test scenes"}


def main() -> None:
    venues = json.loads(RESULT.read_text())["venues"]
    plt.rcParams.update({"font.size": 7, "axes.linewidth": 0.6})
    fig, axes = plt.subplots(1, 2, figsize=(3.5, 2.35), sharey=True)
    for ax, (venue, title) in zip(axes, PANELS.items(), strict=True):
        rows = [r for seq in venues[venue].values() for r in seq["rows"]]
        drawn = [r for r in rows if None not in (r["speed_px_per_frame"], r["height_px"])]
        for r in drawn:
            _, colour, marker = STYLE[r["refusal"]["driver"] if r["refusal"] else None]
            ax.scatter(
                r["height_px"],
                r["speed_px_per_frame"],
                s=11 if marker == "D" else 15,
                color=colour,
                marker=marker,
                linewidth=0.7,
                clip_on=False,
                edgecolor="black" if r["rescued_by_gate_off"] else "none",
            )
        print(
            venue,
            "missed",
            len(rows),
            "drawn",
            len(drawn),
            "recovered without a refusal",
            sum(r["rescued_by_gate_off"] and not r["refusal"] for r in rows),
        )
        ax.set_title(title, fontsize=7.5)
        ax.set_xlabel("box height (pixels)")
        ax.set_xlim(left=0)
        ax.grid(alpha=0.25, linewidth=0.5)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylim(0, 42)
    axes[0].set_ylabel("speed (pixels per frame)")
    handles = [
        Line2D([], [], marker=m, linestyle="", markersize=4, color=c, label=n)
        for n, c, m in STYLE.values()
    ]
    fig.legend(
        handles=handles,
        loc="lower center",
        ncol=2,
        frameon=False,
        fontsize=7,
        handletextpad=0.2,
        columnspacing=1.5,
    )
    fig.tight_layout(rect=(0, 0.14, 1, 1), pad=0.5, w_pad=0.8)
    fig.savefig(OUT, dpi=300)
    fig.savefig(OUT.with_suffix(".pdf"), metadata={"CreationDate": None})


if __name__ == "__main__":
    main()
