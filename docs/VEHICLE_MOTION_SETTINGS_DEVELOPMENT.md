# Vehicle motion settings: Phase 1 development record

**Rules frozen 2026-11-30, before the first development run.** This is step 3
of the [study plan](VEHICLE_MOTION_SETTINGS_STUDY_PLAN.md), started early with
the owner's go-ahead. Every number in it comes from data the project has
already used, so it can pick a candidate but cannot show that one works. It
changes no rule, verdict, default or published number.

## What was looked at before freezing

Only two things, neither of which involves a candidate or a label: how long
one replay takes (about 17 seconds for one RoundaboutHD camera) and how tall
the detected boxes are. Half of RoundaboutHD's boxes are under about 55 pixels
tall (it is 4K video) and half of SVMOT's under about 80. At those sizes the
default allowed position change is 2.5 to 4 pixels, so a floor between 1.5 and
4 pixels touches many real boxes. The proposed lists were kept as written.

## Data

- **RoundaboutHD**, all four cameras, all 9,000 frames each, the saved
  detections and the counting lines of the earlier
  [aspect-gate development](ASPECT_GATE_DEVELOPMENT.md) (361 reference
  crossings).
- **SVMOT**, the nine test sequences, the saved detections, lines, road masks
  and counting rules of its [frozen test](SVMOT_GATE_TEST_PROTOCOL.md) (99
  reference crossings). That test is finished, so its data now counts as used.
- **MOT17 val-half** (FRCNN public detections) for the pedestrian guard, and
  **DanceTrack** (12 saved sequences) for information only.
- **Not used:** GRAM-RTM and Urban1 (test use only), UA-DETRAC and any other
  unopened venue.

## Settings tried

| Candidate | Values tried |
|---|---|
| W/H box | none: BoT-SORT's own weights |
| Scaled ratio | reference ratio 0.3, 0.4, 0.5 |
| Pixel floor | 1.5, 2, 3, 4 pixels |
| Scaled ratio + pixel floor | one run, at the two values chosen above |

Gate on, gate off and the aspect-free gate run alongside as references. Each
setting replays every sequence twice; the two outputs must match exactly.

## How a value is chosen

For each candidate, the value with the fewest **pooled errors** (false plus
missed crossings over all 13 sequences) wins. Ties go to fewer false
crossings, then fewer SVMOT ID switches, then the value closest to the
default (larger reference ratio, smaller floor). The combination is not tuned
separately, so it cannot win by having more tries.

## Which candidate is carried forward

A candidate, at its chosen value, passes only if all four hold, each measured
against gate on:

1. **Pedestrian guard:** MOT17 mean HOTA falls by no more than 0.5.
2. **Recovery:** it gains at least **half** of the extra correct crossings
   that gate off gains.
3. **False crossings** rise by no more than 2, or 10% of gate off's gain,
   whichever is larger.
4. **SVMOT ID switches** rise by no more than 10%.

Of those that pass, the one with the fewest pooled errors is carried forward
(ties: fewer false crossings, fewer ID switches, then the simpler candidate:
pixel floor, scaled ratio, the combination, W/H box). **If none passes,
nothing is carried forward**, and the study's development stage ends with a
negative result: on this data, no principled pedestrian-to-vehicle fix keeps
half of what switching the gate off gains.

The references must reproduce the earlier records exactly (RoundaboutHD 226,
333 and 316 correct crossings; SVMOT 76, 95 and 95). If they do not, the run
stops and nothing is chosen.

Runner: `experiments/vehicle_motion_settings_dev.py`. Results stay
owner-local with the datasets; counts and hashes are copied here.

## Results, 2026-11-30

Run under the rules above, in one session of about 30 minutes plus a short
second one. Every setting gave byte-identical output on its two replays, and
the references reproduced the earlier records exactly. Pooled over the 13
sequences (460 reference crossings):

| Setting | Correct | False | Missed | Errors | SVMOT ID switches | MOT17 HOTA |
|---|---:|---:|---:|---:|---:|---:|
| Gate on (default) | 302 | 7 | 158 | 165 | 583 | 47.78 |
| Gate off | 428 | 11 | 32 | 43 | 244 | 47.97 |
| Aspect-free gate | 411 | 9 | 49 | 58 | 292 | 47.96 |
| W/H box | 430 | 10 | 30 | 40 | 290 | **46.76** |
| Scaled ratio 0.3 (chosen) | 411 | 8 | 49 | 57 | 294 | 47.74 |
| Scaled ratio 0.4 | 404 | 8 | 56 | 64 | 319 | |
| Scaled ratio 0.5 | 396 | 8 | 64 | 72 | 332 | |
| Pixel floor 1.5 / 2 / 3 / 4 (4 chosen) | 302 | 7 | 158 | 165 | 583 to 579 | 47.70 |
| Scaled ratio 0.3 + pixel floor 4 | 411 | 8 | 49 | 57 | 295 | 47.65 |

**Carried forward: scaled ratio, reference ratio 0.3.** It recovers 109 of
the 126 extra correct crossings that gate off gains (87%), with one more false
crossing than gate on and half its SVMOT ID switches.

- **W/H box** had the fewest errors of all, but **failed the pedestrian
  guard**: MOT17 HOTA fell by 1.0 point, and on DanceTrack (information only)
  from 35.3 to 23.8. It helps vehicles by loosening the filter in a way that
  hurts people.
- **Pixel floor** changed no crossing at any value. On this data the gate
  refuses vehicles for changing shape, not for moving too far, so a position
  floor has nothing to fix. (The small, fast vehicles seen on GRAM-RTM cannot
  be used for tuning.)
- **The combination** equals the scaled ratio alone except for one extra ID
  switch, so the scaled ratio wins the tie-break. The floor adds nothing.
- **Gate off still has fewer errors** (43 against 57), with three more false
  crossings. Phase 2 compares the two under the existing preference rule.
- 0.3 is the end of the frozen list, so a smaller value might do better on
  this data. The list is not extended: that would be tuning after seeing the
  results.
- On DanceTrack (information only), the scaled ratio raised HOTA from 35.3
  to 40.0. Dancers change shape quickly, so this fits the same explanation,
  but it is not part of any rule.

**One correction during the run.** The first decision step compared HOTA as
a fraction (0.4676) with a guard written in points (0.5), so the W/H box
passed by mistake. The guard was always meant in points, as in the
[aspect-gate record](ASPECT_GATE_DEVELOPMENT.md); the code now converts and a
test checks it. No rule or number changed. Only the decision step was rerun.

**What this does not show.** All of this data had been used before, so the
result is a hypothesis. The scaled ratio still has to pass a frozen test on
video no comparison has touched (step 4 of the plan).
