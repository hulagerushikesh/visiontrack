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

## Result, 28 December 2026

**Every count is the same.** The correction removes 26 duplicate rows from the
single-camera labels: 2 on c001, 10 on c003, 14 on c004 and none on c002. Each was
a second box for a vehicle that already had one in that frame. No other row changed.

| Camera | Rows, old → corrected | Reference crossings kept / removed / added | Missed, gate on → off | False, gate on → off |
|---|---|---|---|---|
| c001 | 61,711 → 61,709 | 123 / 0 / 0 | 33 → 5 | 0 → 2 |
| c003 | 59,816 → 59,806 | 28 / 0 / 0 | 3 → 2 | 2 → 4 |
| c004 | 56,732 → 56,718 | 94 / 0 / 0 | 33 → 15 | 1 → 0 |
| **Three cameras** | | **245 / 0 / 0** | **69 → 22** | **3 → 6** |

- **The verdict stays "not supported".** Camera c003 still has six errors with the gate
  off against five with it on.
- Official ByteTrack, the spread over cameras, the check from labels alone, the shape
  allowance, the wider limits and c002's 53 to 6 of 93 also came out exactly as before.
- **Checks.** The detection files are the same as in November. Every tracker output
  matched its published hash. The old labels gave every published count first.
- The expectation was too cautious: it allowed up to 25 changed crossings, and there
  were none.

**What this does and does not show.** The paper's RoundaboutHD numbers do not depend on
which release of the labels is used. It is no new evidence about the gate, and it does
not show that the remaining labels are free of errors.

The multi-camera label file changed more, from 7.9 to 8.1 million bytes. The paper does
not use it; the [multi-camera plan](https://github.com/hulagerushikesh/visiontrack/blob/research/multi-camera/docs/MULTI_CAMERA_PLAN.md)
will use only the corrected one.

**Download.** 17.7 MB by partial reads of `RoundaboutHD.zip` on Hugging Face
(8,075,397,921 bytes): the file list, the labels and the two README files. No video.

Result file: `experiments/roundabouthd_corrected_labels_v1_result.json`.
