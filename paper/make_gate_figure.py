"""Draw the paper's missed-crossings figure from the saved result files.

Writes docs/figures/gate-missed-by-test.png for the site and the same picture as
a .pdf for the paper, where the text stays sharp at any zoom. Every number is read from a
committed result file or, for the two tests whose runners print rather than
save totals, copied from the frozen protocol's result table (named below).
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["pdf.fonttype"] = 42  # TrueType text; arXiv advises against Type 3
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments"
OUT = ROOT / "docs" / "figures" / "gate-missed-by-test.png"
VARIANTS = ("gate_on", "gate_off", "aspect_free_gate")


def _pooled(name: str) -> tuple[int, dict[str, int]]:
    data = json.loads((EXP / name).read_text())
    ref, missed = 0, dict.fromkeys(VARIANTS, 0)
    for seq in data["sequences"].values():
        block = seq["crossings"] if "crossings" in seq else seq["main"]["cancel"]
        ref += block["reference"]
        for v in VARIANTS:
            missed[v] += block[v]["fn"]
    return ref, missed


def rows() -> list[tuple[str, int, dict[str, int | None]]]:
    out = []
    ref, m = _pooled("gram_rtm_gate_v1_result.json")
    out.append(("GRAM-RTM\nmotorway", ref, m))
    ref, m = _pooled("svmot_gate_v1_result.json")
    out.append(("SVMOT\ntest scenes", ref, m))
    # docs/GRAM_RTM_URBAN1_TEST_PROTOCOL.md, result table
    urban1 = {"gate_on": 169, "gate_off": 112, "aspect_free_gate": 143}
    out.append(("GRAM-RTM\nUrban1", 272, urban1))
    # docs/REAL_TRAFFIC_EVIDENCE_GATE.md, gate test result; aspect-free gate was
    # developed on RoundaboutHD, so it has no fresh result there.
    out.append(("RoundaboutHD", 245, {"gate_on": 69, "gate_off": 22, "aspect_free_gate": None}))
    ref, m = _pooled("svmot_extra_scenes_v1_result.json")
    out.append(("SVMOT extra\n(not counted)", ref, m))
    lb = json.loads((EXP / "svmot_label_boxes_v1_result.json").read_text())["pooled"]
    out.append(
        ("SVMOT labelled\nboxes (check)", lb["reference"], {v: lb[v]["fn"] for v in VARIANTS})
    )
    return out


def main() -> None:
    data = rows()
    labels = {
        "gate_on": "gate on (default)",
        "gate_off": "gate off",
        "aspect_free_gate": "aspect-free gate",
    }
    colours = {"gate_on": "#8a8f98", "gate_off": "#2a6fdb", "aspect_free_gate": "#9cc0f5"}
    hatches = {"gate_on": "", "gate_off": "//", "aspect_free_gate": ".."}
    width = 0.27
    fig, ax = plt.subplots(figsize=(7.2, 2.9))
    for i, v in enumerate(VARIANTS):
        xs, ys = [], []
        for j, (_, ref, m) in enumerate(data):
            if m[v] is not None:
                xs.append(j + (i - 1) * width)
                ys.append(100.0 * m[v] / ref)
        ax.bar(
            xs, ys, width, label=labels[v], color=colours[v],
            hatch=hatches[v], edgecolor="#354052", linewidth=0.35,
        )
    ax.set_xticks(range(len(data)))
    ax.set_xticklabels([f"{name}\n({ref})" for name, ref, _ in data], fontsize=8)
    ax.set_ylabel("missed crossings (%)")
    ax.axvline(3.5, color="#cccccc", lw=0.8, ls="--")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)
    ax.legend(frameon=False, fontsize=8, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout()
    fig.savefig(OUT, dpi=200)
    fig.savefig(OUT.with_suffix(".pdf"), metadata={"CreationDate": None})
    for name, ref, m in data:
        print(name.replace("\n", " "), ref, m)


if __name__ == "__main__":
    main()
