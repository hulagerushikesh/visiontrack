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

# Gate paper — fourteenth draft

*A Motion Gate Tuned for Pedestrians Loses Vehicles.* First draft
2026-12-18, fourteenth 2026-12-29, not submitted anywhere. Plan and timeline:
[gate paper outline](../docs/GATE_PAPER_OUTLINE.md).

- `visiontrack-gate.tex` — seven IEEE two-column pages, with the last references on
  an eighth (the fourteenth draft changes no result: one AI statement, in the
  Acknowledgment, and sharper type and figures). arXiv has no page limit;
  conference limits are usually six, so a conference version would need cuts.
  Lines marked
  `VERIFY` must be checked before posting, and `UPDATE` marks the GraphiCon
  citation, which waits on its proceedings. Figures are read from
  `../docs/figures/`; `make_gate_figure.py` redraws the missed-crossings
  figure from the saved result files.

```bash
tectonic visiontrack-gate.tex
```

Two scripts guard the last steps. Neither needs anything but Python, and neither
uploads anything.

```bash
python paper/check_gate_paper_numbers.py   # every number against its record
python paper/build_arxiv_package.py        # clean upload folder in reports/arxiv/
```

- The first lists any result that is missing from the paper or changed, and any
  number in the paper without a record. It ignores wording, numbers written as
  words, and numbers inside the figures.
- The second removes the working comments, because arXiv publishes the source, and
  stops if a `VERIFY` or `UPDATE` note, an unusual character or an over-long abstract
  is left.
- The `Paper` check on GitHub builds that folder with pdfLaTeX, as arXiv does.
