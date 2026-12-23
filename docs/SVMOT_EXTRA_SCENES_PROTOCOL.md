# SVMOT extra-scenes check — frozen protocol

> **Correction, 2026-12-23.** Two of these 16 sequences were not unopened:
> frames 151–270 of `seq_14` and `seq_15` had been opened on 2026-11-14, and
> gate comparisons had run on them and on four of the five sequences left out.
> The rules, counts and verdict are unchanged. Details are
> [at the end](#correction-2026-12-23). The frozen text is left as it was written.

**Frozen 2026-12-15, before any file from these 16 sequences has been
downloaded or opened.** Any later change must be a dated amendment written
before the first detector run. After that run, no rule may change.

**Extra evidence only.** This is not the partner-venue test and cannot replace
it, whatever the result. The reason is in
[the third source screen](SOURCE_SCREEN_2026_12_15.md#svmot-training-scenes-useful-but-not-as-the-partner-venue):
SVMOT was chosen again knowing that its first result favoured gate off.

## The question

The [SVMOT test](SVMOT_GATE_TEST_PROTOCOL.md) supported switching the motion
gate off, cutting missed crossings from 23 to 4, but it covered two scenes.
Does the same result appear in four other scenes of the same dataset, or was it
a property of those two?

## Data

The publisher's training split has 21 sequences in four scenes. No VisionTrack
tracker comparison has run on any of them.

| Scene | Used here | Left out, looked at earlier |
|---|---|---|
| 1 | `seq_02`, `seq_03` (evening) | `seq_01_evening` |
| 2 | `seq_05` to `seq_12` (morning) | `seq_04_morning` |
| 3 | `seq_14`, `seq_15`, `seq_16` (evening) | `seq_13_evening` |
| 4 | `seq_18`, `seq_19`, `seq_21` (evening) | `seq_17_evening`, `seq_20_evening` |

**What has been seen already.** Images and labels of `seq_01`, `seq_04`,
`seq_13` and `seq_17`, and at least one image of `seq_20`, were opened during
the [intake](SVMOT_INTAKE.md) and an earlier check. So the four camera views
are known, though nothing was counted or tracked on them. A detector was run
on 29 frames of `seq_04`. The 16 sequences above are unopened.

**Licence:** CC BY-NC 4.0, non-commercial research. Images and labels stay
owner-local. Only counts, ID-switch totals and hashes are published.

**Labels.** The release does not say how they were made. The author was asked
on or after 2026-12-15. If the author answers that people did not check
them, the test stops, or its result is withdrawn as evidence if it has
already run. If there is no answer, the result carries that limit.

## What is unchanged

Everything the first SVMOT test fixed, through the same code: the counting
line set from each sequence's road mask alone, the road-mask filter, the box
centre, the pinned YOLOX-X file and its settings, the cancel-reversals counter
with a 30-frame window, matching within 6 frames and 3.9% of the frame width,
ID switches from TrackEval's CLEAR metric at IoU 0.5, the three variants (gate
on, gate off, aspect-free gate), two byte-identical runs of each, and the
[decision rule](SVMOT_GATE_TEST_PROTOCOL.md#decision-rule) with its preference
rule. The publisher's supplied detections are not used, because they copy the
labels.

## Order of work

1. **Labels and masks first.** Fetch only `gt/gt.txt`, `seqinfo.ini` and
   `roi_mask.png` for the 16 sequences, by range reads, each passing its ZIP
   CRC. Set the lines from the masks, then count the reference crossings. The
   runner refuses this step once any image is present.
2. **Stop rule.** The test goes on only if there are at least **30 reference
   crossings in total** and at least **5 in each of 3 scenes**. Otherwise it is
   **inconclusive**, the count is published, and no image is downloaded.
3. **Images**, with the same checks and a per-file SHA-256 receipt. Expected
   to be about 9 GB.
4. **Detector**, then one **run** of the comparison.

Steps 1 and 3 each need the owner's approval with the exact size stated. Step
4 needs the owner's approval before it starts.

## Reading, fixed now

- **The SVMOT result repeats** if gate off is again **supported**. Any other
  verdict means it does not, and is reported as it is.
- **Uneven:** any scene where gate off makes more than 2 extra errors (false
  plus missed) than gate on is named next to the verdict, even if the pooled
  verdict is "supported".
- **Harmful counts in full.** As in the first SVMOT test, a "harmful" verdict
  blocks that candidate as a default until the harm is explained and a new
  frozen test passes. The limit on this test works one way: it cannot carry a
  default change, but it can stop one.
- The aspect-free gate is judged by the same rule and reported.

**Reported alongside, deciding nothing:** the change in errors per scene, and a
one-sided sign test over sequences. Sequences from one scene share a camera and
are minutes of the same traffic, so they are not independent and the sign test
will look stronger than it is.

## What a result allows

It can be added to the evidence table of the
[default-change proposal](DEFAULT_CHANGE_PROPOSAL.md) as extra evidence, as
Urban1 was. It does not change that proposal's decision table, the backup
rule, the default or any published number. All scenes are elevated views with
many parked vehicles, so it says nothing about turning traffic.

## Compute

The first SVMOT run took 183 minutes for 8,250 frames, about 1.3 seconds each.
The 16 sequences hold fewer than 18,650 frames, so the detector needs **at most
7 hours, and probably about 5**. It runs in sessions of at most 40 minutes with
5-minute rests, one job at a time, saving every 500 frames.

## Runner

[`experiments/svmot_extra_scenes.py`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/svmot_extra_scenes.py),
committed with this protocol and tested on made-up data only. It calls the
first SVMOT runner's code and adds only the sequence list, the stop rule and
the per-scene report.

## Label count, recorded 2026-12-15. No rule changes.

With the owner's approval, the labels, settings files and road masks of the 16
sequences were range-read from the publisher archive: **48 files, 1.2 MB, every
ZIP CRC passed**. No image has been downloaded or viewed, and no detector or
tracker has run. The count was run twice with identical output.

| Scene | Sequences | Reference crossings |
|---|---|---|
| 1 | 2 | 50 |
| 2 | 8 | 222 |
| 3 | 3 | 20 |
| 4 | 3 | 165 |
| **Total** | **16** | **457** |

- **The stop rule passes:** 457 crossings against the 30 needed, and all four
  scenes have at least 5. The first SVMOT test had 99.
- **Uneven spread:** scenes 2 and 4 hold 85% of the crossings, so they will
  dominate the pooled numbers. Scene 3 has only 20, 5 to 10 per sequence, so it
  can say little on its own. The per-scene report matters for this reason.
- **Format:** every sequence is 1920×1080 at 30 frames per second, with labels
  on every frame, and 14,450 frames in all. Most settings files again name a
  different sequence than their folder; folder names are used, as before.
- **Lines:** one mask per scene, all clearly elongated (axis ratios 1.60 to
  2.02), so all four lines are the perpendicular kind, near the middle of the
  frame.
- **Exact sizes for the next steps:** the images are 10.3 GB, not the 9 GB
  estimated above. At 1.3 seconds per frame the detector needs about 5.3 hours.

Counts, lines and label hashes are in
[`experiments/svmot_extra_scenes_crossing_count_v1.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/svmot_extra_scenes_crossing_count_v1.json).
This count says the test is large enough to run. It says nothing about the
gate.

## Images and detector, recorded 2026-12-16. No rule changes.

With the owner's approval, the images of the 16 sequences were range-read from
the publisher archive on 2026-12-15: **14,450 images, 10.3 GB, every ZIP CRC
passed**. All were checked again against the receipt before the detector
started. It ran in nine sessions of about 30 minutes with 5-minute rests, from
22:49 to 03:57, and found **203,281 detections**. Every sequence is complete.

The SVMOT author had not answered the question about the labels when the
comparison ran.

## Result, 2026-12-16

Run once, with the owner's approval, under the rules above. Each variant ran
twice on each sequence, and both runs gave byte-identical output. Full numbers
are in [`experiments/svmot_extra_scenes_v1_result.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/svmot_extra_scenes_v1_result.json).

Correct / false / missed crossings, and ID switches:

| Sequence (reference) | Gate on | Gate off | Aspect-free gate |
|---|---|---|---|
| seq_02_evening (25) | 21 / 4 / 4, 210 | 23 / 2 / 2, 67 | 23 / 3 / 2, 86 |
| seq_03_evening (25) | 23 / 0 / 2, 154 | 23 / 0 / 2, 41 | 23 / 0 / 2, 44 |
| seq_05_morning (41) | 32 / 0 / 9, 169 | 36 / 0 / 5, 47 | 37 / 0 / 4, 60 |
| seq_06_morning (26) | 17 / 0 / 9, 137 | 25 / 0 / 1, 53 | 25 / 0 / 1, 65 |
| seq_07_morning (23) | 14 / 0 / 9, 70 | 22 / 0 / 1, 13 | 16 / 0 / 7, 23 |
| seq_08_morning (25) | 16 / 0 / 9, 126 | 24 / 0 / 1, 21 | 23 / 0 / 2, 40 |
| seq_09_morning (10) | 9 / 0 / 1, 30 | 10 / 0 / 0, 15 | 10 / 0 / 0, 19 |
| seq_10_morning (34) | 28 / 0 / 6, 195 | 34 / 0 / 0, 91 | 32 / 0 / 2, 107 |
| seq_11_morning (34) | 23 / 0 / 11, 154 | 33 / 0 / 1, 48 | 30 / 0 / 4, 60 |
| seq_12_morning (29) | 26 / 0 / 3, 101 | 27 / 0 / 2, 23 | 26 / 0 / 3, 40 |
| seq_14_evening (10) | 10 / 0 / 0, 62 | 10 / 0 / 0, 15 | 10 / 0 / 0, 18 |
| seq_15_evening (5) | 5 / 0 / 0, 44 | 5 / 0 / 0, 20 | 5 / 0 / 0, 27 |
| seq_16_evening (5) | 4 / 0 / 1, 31 | 5 / 0 / 0, 10 | 5 / 0 / 0, 12 |
| seq_18_evening (59) | 54 / 0 / 5, 227 | 56 / 0 / 3, 18 | 55 / 0 / 4, 43 |
| seq_19_evening (71) | 64 / 1 / 7, 247 | 71 / 0 / 0, 23 | 71 / 0 / 0, 42 |
| seq_21_evening (35) | 29 / 0 / 6, 263 | 34 / 0 / 1, 65 | 33 / 0 / 2, 95 |
| **Pooled (457)** | **375 / 5 / 82, 2,220** | **438 / 2 / 19, 570** | **424 / 3 / 33, 781** |

Change in total errors (false plus missed) against gate on:

| Scene (reference) | Gate off | Aspect-free gate |
|---|---|---|
| 1 (50) | −4 | −3 |
| 2 (222) | −46 | −34 |
| 3 (20) | −1 | −1 |
| 4 (165) | −15 | −13 |

- **Gate off versus gate on: supported, so the SVMOT result repeats.** Missed
  crossings fell from 82 to 19, false crossings from 5 to 2, and ID switches
  from 2,220 to 570. No sequence got worse.
- **No uneven scene:** none has more errors with the gate off.
- **Aspect-free gate versus gate on: supported.** Missed crossings fell from
  82 to 33, false crossings from 5 to 3, and ID switches from 2,220 to 781.
- **Preference:** gate off, with 21 pooled total errors against 36.
- **Sign test, deciding nothing:** gate off had fewer errors in 13 sequences
  and more in none (p = 0.0001), and the aspect-free gate 12 and none
  (p = 0.0002). Sequences from one scene are not independent, so these look
  stronger than they are.

**How to read it.** The first SVMOT result was not a property of its two
scenes. Most of the gain comes from one camera: scene 2 supplies 46 of the 66
errors removed. Scene 3 changed by a single error, so it says almost nothing
on its own. These scenes come from the same publisher, with the same kind of
view, labels and detector, so this is a repeat within one dataset, not a new
venue.

**What it does not change.** It is extra evidence only. The partner venue is
still missing, the default keeps the gate on, and turning traffic is still
untested. If the author answers that people did not check the labels, this
result is withdrawn as evidence.

## Author's answer on the labels, 2026-12-16

The author replied by email after the result above was published:

- The boxes were first made by a fine-tuned detector (CO-DETR) and the track
  IDs by a tracker (BoT-SORT).
- People then reviewed **every frame** for box accuracy, missing labels and
  consistent IDs, added what was missing and corrected the errors they found.
- Every visible vehicle inside the road mask is labelled in every frame,
  including stopped and parked ones.

So the withdrawal condition is **not met, and the result stands** as extra
evidence. No number or verdict changes. The answer describes the whole
dataset, so it also covers the [first SVMOT test](SVMOT_GATE_TEST_PROTOCOL.md).

**A limit that stays.** The labels started from a tracker, and a reviewer can
accept a small error that looks plausible. Any such leftover could favour one
variant over another, and its size and direction are unknown. This rests on the
author's statement; the annotation guidelines and the dataset paper are not
public yet.

## Correction, 2026-12-23

This protocol said that its 16 sequences were unopened, that no tracker
comparison had run on any training sequence, and that nothing had been counted
or tracked on the five sequences left out. The owner's local notes show
otherwise. On 2026-11-14:

- **`seq_14` and `seq_15`:** frames 151–270 of each, with labels, were opened
  and used in small gate comparisons.
- **`seq_01`, `seq_04`, `seq_17` and `seq_20`** (left out here) were also
  tracked and counted in small checks, some of which compared gates.

The [first SVMOT test](SVMOT_GATE_TEST_PROTOCOL.md#correction-2026-12-23) had
the same problem, and its correction explains how it happened.

**Does the result depend on the two sequences? No.** Both had zero missed
crossings with the gate on and with it off, so leaving them out changes no
count of misses:

| Sequences | Reference | Missed: on → off | False: on → off |
|---|---:|---:|---:|
| All 16, as published | 457 | 82 → 19 | 5 → 2 |
| The 14 never opened before | 442 | 82 → 19 | 5 → 2 |

This check was always extra evidence only, and stays so. Counts:
[`experiments/svmot_prior_use_v1_result.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/svmot_prior_use_v1_result.json).
