"""Render an illustrative mechanism and recorded crossing-level gate decomposition."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1]
record = json.loads((ROOT / "experiments/gate_miss_explanation_v1_result.json").read_text())
case = next(row for row in record["venues"]["SVMOT"]["seq_22_morning"]["rows"]
            if row["frame"] == 880 and row["id"] == 2)
refusal = case["refusal"]
assert case["rescued_by_gate_off"] and refusal["frames_before_crossing"] == 0
plt.rcParams.update({"font.size": 10, "pdf.fonttype": 42})
fig, (ax, bar) = plt.subplots(1, 2, figsize=(8.0, 2.5), gridspec_kw={"width_ratios": [1.2, 1]})
ax.set(xlim=(0, 9), ylim=(0, 5), aspect="equal")
ax.set_title("Illustrative association near a counting line")
ax.axvline(4.6, color="0.35", lw=1.5, ls="--")
ax.text(4.4, 4.85, "Counting line", ha="right", va="top", fontsize=8)
ax.add_patch(Rectangle((1.1, 1.6), 2.2, 1.5, fill=False, edgecolor="0.55", linewidth=1.4))
ax.add_patch(Rectangle(
    (3.8, 1.6), 2.4, 1.5, fill=False, edgecolor="#245c9f", linewidth=1.8, linestyle="--"
))
ax.add_patch(Rectangle((4.4, 1.4), 3.5, 2.0, fill=False, edgecolor="#be5926", linewidth=1.8))
ax.text(2.2, 1.25, "Prior box", ha="center", fontsize=8)
ax.text(4.75, 0.75, "Predicted box", color="#245c9f", ha="left", fontsize=8)
ax.text(7.0, 3.65, "Detected box", color="#be5926", ha="center", fontsize=8)
arrow = {"arrowstyle": "->", "color": "0.2", "lw": 1.2}
ax.annotate("", xy=(6.15, 2.4), xytext=(2.2, 2.35), arrowprops=arrow)
ax.axis("off")
components = ["Centre x", "Centre y", "Aspect ratio", "Height"]
keys = ["centre_x", "centre_y", "aspect", "height"]
values = [refusal["d2"] * refusal["share"][key] for key in keys]
bar.barh(components, values, color=["#7b8490", "#7b8490", "#be5926", "#7b8490"], height=.55)
bar.axvline(9.4877, color="#245c9f", linestyle="--", linewidth=1.3)
bar.text(9.2, 3, "Gate threshold", color="#245c9f", ha="right", va="center", fontsize=8)
bar.set(xlabel="Contribution to squared distance", title="Recorded SVMOT crossing")
bar.invert_yaxis()
bar.spines[["top", "right"]].set_visible(False)
fig.tight_layout(pad=1.0)
fig.savefig(ROOT / "docs/figures/gate-case.pdf", bbox_inches="tight")
