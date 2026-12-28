# How the multi-camera score works

Written 2026-12-28. Stage 1, step 1 of the [multi-camera plan](MULTI_CAMERA_PLAN.md).
Code: `experiments/multi_camera_score.py`. Tests: `tests/test_multi_camera_score.py`.

**Nothing real has been scored.** Every number on this page comes from made-up
vehicles. The real multi-camera labels are still unopened.

## The question the score answers

A vehicle drives past several cameras. A good system gives it **one ID everywhere**.
The score, IDF1, is the share of boxes that carry the right ID:

1. Compare the labels and the predictions box by box, inside one camera and one
   frame at a time. Two boxes agree when they overlap enough.
2. Pair each labelled vehicle with **at most one** predicted ID, across all cameras
   together, so that as many boxes as possible agree.
3. Boxes that agree under that pairing are right (IDTP). The other labelled boxes are
   missed (IDFN), and the other predicted boxes are wrong (IDFP).
4. IDF1 = 2 × IDTP ÷ (labelled boxes + predicted boxes).

This is the usual definition
([Ristani et al., 2016](https://arxiv.org/abs/1609.01775)). Only step 2 differs from
the one-camera score: the pairing has to hold in every camera at once.

## A worked example

Cars A and B each pass camera 1 and then camera 2, with 10 boxes in each camera. That
makes 40 labelled boxes.

| What the system does | Across cameras | Inside each camera |
|---|---|---|
| Everything right | 100% | 100% |
| Does not see that A is the same car in camera 2 | 75% | 100% |
| Swaps A and B in camera 2 | 50% | 100% |
| Breaks A's track halfway through camera 1 | 87.5% | 87.5% |
| Follows a third thing for 10 frames that is not labelled | 88.9% | 88.9% |

The last column pairs the IDs again for every camera. It can never be lower than the
first, because a pairing that holds everywhere also holds in each camera. **The
difference between the columns is what the matching between cameras lost.** Reporting
both separates a tracker's mistakes from a matcher's.

## A choice that could decide our result

RoundaboutHD's multi-camera labels are described as holding the vehicles seen by **at
least two cameras**. A tracker also follows vehicles seen by only one. Those are
correct tracks, but the score counts them as wrong.

One answer is to drop every predicted ID that appears in a single camera. The code can
do this (`only_multi_camera`), and it is **off by default**, because it is not neutral:

- It removes correct tracks of unlabelled vehicles, which is the purpose.
- It also removes any piece of a broken track that was not linked to another camera.
  Those pieces would otherwise count against the tracker. With the gate on, the tracker
  handed out more than twice as many IDs, so this step could hide part of what we want
  to measure.
- It punishes missed links more: the second row of the table falls from 75% to 66.7%.

The stage 3 rules must therefore fix this choice before the run and report the score
both ways.

## Compared with the authors' script

On 28 December we ran the
[RoundaboutHD authors' script](https://github.com/siri-rouser/multi_camera_tracking_labelling_tool),
unchanged, next to ours on the same made-up boxes. **All 61 scenes gave the same counts
of right, wrong and missed boxes**, at the authors' overlap limit of 0.3. The scenes are
the missed link above, 40 random scenes and 20 larger ones. In more than 30 of them a
limit of 0.5 would have given a different answer, so the limit was really tested too.

The two differ only on odd input:

| Input | Authors' script | Ours |
|---|---|---|
| Frames numbered from 0 | **Can go wrong: a perfect answer scored 115%** | Correct |
| The same predicted ID twice in one frame of one camera | Keeps the first | Stops with an error |
| The same labelled ID twice in one frame of one camera | Counts both: a perfect answer scored 101% | Stops with an error |
| Predictions from a camera without labels | Ignores them | Stops with an error |
| No predictions at all | Stops with an error | 0% |

Ours stops on odd input because a silent repair can hide a fault in our own files.

**Why frame 0 matters.** The authors' script puts the cameras one after the other in
time by adding the last frame number of the camera before. Frame 0 of a camera then
lands on the last frame of the previous one, and boxes from two cameras are compared.
The 115% comes from videos of only 10 frames. At most one frame of each later camera is
affected, so a long recording should barely change. The authors' README says their label
frames start at 1, so this does not suggest that their published scores are wrong.

**A trap for our own run.** In RoundaboutHD the label frames start at 1, but the
detection files start at 0. The stage 3 rules must say that 1 is added to the detection
frames, and check it before scoring.

To repeat the comparison, make a folder with these three files, set
`VISIONTRACK_AUTHORS_SCORER` to it and run the tests. Without the folder the two
comparison tests are skipped, so **the hosted checks do not run them**.

| File | Goes in | SHA-256 |
|---|---|---|
| `eval_label.py`, commit `1313e58` | `script/` | `a99b30d2574f68573a0bf36eccd467ffe494d5c12e28e3c0c34ff5c3d62ca339` |
| `motmetrics` 1.4.0, unpacked | `packages/` | `cd4d691bd787360f1cd0a2127fe8a14d0646fb2912b344a9498719e132b25738` |
| `xmltodict` 1.1.1, unpacked | `packages/` | `6bf5d7f787c3faa3d6925421162bc403bc8bc8294a915cbf710b23f3b7beed96` |

The test supplies two small things from outside the script: an empty stand-in for
`pytrec_eval`, which the script imports and never uses, and one NumPy function that
newer versions removed.

## What has been checked

- The worked example above, counted by hand.
- 40 random made-up scenes, against a slow method that tries every possible pairing.
- 40 larger random scenes, against [TrackEval](https://github.com/JonathonLuiten/TrackEval),
  the reference program for one-camera scores, with the cameras placed one after the
  other in time.
- 61 scenes against the dataset authors' own script, as described above.
- Renaming the IDs or reordering the rows changes nothing.
- The same scenes with the pairing redone by VisionTrack's own solver.

## What this does not show

It shows that the arithmetic is right on made-up cases. It says nothing about the
gate, about matching vehicles between cameras, or about RoundaboutHD.
