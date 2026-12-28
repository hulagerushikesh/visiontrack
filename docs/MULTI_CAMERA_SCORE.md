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

We read a description of the
[RoundaboutHD authors' script](https://github.com/siri-rouser/multi_camera_tracking_labelling_tool)
on 28 December, prepared by an automated reader. We have not run it.

| | Authors' script | Ours |
|---|---|---|
| Overlap needed | A distance limit of 0.7, which should mean an overlap of 0.3 or more | 0.5 unless told otherwise; 0.3 can be asked for |
| The same ID twice in one frame of one camera | Keeps the first prediction | Stops with an error |
| Predictions from a camera without labels | Ignored | Stops with an error |
| IDs seen by a single camera | Kept | Kept, unless asked to drop them |
| Keeping cameras apart | Adds the last frame number of the previous camera, so a frame numbered 0 could land on it | Uses the camera number and frame number together |

Ours stops on odd input because a silent repair can hide a fault in our own files.
Step 2 runs both scripts on the same made-up cases. It needs one small package,
`motmetrics` 1.4.0, which is not installed here.

## What has been checked

- The worked example above, counted by hand.
- 40 random made-up scenes, against a slow method that tries every possible pairing.
- 40 larger random scenes, against [TrackEval](https://github.com/JonathonLuiten/TrackEval),
  the reference program for one-camera scores, with the cameras placed one after the
  other in time.
- Renaming the IDs or reordering the rows changes nothing.
- The same scenes with the pairing redone by VisionTrack's own solver.

## What this does not show

It shows that the arithmetic is right on made-up cases. It says nothing about the
gate, about matching vehicles between cameras, or about RoundaboutHD.
