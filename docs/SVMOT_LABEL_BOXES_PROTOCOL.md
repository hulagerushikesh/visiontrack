# SVMOT label-boxes check — protocol

**Written 2026-12-17, before any tracker has been run on SVMOT's label boxes.**
The rules are frozen when this page is merged. A later change must be a dated
amendment written before the first run. After that run, no rule may change.

**This explains results that already exist.** It uses scenes whose results are
known and boxes no real detector would give, so it is not a fifth traffic test,
adds nothing to the tally of three supported and one not, and cannot support a
default change.

## The question

Switching the motion gate off cut missed crossings on SVMOT in both the
[first test](SVMOT_GATE_TEST_PROTOCOL.md) and the
[extra scenes](SVMOT_EXTRA_SCENES_PROTOCOL.md). Those runs used our own
detector, so a lost vehicle could come from a poor box or from the gate
refusing a good one.

**If the tracker is given the labelled boxes instead, does the gate still lose
vehicles?** The SVMOT author suggested this kind of check by email on
2026-12-17, to study association apart from detector errors.

## What is known already

Both sets of results, the counting lines and the reference counts are known.
With our detector, over all 25 sequences and 556 reference crossings:

| | Gate on | Gate off | Aspect-free gate |
|---|---|---|---|
| Missed crossings | 105 | 23 | 37 |
| False crossings | 7 | 4 | 7 |
| ID switches | 2,803 | 814 | 1,073 |

So the gate-on tracker missed **82 more crossings** than gate off. That is the
number this check is compared with.

## Data

- **Sequences:** the same 25, all frames: the nine of the first test and the
  16 extra ones. All are already on the owner's laptop, so **nothing is
  downloaded**.
- **Boxes:** every row of each `gt/gt.txt`, zero visibility included. The
  publisher also supplies detection files, which we have not downloaded for
  these sequences. On the four other sequences
  [checked at intake](SVMOT_INTAKE.md#bounded-development-sample-2026-10-29)
  they matched the label boxes exactly. We expect the same here but have not
  verified it.
- **Licence:** CC BY-NC 4.0, non-commercial research. Images and labels stay
  owner-local. Only counts, ID-switch totals and hashes are published.

The intake rule against using those detections still holds for any
detector-plus-tracker comparison. This check is not one, and its numbers are
never to be quoted as tracking accuracy.

## What the tracker is given

- The box coordinates as labelled, with no noise added and none removed.
- **Score 1.0** for every box, so all enter the first matching stage.
- **One shared class** for every box, so the labelled vehicle type cannot help
  the tracker.
- **No vehicle IDs.** Boxes in a frame are sorted by left edge, top edge, width
  and height, so the order of the label file cannot give the ID away.

## What is unchanged

The counting line from each road mask, the mask filter, the box centre, the
cancel-reversals counter with a 30-frame window, matching within 6 frames and
3.9% of the frame width, ID switches from TrackEval's CLEAR metric at IoU 0.5,
and the three variants (gate on, gate off, aspect-free gate), all through the
code of the first SVMOT test. Each variant runs twice per sequence, and both
runs must give byte-identical output.

## Checks before any result is read

1. Each label file matches its recorded download hash.
2. The reference crossings equal the published 99 and 457.
3. The boxes handed to the tracker are exactly the label boxes: the same boxes
   in every frame, none added, dropped or changed.

If any check fails, the run stops and nothing is scored.

## Reading, fixed now

The **gap** is gate-on missed crossings minus gate-off missed crossings, pooled
over the 25 sequences.

| Gap with label boxes | Reading |
|---|---|
| 41 or more (at least half of 82) | **The loss stays.** The gate loses vehicles even with clean boxes, so detector errors are not needed to explain most of it |
| 9 to 40 | **The loss shrinks.** Both the gate and the detector's errors matter |
| −8 to 8 (within about a tenth of 82) | **The loss goes away.** With clean boxes the gate does little harm, so the earlier loss depended on detector errors |
| −9 or less | **The loss reverses.** With clean boxes the gate helps |

The cut-offs are judgement calls, made before any result. The aspect-free gate
is read the same way against its own earlier gap of 68: 34 or more, 8 to 33,
−7 to 7, and −8 or less.

**Reported alongside, deciding nothing:** false crossings, ID switches, results
per scene and per set, and the verdict the first test's
[decision rule](SVMOT_GATE_TEST_PROTOCOL.md#decision-rule) would give.

## What a result allows

- It can be added to the [explanation page](GATE_MISS_EXPLANATION.md) as a
  likely reason for the SVMOT results.
- It does not change the default, the partner-venue rule, the proposal's
  decision table or any published number.
- **One-way caution.** If the loss reverses, or the decision rule calls gate
  off harmful, the [default-change proposal](DEFAULT_CHANGE_PROPOSAL.md) must
  name it and explain it before any default change.
- Every outcome is published and shared with the SVMOT author.

## Limits, known in advance

- **Several things change at once.** Label boxes remove box noise, missed
  vehicles, false boxes and class changes together. This check cannot say which
  of those mattered.
- **Easier than real use.** Hidden vehicles keep their boxes, so there are few
  gaps for the tracker to bridge.
- **The labels began with a tracker** (BoT-SORT) and people then corrected
  them. Any leftover error could favour one variant, in an unknown direction.
- **One dataset, six camera views,** all elevated roads with many parked
  vehicles. It says nothing about turning traffic.

## Order of work and compute

1. Merge this page.
2. Write the runner and test it on made-up data only, reusing the first SVMOT
   runner. Merge it before it reads a real label.
3. Run once, with the owner's approval, then publish the result here.

**Runner, 2026-12-17. No rule changes.**
[`experiments/svmot_label_boxes.py`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/svmot_label_boxes.py),
tested on made-up data only. All three checks must pass on all 25 sequences
before anything is tracked. It has not read a real label file.

No detector, image or paid service is needed. The run is tracking only and is
expected to take minutes on the laptop, one job at a time.

## Result, 2026-12-17

Run once, with the owner's approval, under the rules above. All three checks
passed on all 25 sequences, and both runs of each variant gave byte-identical
output. It took 2 minutes 13 seconds and about 380 MB of memory. Full numbers
are in [`experiments/svmot_label_boxes_v1_result.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/svmot_label_boxes_v1_result.json).

Pooled over 556 reference crossings, with our detector's boxes first and the
label boxes second:

| | Gate on | Gate off | Aspect-free gate |
|---|---|---|---|
| Missed crossings | 105 → 76 | 23 → 5 | 37 → 12 |
| False crossings | 7 → 4 | 4 → 1 | 7 → 1 |
| ID switches | 2,803 → 3,575 | 814 → 301 | 1,073 → 464 |

**Reading: the loss stays.** The gap is **71** missed crossings, against 82
with our detector and a cut-off of 41. For the aspect-free gate it is **64**,
against 68 and a cut-off of 34, so the reading is the same.

Missed crossings per scene with the label boxes:

| Scene (reference) | Gate on | Gate off | Aspect-free gate |
|---|---|---|---|
| 1 (50) | 5 | 1 | 1 |
| 2 (222) | 36 | 0 | 6 |
| 3 (20) | 2 | 0 | 0 |
| 4 (165) | 12 | 2 | 3 |
| 5 (32) | 5 | 2 | 2 |
| 6 (67) | 16 | 0 | 0 |

- **Detector errors are not needed to explain most of the loss.** Given every
  labelled box, the gate-on tracker still missed 76 crossings. Gate off missed
  5 from the same boxes.
- **No scene reverses.** Gate off missed fewer crossings in all six. Scene 2
  supplies 36 of the 71.
- **ID switches with the gate on rose** with the label boxes, from 2,803 to
  3,575, while the other two variants fell. The tracker was given
  different boxes in the two runs, and why the count rose was not measured.
- **Decision rule, deciding nothing:** it would call both candidates
  "supported". The one-way caution does not apply.

**What it does not show.** It does not say why the gate refused these boxes,
and label boxes are easier than real use. The limits above still stand. The
tally stays at three supported and one not, and the default keeps the gate on.

### Limit added after the run, 2026-12-17: every box had the same score

No rule, number or reading above changes. The SVMOT author pointed out by email
that the publisher's `det.txt` files hold the same boxes with their original
confidence scores, and recommended them for a tracker that uses scores. Ours
does: boxes scoring 0.5 or more are matched first, boxes from 0.1 up to 0.5 can
only continue a confirmed track in a second stage, and a new track needs 0.6.
The motion gate is not applied in that second stage.

This check gave every box a score of 1.0, as fixed before the run. So the
second stage was never used, and any box could start a track. **The result
describes the gate on clean, fully trusted boxes, not the tracker's normal use
of scores.**

In the four training sequences checked at intake, 174 of 30,762 supplied boxes
(0.6%) score below 0.5, and 343 (1.1%) score below 0.6. Those are not the 25
sequences used here, whose `det.txt` files we have not downloaded. A small
effect is likely on these numbers, but it has not been tested.

*Tested 2026-12-18.* The [rerun with the original scores](SVMOT_SCORES_PROTOCOL.md#result-2026-12-18)
gave the same missed crossings for all three variants (76, 5 and 12) and the
same gaps. The uniform score did not change this result.
