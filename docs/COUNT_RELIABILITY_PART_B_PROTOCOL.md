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
  ([record](GRAM_RTM_INTAKE.md#terms-as-the-kits-readme-states-them)). The
  [amendment of 2026-12-01](#amendment-2026-12-01-a-second-labelled-fit-that-includes-gram-rtm)
  adds a separate fit; nothing above changes.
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

## Amendment 2026-12-01: a second, labelled fit that includes GRAM-RTM

**Written 2026-12-01, after stages 1 and 2 ran and before any range has been
fitted on GRAM-RTM.** The GRAM-RTM authors agreed in writing on 2026-12-01
that the spread of count errors on their sequences may be used to help set
ranges for other cameras. This amendment adds one separate fit. Every rule
above, both stages already run, their verdicts and the published result stay
exactly as they are.

### Why it is worth adding

Stage 2 found that a range fitted on six cameras with few errors broke on
Urban1, where the counter misses far more. The open question is whether a fit
that already contains a hard camera carries over to new cameras better. That
can only be judged on cameras outside the fit, so this fit is judged at stage
3 only.

### The two fits, named

- **Fit A, "calibration cameras":** the six calibration sites, exactly as
  frozen above. It stays the fit that decides the study plan's main claim at
  stage 3.
- **Fit B, "with GRAM-RTM":** the six calibration sites plus GRAM-RTM M-30,
  M-30-HD and Urban1, nine sites in all. Its result is always reported as
  Fit B, next to Fit A, and never replaces it.

Fit B uses the same tracker setting, counting rules, ten-second windows,
window error, both methods (split conformal and block bootstrap, seed
20261201, 2,000 draws, blocks of three windows), and the same decision
thresholds. Windows are pooled with no weighting, so Urban1's 78 windows count
as 78 of Fit B's 397.

### What is computed now, and what waits

1. **Fit B's ranges are computed now** from the window errors already saved
   by stages 1 and 2. No new replay, detector run or download. They are
   recorded with the date and published before the partner venue's files are
   opened, so they cannot be adjusted to that venue.
2. **A leave-one-site-out check across the nine sites** is reported with them,
   using the same thresholds. It uses only cameras already used, so it is a
   development check: **it decides nothing** and cannot rescue or sink Fit B.
3. **Fit B is judged only at stage 3**, on the partner venue, with the same
   thresholds, and gets its own verdict per method.

### Reading, fixed now

- Fit A's stage 3 verdict decides the main claim, as frozen above.
- **Fit B helps** only if, at stage 3, Fit B holds by a method for which Fit A
  breaks. **Fit B is no better** if both get the same verdict by a method.
  **Fit B hurts** if Fit A holds and Fit B breaks or is too wide by a method.
  Each method is read on its own.
- Expected before any fit: Fit B's ranges will be wider than Fit A's, because
  Urban1's errors are larger. A wider range covers more but says less. If Fit
  B is "too wide" at stage 3, that is reported as such, not as a success.

### Known weak point

Errors are whole numbers. The block bootstrap's averaged percentiles may again
land just inside a whole number, as stage 1 and 2 found. That property of the
frozen method is kept, not fixed, so both fits are judged by the same method.

### Runner

The Part B runner gains a step that fits ranges on a named list of sites from
the saved window errors, tested on small made-up data first. It runs after
this amendment is merged.
