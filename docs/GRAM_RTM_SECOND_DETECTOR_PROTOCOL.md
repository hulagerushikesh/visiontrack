# GRAM-RTM second-detector check — frozen protocol

**Frozen 2026-12-01, before the second detector had run on any GRAM-RTM
frame.** This is item C2 of the [December plan](PLAN_DECEMBER_2026.md),
approved by the owner on 2026-12-01. Any change must be a dated amendment
written before the first detection part is saved. After that, no rule may
change.

## The question

Every traffic test that supported switching the motion gate off (GRAM-RTM,
SVMOT and Urban1) used the same detector, YOLOX-X. This check asks whether the
GRAM-RTM result still holds when only the detector changes. If it does, the
benefit is less likely to be a side effect of one detector's boxes.

## What changes, and what does not

- **Changes:** detections come from the local YOLOX nano ONNX file, SHA-256
  `c789161ed43c8269fcd4e67c67eeeb4e80c622da2eb296a20bc6007bd18a0b7d`, at its
  exported 416-pixel input. Nothing is downloaded.
- **Unchanged from the [GRAM-RTM protocol](GRAM_RTM_TEST_PROTOCOL.md):** the
  two sequences (M-30 and M-30-HD, all frames), frame alignment (label file
  *k* belongs to image *k*+1), exclusion regions, confidence floor 0.10, NMS
  IoU 0.45, the four COCO vehicle classes, `legacy` resize on BGR frames, the
  half-height counting line with the 40% and 60% lines as sensitivity checks,
  the one-second cancel-reversals counter, matching limits, the three variants
  (gate on, gate off, aspect-free gate) and the decision rule.

Nano and YOLOX-X differ in both model size and input size, so any difference
cannot be pinned on either one. That is acceptable: the question is only
whether the gate result survives a different detector.

## Reading, fixed now

- **Gate off replicates** if its verdict under the unchanged rule is again
  **supported**. Any other verdict means it does not replicate on this
  detector, and that is reported as it is.
- **The aspect-free gate stays safe** if its verdict is **supported** or
  **no harm**.
- Missed crossings are expected to rise for every variant, because nano finds
  fewer vehicles. Only the comparison between variants on the same detections
  matters.

## What a result allows

GRAM-RTM has already been used, so this check can add to or weaken the
supporting evidence. It cannot stand in for the held-out partner-venue test,
and it changes no default, verdict or published number.

## Compute

Timing is measured on 20 frames per sequence before the full run. Detection
saves a part every 500 frames and resumes from the last saved part, in
sessions of at most 40 minutes with 5-minute rests, one job at a time.
Detections go to their own folder, so the YOLOX-X detections are not touched.
Each variant runs twice and both runs must give byte-identical output.

## Runner

[`experiments/gram_rtm_second_detector.py`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/gram_rtm_second_detector.py),
committed with this protocol. It reuses the GRAM-RTM runner's code, with only
the detector swapped.

## Result, 2026-12-01

Run once under the rules above, unchanged. The 20-frame timing predicted
about 7 minutes; the full detector run took 6 minutes in one session (M-30:
79,687 detections; M-30-HD: 77,643), peak memory under 200 MB. Each variant
ran twice on each sequence with byte-identical output. Full numbers and
detection hashes are in
[`experiments/gram_rtm_second_detector_v1_result.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/gram_rtm_second_detector_v1_result.json).

Main line, cancel-reversals counter (correct / false / missed):

| Sequence (reference) | Gate on | Gate off | Aspect-free gate |
|---|---|---|---|
| M-30 (266) | 246 / 0 / 20 | 246 / 0 / 20 | 246 / 0 / 20 |
| M-30-HD (236) | 229 / 0 / 7 | 230 / 0 / 6 | 231 / 0 / 5 |
| **Pooled (502)** | 475 / 0 / 27 | 476 / 0 / 26 | 477 / 0 / 25 |

- **Gate off: supported, so it replicates by the frozen reading.** But the
  gain is one crossing, against six with YOLOX-X, and it comes from M-30-HD,
  where YOLOX-X showed no gain. On M-30, where YOLOX-X showed all six, nano
  shows none at the main line.
- **Aspect-free gate: supported** (it was "no harm" with YOLOX-X), with two
  fewer misses. Under the preference rule the aspect-free gate is preferred on
  this detector, since gate off does not have 10% fewer errors (26 against
  25). With YOLOX-X, gate off was preferred.
- No variant made a false crossing. The plain counter gives the same totals.
- At the 60% sensitivity line on M-30, gate off recovers five crossings
  (32 → 27 missed) and the aspect-free gate two, the same direction as
  YOLOX-X. At the 40% line all three tie.
- Nano did not miss more than YOLOX-X here: 27 pooled misses with the gate on,
  against 30.

**What this allows.** Neither gate candidate does harm with a second detector,
so their safety on straight motorway traffic does not depend on YOLOX-X. The
size of gate off's benefit does: it shrinks from six crossings to one, and
which camera it comes from changes. With differences of one or two crossings,
this check cannot rank gate off against the aspect-free gate. It changes no
default, verdict or published number, and the held-out partner venue still
decides.
