# RoundaboutHD again, on the publisher's corrected labels

**Rules written on 28 December 2026, before the corrected labels were downloaded.**
Runner: `experiments/roundabouthd_corrected_labels.py`.

## Why

The gate paper's RoundaboutHD test ran on 20 November 2026. On 11 December 2026
the authors [published corrected labels](https://github.com/siri-rouser/RoundaboutHD),
which fix "errors identified in the previous tracking annotations". Every
RoundaboutHD number in the paper is a comparison with the older labels, so each one
is counted again before the paper is submitted.

This is a correction, not a new test. The tracker's behaviour on these videos is
already known, and so is the older result: missed crossings fell from 69 to 22 of
245, and camera c003 broke the rule by one error.

**Earlier use.** The corrected files have never been opened here. The local research
folders hold only the older ones, taken on 20 November.

## What stays fixed

- The lines, the counter, the matching limits (3 frames, 150 pixels) and the
  decision rule of the [November test](REAL_TRAFFIC_EVIDENCE_GATE.md), unchanged.
- The tracker's output. Labels are not an input to it, so its output must match the
  published hashes. Replays run without reading any label.
- The detections. Their size and checksum in the new archive must equal those in the
  old one. If they differ, this stops and a new plan is written.

## Checks before any new count

1. With the **old** labels, the runner must give every published RoundaboutHD count.
2. The label files' format and frame numbering are checked on frames 1000–1099: label
   and detection centres must be closest with no frame shift, on every camera.

If the new files need a different reader, it is written before any crossing is
counted, and noted below.

## What is counted again

| Paper number | Cameras |
|---|---|
| The four-test table, errors per camera, the November rule | c001, c003, c004 |
| Official ByteTrack, gate on and off | c001, c003, c004 |
| Spread over cameras and sites | the three, with the other sets unchanged |
| The check from labels alone | the three, with the other sets unchanged |
| The scaled shape allowance in development (109 of 126) | all four |
| The camera that raised the question (53 to 6 of 93) | c002, outside its development window |
| The wider gate limits (not in the paper yet) | all four; c002 is development only |

How many reference crossings were added, removed or kept is reported per camera.
Label frames and vehicle IDs stay owner-local.

**Not repeated:** the tracking scores in the count-reliability studies, which the
paper does not use. They keep the older labels and are marked so.

## How the paper will use it, whichever way it falls

1. The corrected counts replace the older ones everywhere in the paper. The older
   counts are given once, next to them, with the date of the correction.
2. **The recheck cannot improve the headline.** The verdict "not supported" was given
   by the rule in November, so the paper keeps saying three of four. If the corrected
   labels pass the rule, the RoundaboutHD paragraph says so and nothing else changes.
3. It can make the headline worse. If missed crossings no longer fall, or a second
   camera gets worse, the abstract says so.
4. The other readings use their own frozen conditions again: at least half of
   VisionTrack's gap for ByteTrack, the conditions in
   [the camera analysis](CAMERA_SPREAD_ANALYSIS.md), and the two checks in
   [the limits prediction](GATE_LIMITS_PREDICTION.md). Any that changes is reported.
5. The older result files are kept as they are.

**Expectation, decides nothing:** fewer than 25 of the 245 crossings are added or
removed, the drop in missed crossings stays above 35, and the verdict stays the same.

## Result

Not run yet.
