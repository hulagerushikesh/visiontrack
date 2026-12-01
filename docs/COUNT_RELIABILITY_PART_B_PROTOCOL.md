# Count reliability, Part B: count ranges that hold on new cameras — frozen protocol

**Frozen 2026-12-01, before any Part B window count is computed.** This is
step 4 of the [count-reliability study plan](COUNT_RELIABILITY_STUDY_PLAN.md).
It fixes the tracker setting, the windows, the two range methods, which
cameras fit and which check, and the coverage thresholds. Any later change
must be a dated amendment written before the first run. After that run, no
rule may change. It changes no rule, verdict, default or published number.

## The question

A counter reports a count for a stretch of video. Can it also report a range,
"give or take", that contains the true count about 90% of the time on a
camera whose errors were never used to set the range?

## What is already known, stated before the run

[Part A](COUNT_RELIABILITY_PART_A_RESULT.md) published each camera's total
correct, false and missed crossings for every setting, including the one used
here. So the total error of each camera is already known. What is not yet
computed is how errors spread over short stretches of time, which is what a
range has to describe. The thresholds below were chosen in the study plan on
2026-11-30, before Part A ran, and are not changed here.

## Fixed choices

- **Tracker setting:** gate off, the library's traffic preset. It was the
  traffic preset before this study began, so it is not chosen from Part A's
  results. One setting only, so there is one answer.
- **Counting rule:** each venue's own, unchanged, exactly as in Part A:
  RoundaboutHD's lines, SVMOT's road-mask line with the cancel-reversals
  counter, GRAM-RTM's half-height line with the same counter, and Urban1's two
  lines pooled.
- **Window:** ten seconds of video, back to back from the first frame (150
  frames at RoundaboutHD's 15 frames per second, 300 frames elsewhere). A
  partial last window is dropped. Urban1 states no frame rate, so it is
  treated as 30, as in its test. A crossing belongs to the window of the
  frame it happens in. Ten seconds is short for real traffic counting; it is
  forced by SVMOT's 29- to 40-second sequences, and the method does not depend
  on the length.
- **Window error:** the tracker's count minus the reference count, signed.
  Counts, not matched crossings: a range is about the number reported.

## The two methods

Both promise 90%.

1. **Split conformal.** Take the absolute window errors of the fitting
   cameras, sort them, and use the ⌈(n+1)×0.9⌉-th smallest as the half-width
   *q*. The range for a new window is the tracker's count ± *q*.
2. **Block bootstrap.** Group each fitting sequence's windows into blocks of
   three in a row (30 seconds), so neighbouring windows stay together. Draw
   blocks with replacement until there are as many windows as the fit has,
   2,000 times, with seed 20261201. Each draw gives the 5th and 95th
   percentiles of the signed errors. Their averages, *L* and *H*, give the
   range from count − *H* to count − *L*. This one can be lopsided if the
   tracker tends to over- or under-count.

A window is **covered** when its true count lies inside its range.

## Which cameras fit and which check

Sites are the same camera units as Part A.

| Stage | Fitted on | Checked on |
|---|---|---|
| 1. Leave one site out | five of the six calibration sites | the sixth, in turn: RoundaboutHD c001–c004, SVMOT scene 05 and scene 06 |
| 2. Check sites | all six calibration sites | GRAM-RTM M-30, M-30-HD and Urban1, each its own site |
| 3. Held-out venue | all six calibration sites | the partner venue (UA-DETRAC, or the [backup](PARTNER_VENUE_BACKUP_RULE.md)) |

- **GRAM-RTM is never fitted on.** Its authors allowed test use only.
  Checking a range on it fits nothing. If they agree in writing that fitting
  an error spread is allowed, a dated amendment may add a separate, labelled
  fit that includes GRAM-RTM; the stages above stay exactly as they are.
  *Note 2026-12-01:* the authors agreed in writing on 2026-12-01
  ([record](GRAM_RTM_INTAKE.md#terms-as-the-kits-readme-states-them)). No
  amendment has been written yet, so nothing above changes.
- **Stage 3 waits** until the partner venue's own gate test and the vehicle
  study's confirmation have run, and needs the owner's approval. Its sites are
  the venue's camera locations if the dataset records them at intake, and
  otherwise its sequences. The setting, windows, methods and thresholds are
  the ones frozen here. The partner venue states 25 frames per second, so a
  window is 250 frames there.

## Decision, per stage and per method

- **Holds:** pooled coverage between **85% and 95%**, and no site with at
  least 10 windows below **75%**.
- **Too wide:** pooled coverage above 95%, and no site below 75%. The range is
  safe but wider than it promises.
- **Breaks:** pooled coverage below 85%, or any site with at least 10 windows
  below 75%.

Sites with fewer than 10 windows are reported but not held to the 75% floor.
Each stage and each method gets its own verdict. **The study plan's main
claim, that a range holds on new cameras, is decided by stage 3.** Stages 1
and 2 are reported now as what they are: a check across the calibration
cameras, and a check on three test-only cameras of a different kind. A range
that holds overall but breaks on one site is reported as breaking, not
averaged away.

**Reported alongside, deciding nothing:** every site's window count, mean
signed error, mean absolute error, largest error, and each fitted range.

## Checks before anything is decided

- Every replay runs twice and must give byte-identical output.
- **Part A must be reproduced:** each site's gate-off output hashes, and its
  total reference and tracker crossings, must equal the published
  [Part A record](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/count_reliability_part_a_v1_result.json),
  or the decision step stops and reports what differed.
- All nine sites must be present.

## The weak points, stated up front

- Six calibration sites from two venues. A range that holds across them may
  still break on a different kind of camera; that is what stages 2 and 3 are
  for.
- Urban1's total error under gate off is already known to be large (Part A:
  125 errors against 272 labelled crossings). A range fitted on cameras with
  small errors is likely to break there. If it does, that is a result: a range
  does not carry over from easy cameras to a hard one.
- Ten-second windows hold few vehicles, so errors are small whole numbers and
  coverage moves in steps.

## Runner and compute

`experiments/count_reliability_part_b.py`, tested on small made-up data only.
Replays of saved detections only: no detector runs and no downloads. Nine
replays in all, one site in memory at a time, one job at a time, sessions of
at most 40 minutes with the runner's time limit, resuming where the last
session stopped. The datasets stay owner-local; only counts, ranges and hashes
are published.
