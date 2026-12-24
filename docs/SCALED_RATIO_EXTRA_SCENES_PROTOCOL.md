# A fix that keeps the gate, on 16 more road sequences — frozen protocol

**Frozen 2026-12-24, before the fix has run on any of these sequences.** This is
study S2 of the [paper sprint](PAPER_SPRINT_2027_01.md#s2-a-fix-that-keeps-the-gate-must-do),
approved by the owner on 2026-12-23. Any change must be a dated amendment
written before the first `run` step. After that step, no rule may change.

"Frozen" means the rules came before the run. It does not mean the data was
unseen. What had been seen is listed below, and it makes the main prediction
easier to pass than it looks.

## The question

Switching the motion gate off recovers most of the vehicle crossings it costs,
but it also removes a safety check. **Can a gate that allows for a vehicle's
shape recover at least half of them while staying on?**

## The fix

The **scaled ratio** with **reference ratio 0.3**. The filter's allowed change in
a box's width-to-height ratio is multiplied by the box's own ratio divided by
0.3, instead of being the same for a person and a truck. Everything else is the
library default.

It was chosen on 2026-11-30 from RoundaboutHD and the first SVMOT test, two weeks
before the extra-scenes check fetched these 16 sequences
([development record](VEHICLE_MOTION_SETTINGS_DEVELOPMENT.md)). The code is
`experiments/vehicle_motion_settings.py`, SHA-256 `64ac4c00…681c81`, unchanged
since then. The runner stops if that file differs.

**Only 0.3 runs.** The development record notes that a smaller number might do
better. No other number is tried here, before or after the result.

## Data

The 16 SVMOT training sequences of the
[extra-scenes check](SVMOT_EXTRA_SCENES_PROTOCOL.md): four cameras, 14,450
frames, 457 reference crossings. The saved YOLOX-X detections, lines, road
masks, counter, matching limits and ID-switch method are that check's own,
through the same code.

## What had already been seen

The local folders and the public records were searched on 2026-12-24.

**The fix has never run on these sequences.** On vehicles, it has run on:

| Data | Of the crossings gate off gains, the fix recovered |
|---|---|
| RoundaboutHD and the first SVMOT test (used to choose it) | 109 of 126 |
| GRAM-RTM Urban1 (replay, not a test) | 35 of 57 |
| GRAM-RTM motorway (replay, not a test) | 1 of 6 |

**Everything else about these sequences is known:**

- **The two ends of the comparison are published**, so the bars below are known
  numbers:

  | YOLOX-X, 457 crossings | Correct | False | Missed | ID switches |
  |---|---:|---:|---:|---:|
  | Gate on | 375 | 5 | 82 | 2,220 |
  | Gate off | 438 | 2 | 19 | 570 |
  | Aspect-free gate | 424 | 3 | 33 | 781 |

- **The aspect-free gate recovered 49 of the 63.** In development it and the fix
  recovered the same number of crossings, 109 each. So a good result is likely.
- **The labels were checked for shape change** in the
  [study of the gate's limits](GATE_LIMITS_PREDICTION.md#result-2026-12-24). There,
  58 of the 63 crossings recovered on these sequences belonged to vehicles whose
  own labels broke the gate, and over all data shape was nearly always the largest
  part. That also points to a good result.
- **Other finished runs here:** YOLOX-nano, the labelled boxes and the official
  ByteTrack code. None included the fix.
- **The idea came partly from here.** On 2026-11-14, frames 151–270 of `seq_14`
  and `seq_15` were opened. A trace of one lost vehicle in `seq_14` was the first
  sign that shape change was the cause. That check dropped the shape part of the
  gate; it did not scale it.

So this is new data for the fix, not a new dataset and not an unseen one.

## The prediction

These are the three checks of the
[partner-venue protocol](VEHICLE_MOTION_SETTINGS_CONFIRMATION_PROTOCOL.md#the-prediction-written-before-the-data),
written on 2026-11-30 and used here through the same code. Against gate on, the
fix must:

| Check | Rule | What that means here |
|---|---|---|
| 1. Recovery | at least half of the crossings gate off gains | at least 32 of 63 |
| 2. False crossings | no more than 2 extra, or 10% of gate off's gain, whichever is larger | 11 or fewer in all |
| 3. ID switches | no more than 10% above gate on | 2,442 or fewer |

All three hold: **confirmed on these sequences**. Any one fails: **not
confirmed**.

**A sharper expectation, since that bar is low.** From the two known results, the
fix should recover **49 to 55 of the 63**: 49 is what the aspect-free gate got
here, and 55 is the 87% the fix reached in development. This decides nothing, but
the result is reported against it:

- **Below 49:** scaling the shape limit does less than dropping it. The simpler
  aspect-free gate is then the better way to keep a gate on this data.
- **49 to 55:** as expected.
- **Above 55:** better than in development.

## The other two judgements

**The SVMOT rule.** The fix is also judged against gate on by the
[first SVMOT test's rule](SVMOT_GATE_TEST_PROTOCOL.md#decision-rule), as gate off
was: supported, no harm or harmful.

**Against gate off.** The existing preference rule: if both are supported, the
fix is preferred unless gate off has at least 10% fewer total errors **and** no
more false crossings. Gate off has 21 errors, 2 of them false. So the fix is
preferred only with 23 errors or fewer, or with fewer than 2 false crossings. We
expect gate off to stay preferred.

## A second look with the smaller detector

The same 16 sequences also have saved YOLOX-nano detections, from the
[second-detector study](HARD_SCENES_SECOND_DETECTOR_PROTOCOL.md). The fix runs on
those too, with the same three checks:

| YOLOX-nano, 457 crossings | Correct | False | Missed | ID switches |
|---|---:|---:|---:|---:|
| Gate on | 187 | 10 | 270 | 744 |
| Gate off | 218 | 7 | 239 | 272 |
| Aspect-free gate | 205 | 13 | 252 | 380 |

It would need at least 16 of 31 recovered, 13 or fewer false crossings and 818 or
fewer ID switches. The aspect-free gate recovered 18 of 31 here, so this one is
closer. **The YOLOX-X result decides.** The nano result is reported next to it, and
if the two disagree the paper says so in the same sentence.

## Reported alongside, deciding nothing

- Counts for each sequence and each camera, for all four variants.
- Any camera where the fix makes more than 2 extra errors than gate on, by name.
- The three checks again without `seq_14` and `seq_15`.
- A one-sided sign test over sequences. Sequences from one camera are not
  independent, so it will look stronger than it is.

## What a result allows the paper to say

- **Confirmed, gate off preferred:** a fix that keeps the gate recovers part of
  the loss, with the number, and switching the gate off is still better on these
  roads.
- **Confirmed, fix preferred:** the pedestrian shape setting, not the gate itself,
  explains the loss on SVMOT-type roads.
- **Not confirmed:** no tested fix that keeps the gate recovers half the loss on
  new sequences.

In every case the paper also gives the GRAM-RTM figures above, where the fix did
much less. No result here changes the library default, the
[default-change proposal](DEFAULT_CHANGE_PROPOSAL.md), an earlier verdict or the
partner-venue confirmation, which stays paused. This study cannot replace that
one: it is the same publisher, the same kind of view and mostly straight roads.

## Runner

[`experiments/scaled_ratio_extra_scenes.py`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/scaled_ratio_extra_scenes.py),
committed with this protocol and tested on made-up data.

1. **`check`** replays gate on, gate off and the aspect-free gate, and stops
   unless every output fingerprint, crossing count and ID-switch total equals the
   published one. It never builds the fix.
2. **`run`** repeats those checks sequence by sequence, then replays the fix
   twice. The two outputs must be byte-identical. It prints no counts.
3. **`read`** applies the rules above to the saved parts.

It uses saved detections only: no detector, no download, no cost, and a few
minutes of laptop time. `run` waits for this protocol to be merged and for the
owner's go-ahead. Only counts, totals and fingerprints are published.

## Controls, recorded 2026-12-24. No rule changes.

`check` ran on both detectors' saved boxes. All 96 results (16 sequences, three
published variants, two detectors) matched the published fingerprints, crossing
counts and ID-switch totals, and each was replayed twice. It took about two and a
half minutes. **The fix has not been run.**

## Result, 2026-12-24

Run once, with the owner's approval, after these rules were merged. Every control
matched again, and the fix gave byte-identical output on both replays of every
sequence. Full counts:
[`experiments/scaled_ratio_extra_scenes_v1_result.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/scaled_ratio_extra_scenes_v1_result.json).

**The prediction is confirmed on these sequences.** With YOLOX-X:

| Check | Needed | Fix |
|---|---|---|
| 1. Recovery | at least 32 of 63 | **56 of 63** (89%) |
| 2. False crossings | 11 or fewer | **3** (gate on 5, gate off 2) |
| 3. ID switches | 2,442 or fewer | **848** (gate on 2,220, gate off 570) |

- **Against the expected range (49 to 55): above it, by one crossing.** The share,
  89%, is about what development gave (87%). This is not a surprise worth a claim.
- **SVMOT rule: supported.** No sequence had more errors than with the gate on.
- **Against gate off: gate off stays preferred,** with 21 total errors against 29
  and one fewer false crossing. This was expected.
- **By camera, change in total errors:** scene 1 −3, scene 2 −41, scene 3 −1,
  scene 4 −13. No camera got worse. Scene 2 supplies 41 of the 58 errors removed.
- **Without the two sequences opened in November:** the same, 56 of 63.
- **Sign test, deciding nothing:** fewer errors in 13 sequences, more in none
  (p = 0.0001).

Correct / false / missed crossings, and ID switches, with YOLOX-X:

| Sequence (reference) | Gate on | Gate off | Aspect-free gate | Scaled ratio |
|---|---|---|---|---|
| seq_02_evening (25) | 21 / 4 / 4, 210 | 23 / 2 / 2, 67 | 23 / 3 / 2, 86 | 23 / 3 / 2, 84 |
| seq_03_evening (25) | 23 / 0 / 2, 154 | 23 / 0 / 2, 41 | 23 / 0 / 2, 44 | 23 / 0 / 2, 45 |
| seq_05_morning (41) | 32 / 0 / 9, 169 | 36 / 0 / 5, 47 | 37 / 0 / 4, 60 | 37 / 0 / 4, 76 |
| seq_06_morning (26) | 17 / 0 / 9, 137 | 25 / 0 / 1, 53 | 25 / 0 / 1, 65 | 25 / 0 / 1, 65 |
| seq_07_morning (23) | 14 / 0 / 9, 70 | 22 / 0 / 1, 13 | 16 / 0 / 7, 23 | 19 / 0 / 4, 29 |
| seq_08_morning (25) | 16 / 0 / 9, 126 | 24 / 0 / 1, 21 | 23 / 0 / 2, 40 | 24 / 0 / 1, 41 |
| seq_09_morning (10) | 9 / 0 / 1, 30 | 10 / 0 / 0, 15 | 10 / 0 / 0, 19 | 10 / 0 / 0, 19 |
| seq_10_morning (34) | 28 / 0 / 6, 195 | 34 / 0 / 0, 91 | 32 / 0 / 2, 107 | 33 / 0 / 1, 118 |
| seq_11_morning (34) | 23 / 0 / 11, 154 | 33 / 0 / 1, 48 | 30 / 0 / 4, 60 | 30 / 0 / 4, 63 |
| seq_12_morning (29) | 26 / 0 / 3, 101 | 27 / 0 / 2, 23 | 26 / 0 / 3, 40 | 28 / 0 / 1, 41 |
| seq_14_evening (10) | 10 / 0 / 0, 62 | 10 / 0 / 0, 15 | 10 / 0 / 0, 18 | 10 / 0 / 0, 18 |
| seq_15_evening (5) | 5 / 0 / 0, 44 | 5 / 0 / 0, 20 | 5 / 0 / 0, 27 | 5 / 0 / 0, 26 |
| seq_16_evening (5) | 4 / 0 / 1, 31 | 5 / 0 / 0, 10 | 5 / 0 / 0, 12 | 5 / 0 / 0, 12 |
| seq_18_evening (59) | 54 / 0 / 5, 227 | 56 / 0 / 3, 18 | 55 / 0 / 4, 43 | 55 / 0 / 4, 53 |
| seq_19_evening (71) | 64 / 1 / 7, 247 | 71 / 0 / 0, 23 | 71 / 0 / 0, 42 | 71 / 0 / 0, 47 |
| seq_21_evening (35) | 29 / 0 / 6, 263 | 34 / 0 / 1, 65 | 33 / 0 / 2, 95 | 33 / 0 / 2, 111 |
| **Pooled (457)** | **375 / 5 / 82, 2,220** | **438 / 2 / 19, 570** | **424 / 3 / 33, 781** | **431 / 3 / 26, 848** |

### Second look, with the smaller detector

The three checks hold here too, by less:

| YOLOX-nano | Needed | Fix |
|---|---|---|
| Recovery | at least 16 of 31 | 20 of 31 (65%) |
| False crossings | 13 or fewer | 13 (gate on 10, gate off 7) |
| ID switches | 818 or fewer | 367 (gate on 744, gate off 272) |

- **No room to spare on false crossings:** 13 is the most the rule allowed.
- **SVMOT rule: no harm, not "supported".** That rule sets the allowance from the
  fix's own gain, which gives 2 extra false crossings, and the fix added 3.
- Gate off is preferred here as well (246 total errors against 263).

### How to read it

- **A gate that allows for a vehicle's shape can stay on and keep most of the
  gain, on SVMOT-type roads.** That answers "you offer no fix" for these roads.
- **It is not a general fix.** On GRAM-RTM the same setting recovered 35 of 57 on
  Urban1 and 1 of 6 on the motorway. This fits the
  [study of the gate's limits](GATE_LIMITS_PREDICTION.md#result-2026-12-24), where
  shape explained the losses on SVMOT and not on GRAM-RTM.
- **Switching the gate off was still better in total** on both SVMOT sets (6
  errors against 7, and 21 against 29) and on GRAM-RTM (Urban1 125 against 147,
  the motorway pair 25 against 30). RoundaboutHD is mixed: 37 against 50 over all
  four cameras, but a tie at 28 over the three used in its test, where the fix did
  better on c003 (4 against 6) and c004 (13 against 15).
- **Is it better than simply dropping shape from the gate?** Not shown. It
  recovered 56 against 49 here, but all seven extra crossings come from four
  sequences of one camera. With the smaller detector it was 20 against 18, and in
  development the two tied at 109. This comparison was made after the result.
- **The limits stated above stand:** the same publisher, view and labels as
  before, mostly straight roads, and a bar that earlier results had made easy.

### Checks

A second calculation, with a filter, a crossing counter and a matching step
written separately from the project's code, gave the same crossings and ID
switches for all 16 sequences with both detectors. It used the project's own
association step and ID-switch scorer.

### What this changes

No default, preset, earlier verdict or proposal. The number 0.3 stays as it is,
and the partner-venue confirmation stays paused. The paper gains one result: a fix
with rules fixed in advance that keeps the gate and recovers 89% of the loss on
one dataset, next to the dataset where it recovers 57% (36 of 63).
