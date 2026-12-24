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
