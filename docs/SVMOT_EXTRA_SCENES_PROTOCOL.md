# SVMOT extra-scenes check — frozen protocol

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
