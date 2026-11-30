# Count reliability, Part A: tracking scores against counting errors — frozen protocol

**Frozen 2026-11-30, before the first Part A run.** This is step 2 of the
[count-reliability study plan](COUNT_RELIABILITY_STUDY_PLAN.md). It fixes the
settings, cameras, scores, the measure and its thresholds before any of them
is computed. Any later change must be a dated amendment written before the
first run. After that run, no rule may change. It changes no rule, verdict,
default or published number.

## The question

When one tracker setting gets a better tracking score than another on a
camera, does it also make fewer counting errors there? If yes, the standard
scores can be used to pick a vehicle counter. If not, a counter has to be
judged on its counts.

No direction is predicted. The project's earlier results point both ways, so
the thresholds below decide the answer, not an expectation.

## Settings: ten, fixed

All replay saved detections with the library's default values except where
named. None is new and none is tuned here.

1. Gate on (the library default, also the ByteTrack preset)
2. Gate off (the traffic preset)
3. Aspect-free gate
4. W/H box
5. Scaled ratio, reference ratio 0.3
6. Scaled ratio, reference ratio 0.4
7. Scaled ratio, reference ratio 0.5
8. SORT preset
9. ByteTrack with GIoU preset
10. OC-SORT preset

Left out, and why: the four pixel floors and the floor-plus-ratio combination
gave the same crossings as gate on or the scaled ratio in development, so they
would add near-copies that inflate agreement; the DeepSORT and
ByteTrack-with-re-ID presets need appearance features the saved detections do
not have, so they would equal SORT and ByteTrack.

## Cameras: nine units

| Venue | Units | Counting rule (the venue's own, unchanged) |
|---|---|---|
| RoundaboutHD | c001, c002, c003, c004 | the lines and matching of the [vehicle development record](VEHICLE_MOTION_SETTINGS_DEVELOPMENT.md) |
| SVMOT | scene 05 (4 sequences), scene 06 (5 sequences) | its [frozen test](SVMOT_GATE_TEST_PROTOCOL.md): road-mask line, cancel-reversals counter |
| GRAM-RTM | M-30, M-30-HD | its [frozen test](GRAM_RTM_TEST_PROTOCOL.md): half-height line, cancel-reversals counter |
| GRAM-RTM | Urban1 | its [frozen test](GRAM_RTM_URBAN1_TEST_PROTOCOL.md): both lines pooled, label offset +1 |

SVMOT's sequences are grouped by the publisher's own scene map (recorded in
the [intake](SVMOT_INTAKE.md)), because sequences from one scene share a
camera. GRAM-RTM and Urban1 were allowed for test use only. This part fits
nothing and changes no tracker, so it stays within that use.

## What is measured

For every unit and setting:

- **Counting errors:** false plus missed crossings under the venue's counting
  rule, matched to the labelled crossings exactly as in that venue's test.
- **Tracking scores:** HOTA, IDF1 and MOTA from the project's own evaluator
  (checked against TrackEval earlier), at IoU 0.5 where a threshold applies.
  Boxes whose centre lies where the venue does not count (outside SVMOT's road
  mask, inside GRAM-RTM's and Urban1's excluded areas) are dropped from both
  the labels and the tracker output first. RoundaboutHD has no such area. A
  unit with several sequences is scored over all of them together, with
  identities kept apart.

**Agreement** on a unit is minus the rank correlation (Spearman, with tied
values sharing a rank) between a score and the counting errors across the ten
settings. An agreement of +1 means a higher score always went with fewer
errors; 0 means no relation; −1 means the opposite. If the errors or the score
are the same for all ten settings, the unit has no agreement for that score
and is left out of the count below.

## Decision, per score

- **Usable stand-in:** agreement of **0.7 or more** on more than half of the
  units that have one.
- **Not a stand-in:** agreement of **0.3 or less** on more than half of them.
- **Mixed:** neither.
- **Inconclusive:** fewer than **6** of the 9 units have an agreement.

Each of HOTA, IDF1 and MOTA gets its own verdict.

**Reported alongside, deciding nothing:**

- The median agreement over units for each score.
- A **pick check:** on each unit, the counting errors of the setting with the
  best score, against the fewest errors any setting made (ties in score go to
  the setting listed first above). The extra errors are summed over units.
  This shows what choosing a counter by its tracking score would have cost.
- Every unit's full table: counts, scores and output hashes.

## Checks before anything is decided

- Every replay runs twice and must give byte-identical output.
- **Earlier records must be reproduced exactly**, or the decision step stops
  and reports what differed:
  - RoundaboutHD and SVMOT pooled correct, false and missed crossings for the
    seven settings run in development equal the development record's table;
  - gate on, gate off and the aspect-free gate give the SVMOT and GRAM-RTM
    tests' saved output hashes and counts, and Urban1's recorded counts.
- All 90 unit-setting pairs must be present.

## What a result allows

- **Usable stand-in:** tracking scores can be used to compare vehicle counters
  on fixed cameras like these, with the pick check showing the cost.
- **Not a stand-in:** papers and users should not pick a counter by its
  tracking score; counts must be checked directly. This would be the more
  surprising and more useful result.
- **Mixed or inconclusive:** reported as such, with the per-camera table.

Nine units from four venues is a small sample, and four of them come from one
roundabout. The result describes these cameras and these ten settings; it is
not a general law. Part B, and the held-out partner venue, are where a claim
about new cameras is tested.

## Runner and compute

`experiments/count_reliability_part_a.py`, tested on small made-up data only.
Replays of saved detections only: no detector runs and no downloads. One unit
is held in memory at a time, one job at a time, sessions of at most 40 minutes
with the runner's time limit, resuming where the last session stopped. The
datasets stay owner-local; only counts, scores and hashes are published.
