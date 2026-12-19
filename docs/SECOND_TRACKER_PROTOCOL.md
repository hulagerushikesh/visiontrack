# Second-tracker check — protocol

**Written 2026-12-19, before the second tracker has been run on any traffic
data.** The rules are frozen when this page is merged. A later change must be
a dated amendment written before the first run. After that run, no rule may
change.

**This repeats existing comparisons in another codebase. It is not a new
traffic test.** It reuses the four test sets whose results are known, so it
adds nothing to the tally of three supported and one not, and it cannot
support a default change. Its purpose is the paper's first limit, "one
tracker" ([L1](GATE_PAPER_OUTLINE.md#limits-the-paper-states-plainly)).

## The question

All gate results so far come from VisionTrack's own code. A reader can fairly
ask whether the loss comes from the motion gate itself or from something
particular to our implementation.

**In an independent implementation, does adding the same kind of motion gate
lose vehicle crossings in the same way?**

## The second tracker

**ByteTrack, the authors' official code** (`ifzhang/ByteTrack`, MIT licence,
commit `d1bf0191adff59bc8fcfeaa0b33d3d1642552a99`). It is the method VisionTrack
follows, written by other people, with its own Kalman filter. It is chosen
because its matching file already contains a Mahalanobis gate function,
`gate_cost_matrix`, that its tracker never calls. Adding the gate is therefore
one call to the authors' own function, not new code from us.

Only four files from `yolox/tracker/` are used: `byte_tracker.py`,
`basetrack.py`, `kalman_filter.py` and `matching.py`, with the MIT notice
kept. The only changes allowed, each listed in the runner:

1. Import paths, so the files load outside the YOLOX package.
2. The unused `cv2` import is removed.
3. The `cython_bbox` box-overlap function is replaced by a plain NumPy one,
   tested to give the same values on made-up boxes.
4. For the gate-on variant only, the gate call described below.

No other line changes. ByteTrack's settings are its published MOT17 defaults:
score limit 0.5, a new track at 0.6, low-score boxes from 0.1, first-match
limit 0.8, track buffer 30 frames scaled by the sequence's frame rate, and the
score fusion that the default (non-MOT20) setting applies. The demo script's
pedestrian filters (minimum box area and the upright-shape filter) are **not**
applied, because they belong to the demo, not the tracker.

## Variants

- **ByteTrack, gate off:** the official code as published.
- **ByteTrack, gate on:** the same code, with
  `matching.gate_cost_matrix(self.kalman_filter, dists, tracks, detections)`
  called on the cost matrix of the first association (high-score boxes) and of
  the association for unconfirmed tracks, after the score fusion. The
  low-score second stage is left ungated, as in VisionTrack. The gate uses
  ByteTrack's own filter and its four-value limit of 9.4877.

## Data

The four test sets and the saved detections from their frozen tests, each
checked against its recorded hash before any tracking:

| Test set | Sequences | Reference crossings | Detections |
|---|---|---|---|
| GRAM-RTM motorway | M-30, M-30-HD | 502 | Pinned YOLOX-X |
| GRAM-RTM Urban1 | 1 camera | 272 | Pinned YOLOX-X |
| SVMOT | the 25 sequences of both SVMOT runs | 556 | Pinned YOLOX-X |
| RoundaboutHD | c001, c003, c004 | 245 | The dataset's supplied boxes |

Counting lines, counters, reference crossings and matching are taken unchanged
from each test's own runner, and the reference totals must equal those
published. Data stays owner-local under each dataset's terms; only counts, ID
switches where measured, and hashes are published.

## Known before the run

VisionTrack's gaps (gate-on misses minus gate-off misses) on these detections:
GRAM-RTM 6, Urban1 57, SVMOT 82 and RoundaboutHD 47, **192 pooled** over 1,575
crossings.

## Checks before any result is read

1. Each detection and label file matches its recorded hash.
2. Each test set's reference crossings equal the published total.
3. ByteTrack's four files match their SHA-256 hashes at the pinned commit,
   apart from the listed changes, which the runner applies itself.
4. Each variant runs twice per sequence, and both runs give byte-identical
   output.

If any check fails, the run stops and nothing is scored.

## Reading, fixed now

The **gap** is ByteTrack gate-on missed crossings minus ByteTrack gate-off
missed crossings, pooled over all four test sets.

| Pooled gap | Reading |
|---|---|
| 96 or more (at least half of 192) | **Replicates.** The gate loses vehicles in an independent implementation too |
| 20 to 95 | **Partly replicates.** The gate costs crossings, but much less than in VisionTrack |
| −19 to 19 (within about a tenth of 192) | **Does not replicate.** The loss depends on VisionTrack's implementation |
| −20 or less | **Reverses.** In ByteTrack the gate helps |

The cut-offs are judgement calls, made before any result.

**Reported alongside, deciding nothing:** the gap per test set and whether its
sign matches VisionTrack's, false crossings, ID switches where the original
test measured them, and ByteTrack gate-off against VisionTrack gate-off.

## What a result allows

- It is added to the [paper draft](https://github.com/hulagerushikesh/visiontrack/blob/main/paper/visiontrack-gate.tex)
  and outline limit L1, whichever way it falls.
- It does not change the default, the partner-venue rule, the proposal's
  decision table or any published number.
- **One-way caution.** If the result does not replicate or reverses, the
  paper must say so in its abstract, and the
  [default-change proposal](DEFAULT_CHANGE_PROPOSAL.md) must name it before
  any default change.

## Limits, known in advance

- **Same data, same detections.** It tests a second implementation, not new
  scenes or a new detector. All four test sets have been seen before.
- **Same family.** ByteTrack and VisionTrack share one design. A tracker of a
  different design (for example OC-SORT, which has no such gate) would test a
  broader question and is not part of this check.
- **The gate placement is ours.** The authors wrote the gate function but did
  not say where to call it. We follow VisionTrack's placement so the two match.
- No turning traffic, as before.

## Order of work and compute

1. Merge this page.
2. With the owner's approval, download the four ByteTrack files (about
   30 KB) from the pinned commit and install the `lap` package (BSD-2-Clause)
   from PyPI. Write the runner and test it on made-up data only. Merge it
   before it reads real data.
3. Run once, with the owner's approval, then publish the result here.

**Amendment and runner, 2026-12-19, before any run.** The owner approved the
downloads, and the four files match their pinned hashes. Writing the runner
showed five details the rules above did not cover. None changes a reading:

1. `byte_tracker.py` also imports PyTorch without using it. Like the unused
   `cv2` import, those two lines are removed, because PyTorch is not
   installed here.
2. The files use `np.float`, which current NumPy removed. The old aliases are
   restored before loading, as the earlier SVMOT runner already does for
   TrackEval. No line of ByteTrack changes.
3. RoundaboutHD's detection files have no recorded hash. Its check 1 is
   instead that VisionTrack, run on the same files, reproduces the gate-on and
   gate-off output hashes recorded by the frozen RoundaboutHD test.
4. Reference totals are compared after tracking but before any result is
   written or read.
5. The earlier runners also run the aspect-free variant. Here it is replaced
   by an empty placeholder so those runners work unchanged, and it is not
   reported.

The runner is
[`experiments/second_tracker.py`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/second_tracker.py),
tested on made-up data only. It has not read real data.

No detector, image or paid service is needed. The run replays saved
detections only and is expected to take under 30 minutes on the laptop, one
job at a time, with memory well under 4 GB.

## Result, 2026-12-19

Run once, with the owner's approval, under the rules and amendment above. All
checks passed: every detection hash matched, VisionTrack reproduced the
recorded RoundaboutHD outputs, the reference totals were 502, 272, 556 and 245,
and both runs of each variant gave byte-identical output. It took 7 minutes 26
seconds and about 440 MB of memory. Full numbers are in
[`experiments/second_tracker_v1_result.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/second_tracker_v1_result.json).

Missed crossings in the official ByteTrack code, gate on → gate off, with
VisionTrack's gap for comparison:

| Test set (reference) | ByteTrack gate on → off | Gap | VisionTrack gap |
|---|---|---|---|
| GRAM-RTM motorway (502) | 11 → 7 | 4 | 6 |
| GRAM-RTM Urban1 (272) | 138 → 67 | 71 | 57 |
| SVMOT, 25 sequences (556) | 91 → 14 | 77 | 82 |
| RoundaboutHD (245) | 32 → 4 | 28 | 47 |
| **Pooled (1,575)** | **272 → 92** | **180** | **192** |

**Reading: replicates.** The pooled gap is **180**, against a cut-off of 96.
In the authors' own code, adding their own motion-gate function cost almost as
many crossings as in VisionTrack.

- **Same direction on all four test sets.** The gap is smaller on RoundaboutHD
  and the motorway, larger on Urban1.
- **False crossings** went 1 → 2, 8 → 13, 9 → 6 and 4 → 5, gate on → off.
- **ID switches** with the gate on against off: 1,187 → 156 on Urban1 and
  3,651 → 308 on SVMOT.
- **ByteTrack as published misses fewer crossings than VisionTrack with its
  gate off** on every test set (7 against 24, 67 against 112, 14 against 23,
  4 against 22). Why was not measured; the two trackers differ in their
  filters and matching details. This decides nothing here.

**What it does not show.** It is the same tracker family, on the same data and
detections, with the gate placed where VisionTrack places it. It says nothing
about junctions or other tracker designs. The tally stays at three supported
and one not, and the default keeps the gate on.
