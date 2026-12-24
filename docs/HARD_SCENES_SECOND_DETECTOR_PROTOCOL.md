# Second detector on the hard scenes — frozen protocol

**Frozen 2026-12-24, before the second detector has run on any of these
sequences in full.** This is study S1 of the
[paper sprint](PAPER_SPRINT_2027_01.md#s1-second-detector-on-the-hard-scenes-must-do),
approved by the owner on 2026-12-23. Any change must be a dated amendment
written before the first detection part is saved. After that, no rule may
change.

"Frozen" means the rules came before the run. It does not mean the data was
unseen. What had been seen is listed below.

## The question

Switching the motion gate off recovered the most crossings on SVMOT and on
GRAM-RTM Urban1. Both results used one detector, YOLOX-X. When the
[motorway test](GRAM_RTM_SECOND_DETECTOR_PROTOCOL.md) was repeated with the much
smaller YOLOX-nano, the gain fell from six crossings to one. **Does the gate
still cost crossings on the hard scenes when the detector is much smaller?**

This is the study most likely to weaken the paper, so it goes first.

## What had already been seen

The local folders and the public records were searched on 2026-12-24, as
[every protocol now requires](GATE_PAPER_REVIEW.md#the-habit-that-let-this-through).

**The YOLOX-X results are known in full.** They are finished and published:

| Set | Reference crossings | Missed: gate on → off | Gain |
|---|---:|---:|---:|
| [SVMOT test](SVMOT_GATE_TEST_PROTOCOL.md), 9 sequences | 99 | 23 → 4 | 19 |
| [SVMOT extra scenes](SVMOT_EXTRA_SCENES_PROTOCOL.md), 16 sequences | 457 | 82 → 19 | 63 |
| [Urban1](GRAM_RTM_URBAN1_TEST_PROTOCOL.md) | 272 | 169 → 112 | 57 |
| **Together** | **828** | **274 → 135** | **139** |

**The same nano file has run on short SVMOT clips.** On 2026-11-14 it ran on
clips of ten of these 25 sequences (14, 15, 22, 23, 24, 26, 27, 28, 29 and 30),
none later than frame 300. Those checks used other counting lines, a higher
confidence floor (0.25) and a different resize, so they are a hint and not a
preview:

- **Gate off** was tried with nano on two clips, 22 and 26. It changed no count.
- **The aspect-free gate** changed no count on the lines fixed in advance. On 29
  lines chosen from earlier tracker output it recovered two crossings and lost
  one.
- On clips 14 and 29 nano gave no usable box for one crossing vehicle each. YOLOX-X
  did. So some crossings may be out of reach of any gate setting with nano.

**Nano has never run on Urban1.** Only its motorway sequences were used in the
December check.

So the early signs point towards a small gain or none.

## What changes, and what does not

- **Changes:** detections come from the local YOLOX-nano ONNX file, SHA-256
  `c789161ed43c8269fcd4e67c67eeeb4e80c622da2eb296a20bc6007bd18a0b7d`, at its
  exported 416-pixel input. It is the file used in the motorway check. Nothing
  is downloaded.
- **Unchanged:** each set keeps every rule of its own frozen test, through the
  same code: sequences, frames, label alignment, counting lines, excluded
  areas, confidence floor 0.10, NMS 0.45, the four COCO vehicle classes, the
  resize, the cancel-reversals counter with its 30-frame window, the matching
  limits, ID switches, the three variants (gate on, gate off, aspect-free gate)
  and the decision rule.

Nano and YOLOX-X differ in both model size and input size, so a difference
cannot be pinned on either one.

**Terms.** SVMOT is CC BY-NC 4.0. Urban1 is used as test data only, as its
authors agreed: nothing is tuned on it here. Images and labels stay on the
owner's laptop, and only counts and hashes are published.

## Control

Before any nano number is computed, the saved YOLOX-X detections go through the
same code. They must give every published crossing count on all three sets, and
the published tracker output hashes on SVMOT. If they do not, the run stops.

## Reading, fixed now

Each set gets its own verdict for gate off from its own unchanged rule:
supported, no harm or harmful. The three verdicts are then read together. The
gain is the number of missed crossings with the gate on, minus the number with
it off, added over the three sets.

| Reading | When | What the abstract may say |
|---|---|---|
| **Holds** | Gate off is supported on all three sets, and the gain is at least half of YOLOX-X's: 70 or more of 139 | The gate cost crossings with both detectors on the hard scenes. Both gains are given |
| **Holds, but smaller or uneven** | Gate off is supported on at least one set and harmful on none, but the first row is not met | The cost depends on the detector. Both gains are given, and any set that was not supported is named |
| **Does not hold** | Gate off is supported on no set, or harmful on any | The cost on the hard scenes was shown with one detector only. The headline claim is narrowed to that detector |

- **Why half.** It is a round number chosen by judgement, before the run. The
  motorway gain fell to a sixth, so half is not a soft target.
- **Harmful counts in full.** It blocks gate off as a default until the harm is
  explained and a new frozen test passes, as in the earlier tests.
- Missed crossings are expected to rise for every variant, because nano finds
  fewer vehicles. Only the variants on the same detections are compared.
- The aspect-free gate is judged by the same rules and reported.

## Reported alongside, deciding nothing

**Could the detector see the vehicle at all?** A gate cannot recover a vehicle
that was never detected. So each reference crossing is marked as **covered** or
not: covered means that, in at least half of the vehicle's labelled frames
within 15 frames of its crossing, some detection overlaps its labelled box by
at least 0.5 IoU. Missed crossings are then split into covered and not covered,
for both detectors.

This helps to explain a small gain. If nano misses mostly uncovered vehicles,
the detector is the limit. If covered vehicles are missed just as often with
the gate off, the gate was not the reason. Being covered does not guarantee
that a track starts, because that also needs a confident box.

Results are also given per sequence, so that study S3 can group them by camera.

## What a result allows

All three sets have been used before, so this adds to or weakens existing
evidence. It cannot stand in for the partner-venue test. It changes no default
and no published number, and it says nothing about turning traffic. It covers
two sizes of one detector family, not detectors in general.

## Compute

A timing on 20 frames of each set comes first. Detection saves a part every 500
frames and resumes from the last saved part, in sessions of at most 40 minutes
with 5-minute rests, one job at a time. Nano detections go to their own folder,
so the YOLOX-X detections are not touched. Each variant runs twice and both
runs must give byte-identical output. No download and no cost.

## Owner's prediction

Given on 2026-12-24, before the detector ran, choosing from four ranges (70 or
more, 20 to 69, 1 to 19, none or worse): **70 or more of the 139 crossings**,
so at least half of the gain survives. The prediction decides nothing. It is
recorded so that it can be compared with the result.

## Runner

[`experiments/hard_scenes_second_detector.py`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/hard_scenes_second_detector.py),
committed with this protocol and tested on made-up data. It calls the three
earlier runners and swaps only the detector.

## Result, 2026-12-24

**Reading: holds.** Gate off was supported on all three sets. It recovered
**108 crossings**, against 139 with YOLOX-X and a bar of 70. The owner's
prediction, 70 or more, was right.

Run once under the rules above, unchanged. All 22,700 SVMOT images and the
Urban1 archive matched their download hashes first. The YOLOX-X control matched
every published count on all three sets, and every tracker output hash on SVMOT.
Detection took 62 minutes in two sessions (812,126 detections); the timing had
predicted 60. Each variant ran twice with byte-identical output. Full numbers and
detection hashes are in
[`experiments/hard_scenes_second_detector_v1_result.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/hard_scenes_second_detector_v1_result.json).

Correct / false / missed crossings, and ID switches, with YOLOX-nano:

| Set (reference) | Gate on | Gate off | Aspect-free gate |
|---|---|---|---|
| SVMOT test (99) | 60 / 6 / 39, 376 | 74 / 4 / 25, 184 | 74 / 5 / 25, 261 |
| SVMOT extra (457) | 187 / 10 / 270, 744 | 218 / 7 / 239, 272 | 205 / 13 / 252, 380 |
| Urban1 (272) | 92 / 18 / 180, 588 | 155 / 17 / 117, 345 | 121 / 20 / 151, 468 |
| **Together (828)** | **339 / 34 / 489, 1,708** | **447 / 28 / 381, 801** | **400 / 38 / 428, 1,109** |

Crossings recovered by gate off, with each detector:

| Set | YOLOX-X | YOLOX-nano |
|---|---:|---:|
| SVMOT test | 23 → 4 (19) | 39 → 25 (14) |
| SVMOT extra | 82 → 19 (63) | 270 → 239 (31) |
| Urban1 | 169 → 112 (57) | 180 → 117 (63) |
| **Together** | **274 → 135 (139)** | **489 → 381 (108)** |

- **Gate off: supported on every set.** It also made fewer false crossings (34 →
  28), and ID switches fell by more than half.
- **Aspect-free gate: supported on SVMOT test and Urban1, no harm on SVMOT
  extra.** It recovered 61 crossings, and false crossings rose from 34 to 38.
- **Preference rule:** the aspect-free gate on both SVMOT sets, because gate off
  was less than 10% better there in total errors (29 against 30, and 246 against
  265). Gate off on Urban1 (134 against 171).

**The gain is uneven.** The two halves of the total moved in opposite directions:

- On **Urban1** the gain did not shrink (57 → 63).
- On **SVMOT** it roughly halved (82 → 45). The extra scenes alone gave 31 of 63,
  just under half. The bar was set on the total, so this does not change the
  reading, but any text quoting 108 should give this split too.
- Nano is a weak detector here. Even with the gate off it missed 381 of 828
  crossings, against 135 for YOLOX-X. Gate off removed 22% of nano's misses and
  51% of YOLOX-X's.

**Could the detector see the vehicle?** Nano covered 643 of the 828 crossing
vehicles, and YOLOX-X 803.

| | Covered | Missed, gate on → off, covered | Missed, gate on → off, not covered |
|---|---:|---:|---:|
| YOLOX-X | 803 | 249 → 110 | 25 → 25 |
| YOLOX-nano | 643 | 310 → 208 | 179 → 173 |

In net counts, 102 of nano's 108 recovered crossings came from vehicles it could
see. Most of the vehicles it could not see stayed missed either way.

**Where the SVMOT gain went** (worked out after the result, so a description and
not a test). Scene 2, one camera with 222 reference crossings, explains 29 of
the 32 crossings by which the gain on the extra scenes fell. Nano covered only
115 of its 222 vehicles and missed 198 with the gate on. YOLOX-X's gain there was
46, and nano's was 17.

**Against the November clips.** They pointed towards a small gain or none. They
were too short to show this one.

**Checked separately.** A second script worked out all six verdicts again from
the saved counts and agreed. A fresh nano pass on 44 randomly chosen frames gave
the same boxes as the saved ones.

**What this allows.** By the frozen reading, the abstract may say that the gate
cost crossings with both detectors on the hard scenes, giving both gains (139
and 108 of 828). It still covers two sizes of one detector family, on videos used
before. It changes no default and no published number. The partner-venue test and
turning traffic remain open.
