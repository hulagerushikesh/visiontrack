# Study plan: counts with honest error ranges

**Plan written 2026-11-30. Part A's rules frozen 2026-11-30 in the
[Part A protocol](COUNT_RELIABILITY_PART_A_PROTOCOL.md); Part A run
2026-12-01, [result](COUNT_RELIABILITY_PART_A_RESULT.md): HOTA and MOTA not a
stand-in for count quality, IDF1 mixed. Part B's rules frozen 2026-12-01 in
the [Part B protocol](COUNT_RELIABILITY_PART_B_PROTOCOL.md); stages 1 and 2 run
2026-12-01, [result](COUNT_RELIABILITY_PART_B_RESULT.md): ranges held across
the calibration cameras and broke on the GRAM-RTM check sites. A second fit
including GRAM-RTM, added by amendment after its authors agreed, was
[computed and sealed](COUNT_RELIABILITY_PART_B_RESULT.md#fit-b-ranges-sealed-before-stage-3-added-2026-12-01)
the same day. Stage 3 not run.** This is Direction 2 of
the 2026-11-30 research landscape review, after the
[vehicle motion-settings study](VEHICLE_MOTION_SETTINGS_STUDY_PLAN.md). It
changes no rule, verdict, default or published number. Each part becomes a
frozen protocol only when the order of work below says so, before any
held-out data is opened.

## The question

A traffic counter reports "312 vehicles". The people who use it want "312,
give or take 9", and they want the "give or take" to be right about as often
as it promises. VisionTrack already scores every crossing as correct, false or
missed against human labels. This study asks two things:

1. **Do standard tracking scores tell you how good the counts are?** Across
   tracker settings and cameras, does a higher tracking score (HOTA, IDF1,
   MOTA) go with fewer counting errors, or can a setting score better and
   count worse?
2. **Can a count carry a range that holds on a camera it has never seen?** A
   range is fitted on some cameras' errors and checked on others. A promised
   90% range should contain the true count about 90% of the time on the new
   cameras.

## Why it is worth doing

- The literature review found count ranges only for an acoustic vehicle
  counter. Video counters report a single number or an average error.
- One recent paper (ByteTraX) compared tracking scores with counting accuracy
  but computed no correlation. No study across trackers was found.
- The project's own results already hint at a gap: in the vehicle study's
  development run, the setting with the fewest counting errors was not the one
  with the best pedestrian tracking score.
- It turns the deferred counting paper's single numbers into numbers with
  error bars, which is what a reviewer or a city engineer would ask for.

## Two parts

**Part A: tracking scores against counting errors.**

- **Settings:** the tracker settings already built and tested: gate on, gate
  off, the aspect-free gate and the four vehicle motion-settings candidates,
  plus the library's presets. No new tracker is written for this part.
- **Cameras:** every finished venue whose terms allow it (RoundaboutHD, SVMOT,
  GRAM-RTM's M-30 sequences and Urban1). Their tracker outputs are replayed
  from saved detections. Nothing here is tuned, so test-only terms are not
  affected.
- **Measure:** for each camera, the rank correlation between each tracking
  score and the number of counting errors (false plus missed) across
  settings.
- **Draft prediction, to be frozen:** a correlation of 0.7 or more on most
  cameras means tracking scores are a usable stand-in for count quality; 0.3
  or less means they are not and should not be used to pick a counter. The
  thresholds are fixed before the first run; the direction is not guessed.

**Part B: count ranges that hold on new cameras.**

- **Unit:** a fixed time window on one counting line (for example one minute),
  with its reference count from the labels and its tracker count.
- **Methods, both fixed in advance:** a split-conformal range (fit the spread
  of window errors on calibration cameras, then use its 90th percentile) and a
  block bootstrap (resample whole windows to keep neighbouring minutes
  together). Each gives a 90% range per window.
- **Calibration cameras:** RoundaboutHD and SVMOT. GRAM-RTM's authors allowed
  test use only. Fitting an error spread is not tuning the tracker, but it is
  still fitting, so GRAM-RTM is used for calibration only if its authors agree
  in writing. Until then it serves only to check ranges. *2026-12-01:* the
  authors agreed in writing ([record](GRAM_RTM_INTAKE.md#terms-as-the-kits-readme-states-them)).
  Any fit that includes GRAM-RTM comes only through a dated amendment to the
  Part B protocol, written before it runs, as a separate labelled fit; the
  frozen stages and their results stay as they are.
- **Held-out cameras:** the partner venue (UA-DETRAC or the
  [backup](PARTNER_VENUE_BACKUP_RULE.md)), and only after its own gate test
  and the vehicle study's confirmation have run, under a protocol frozen
  before its files are opened. With dozens of sequences, it is the only venue
  with enough separate cameras for a real coverage check.
- **Draft prediction, to be frozen:** pooled coverage on held-out windows
  between 85% and 95%, and no camera site below 75%. A range that holds
  overall but fails on one kind of camera is reported as that, not averaged
  away.

## The weak point, stated up front

Calibration has few independent cameras: four at RoundaboutHD and two scenes
at SVMOT. Windows from the same camera are not independent, so a range can
look well calibrated inside one camera and still fail on the next. That is
exactly what the held-out check is for. **If coverage breaks across camera
types, that failure is the result**, and it is still worth publishing: it
tells practitioners that a count range fitted on one site cannot be trusted
on another.

## Compute and data handling

- Replays of saved detections and saved tracker outputs only: no detector
  runs and no downloads in Part A or in Part B's calibration. Minutes per
  camera, well under 1 GB of memory, one job at a time.
- Datasets stay owner-local; only code, counts, ranges and hashes are
  published.
- Every replay is repeated and must give byte-identical output.

## Where it could be published

The CVPR AI City workshop if framed around counting, or TMLR, possibly
combined with the vehicle motion-settings result. It also gives the deferred
counting paper a stronger second half. The decision to write it up is the
owner's.

## Order of work

1. Ask GRAM-RTM's authors whether fitting a count-error spread on their
   sequences is allowed test use. Draft ready for the owner; the owner sends
   it.
2. Write and freeze Part A's protocol: settings, cameras, scores, the
   correlation measure and its thresholds. No run before it is merged.
   **Done 2026-11-30:** [Part A protocol](COUNT_RELIABILITY_PART_A_PROTOCOL.md).
3. Run Part A and write its record.
   **Done 2026-12-01:** [Part A result](COUNT_RELIABILITY_PART_A_RESULT.md).
4. Write and freeze Part B's protocol: window length, the two methods,
   calibration and checking cameras (depending on step 1's answer) and the
   coverage thresholds, before the held-out venue is opened.
   **Done 2026-12-01:** [Part B protocol](COUNT_RELIABILITY_PART_B_PROTOCOL.md).
   GRAM-RTM is check-only; a written yes from its authors would allow a
   separate, labelled fit by amendment.
5. Run Part B's calibration on the used venues, then its held-out check when
   the partner venue's earlier tests are done.
   **Stages 1 and 2 done 2026-12-01:** [Part B result](COUNT_RELIABILITY_PART_B_RESULT.md).

## Owner decisions

- Approve starting Part A (planned for January, after the vehicle study).
- Send the GRAM-RTM question.
- Approve the held-out check when the partner venue is ready.
- Decide whether to write up the result.
