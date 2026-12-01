# GRAM-RTM second-detector check — frozen protocol

**Frozen 2026-12-01, before the second detector has run on any GRAM-RTM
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
