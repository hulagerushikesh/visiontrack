# SVMOT label boxes with their original scores — protocol

**Written 2026-12-18, before any tracker has been run on these scores.** The
rules are frozen when this page is merged. A later change must be a dated
amendment written before the first run. After that run, no rule may change.

**This repeats an explanation, not a test.** Like the
[label-boxes check](SVMOT_LABEL_BOXES_PROTOCOL.md) it uses scenes whose results
are known. It adds nothing to the tally of three supported and one not, and it
cannot support a default change.

## The question

The label-boxes check gave every box a score of 1.0. The SVMOT author pointed
out that the publisher's detection files hold the same boxes with their
original confidence scores, and that a tracker which uses scores should be
given those. Ours uses them in three places:

- boxes scoring 0.5 or more are matched first, through the motion gate;
- boxes from 0.1 up to 0.5 can only continue a confirmed track, in a second
  stage where the motion gate is **not** applied;
- a new track needs a score of 0.6.

**With the original scores, does the gate still lose most of the vehicles it
lost with every box scored 1.0?**

## What is known already

With every box scored 1.0, over the same 25 sequences and 556 reference
crossings, gate on missed 76, gate off 5 and the aspect-free gate 12. That is a
**gap of 71** for gate off and **64** for the aspect-free gate. With our own
detector the gaps were 82 and 68.

## Data

- **Sequences:** the same 25, all frames.
- **Scores:** each sequence's `det/det.txt` from the publisher's
  [Zenodo record](https://zenodo.org/records/19468203), version 1.0. Only these
  25 files were read from the archive, on 2026-12-18 with the owner's
  approval. Each matched the checksum stored in the archive, and their SHA-256
  hashes are recorded owner-local.
- **Looked at before this page, deciding nothing:** in all 25 sequences the
  detection boxes are exactly the label boxes, the same boxes in every frame.
  Of 203,930 boxes, **1,395 (0.68%) score below 0.5** and **2,929 (1.44%) below
  0.6**. None scores below 0.1. Scores run from 0.29 to 0.98. No tracker was
  run and no crossing was counted.
- **Licence:** CC BY-NC 4.0, non-commercial research. Files stay owner-local.
  Only counts, ID-switch totals and hashes are published.

## What changes, and what does not

The only change from the label-boxes check is the score: each box gets its
score from the detection file in place of 1.0. Everything else is as frozen
there: the box coordinates, one shared class, no vehicle IDs, boxes sorted by
position in each frame, the counting lines, counter, matching, ID switches,
the three variants, and two runs per variant that must give byte-identical
output.

## Checks before any result is read

1. Each label file and each detection file matches its recorded hash.
2. The reference crossings equal the published 99 and 457.
3. The boxes handed to the tracker are exactly the label boxes, and each
   carries the score its detection file gives.

If any check fails, the run stops and nothing is scored.

## Reading, fixed now

The **gap** is gate-on missed crossings minus gate-off missed crossings, pooled
over the 25 sequences.

**Main reading,** the same cut-offs as the label-boxes check, against 82:

| Gap | Reading |
|---|---|
| 41 or more | **The loss stays** |
| 9 to 40 | **The loss shrinks** |
| −8 to 8 | **The loss goes away** |
| −9 or less | **The loss reverses** |

**Effect of the scores,** against the gap of 71 with every box scored 1.0:

| Gap | Reading |
|---|---|
| 63 to 79 | **Scores change little.** The label-boxes result stands as written |
| Outside that range | **Scores matter.** The label-boxes result must name this run next to its own numbers |

The aspect-free gate is read the same way against its own numbers: 34 or more,
8 to 33, −7 to 7 and −8 or less for the main reading, and 57 to 71 for
"scores change little".

**Expected, written before the run:** "the loss stays" and "scores change
little", because fewer than one box in a hundred falls below the first-stage
limit. If the result differs, that is reported as a surprise, not explained
away.

**Reported alongside, deciding nothing:** false crossings, ID switches, results
per scene, and how many low-score boxes the second stage used.

## What a result allows

- It is added to the [label-boxes result](SVMOT_LABEL_BOXES_PROTOCOL.md#result-2026-12-17),
  the [explanation page](GATE_MISS_EXPLANATION.md) and limit L3 of the
  [paper outline](GATE_PAPER_OUTLINE.md).
- It does not change the default, the partner-venue rule, the proposal's
  decision table or any published number.
- **One-way caution.** If the loss reverses, the
  [default-change proposal](DEFAULT_CHANGE_PROPOSAL.md) must name it and
  explain it before any default change.
- Every outcome is published and shared with the SVMOT author.

## Limits, known in advance

The label-boxes limits all still hold: clean boxes are easier than real use,
the labels began with a tracker, and it is one dataset with six elevated
views. Also, the scores came from the publisher's detector, not ours, so this
says nothing about how our detector's scores behave.

## Order of work and compute

1. Merge this page.
2. Add the score option to the label-boxes runner, tested on made-up data
   only. Merge it before it reads a real file.
3. Run once, with the owner's approval, then publish the result here.

**Runner, 2026-12-18. No rule changes.**
[`experiments/svmot_scores.py`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/svmot_scores.py),
tested on made-up data only. It reuses the label-boxes runner, adds the
detection-file hashes and the score check, and counts second-stage matches in
one extra replay that does not affect the scored output. All checks must pass
on all 25 sequences before anything is tracked. It has not read a real file.

The run is tracking only, with no detector, image or paid service, and is
expected to take about two minutes on the laptop and under 500 MB of memory.

## Result, 2026-12-18

Run once, with the owner's approval, under the rules above. All checks passed
on all 25 sequences, and both runs of each variant gave byte-identical output.
It took 3 minutes 20 seconds and about 320 MB of memory. Full numbers are in
[`experiments/svmot_scores_v1_result.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/svmot_scores_v1_result.json).

Pooled over 556 reference crossings, with every box scored 1.0 first and the
original scores second:

| | Gate on | Gate off | Aspect-free gate |
|---|---|---|---|
| Missed crossings | 76 → 76 | 5 → 5 | 12 → 12 |
| False crossings | 4 → 5 | 1 → 1 | 1 → 1 |
| ID switches | 3,575 → 3,457 | 301 → 299 | 464 → 444 |

**Reading: the loss stays, and scores change little.** The gap is **71** for
gate off and **64** for the aspect-free gate, exactly as with every box scored
1.0. Missed crossings per scene are also unchanged. The expected outcome,
written before the run, held.

- **The second stage was used, but changed no count.** It made about 1,100 to
  1,150 matches with low-score boxes in each variant, out of 1,395 such boxes.
  Those matches kept some tracks alive, which lowered ID switches a little,
  but no missed crossing was recovered or lost.
- **False crossings:** gate on gained one (4 → 5). The other two did not change.
- **Decision rule, deciding nothing:** both candidates "supported", as before.
  The one-way caution does not apply.

**What it does not show.** The scores came from the publisher's detector, not
ours, and label boxes are easier than real use. The tally stays at three
supported and one not, and the default keeps the gate on.
