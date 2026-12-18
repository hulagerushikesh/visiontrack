# Counting paper — manuscript source

*When recovering more tracks creates false counts: A controlled study of track
initiation and line-crossing counts.* Rushikesh Hulage, November 2026.

- `visiontrack-counting.tex` — the three-page manuscript.
- `initiation-threshold.pdf` — Figure 1, regenerated from the replay outputs
  (see [Regenerate Figure 1](../docs/COUNTING_PAPER_OUTLINE.md#regenerate-figure-1)).

Build the PDF with any LaTeX engine, for example:

```bash
tectonic visiontrack-counting.tex
```

The manuscript is licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The code in this
repository stays under the MIT license. The study's evidence and replay command
are described in the [paper outline](../docs/COUNTING_PAPER_OUTLINE.md).

# Gate paper — first draft

*A Motion Gate Tuned for Pedestrians Loses Vehicles.* First draft,
2026-12-18, not submitted anywhere. Plan and timeline:
[gate paper outline](../docs/GATE_PAPER_OUTLINE.md).

- `visiontrack-gate.tex` — about three IEEE two-column pages so far, against a
  target of six. Lines marked `VERIFY` must be checked before posting.
  The figure is read from `../docs/figures/`.

```bash
tectonic visiontrack-gate.tex
```
