# Count reliability, Part B: result of stages 1 and 2

**Run 2026-12-01 under the [frozen Part B protocol](COUNT_RELIABILITY_PART_B_PROTOCOL.md),
unchanged.** This covers stages 1 (leave one calibration site out) and 2 (the
three GRAM-RTM check sites). Stage 3, on the held-out partner venue, decides
the study plan's main claim and has not run. It changes no rule, verdict,
default or published number. Every site's window counts, ranges and output
hashes are in
[`experiments/count_reliability_part_b_v1_result.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/count_reliability_part_b_v1_result.json).

## Verdicts

| Stage | Method | Pooled coverage | Sites below 75% | Verdict |
|---|---|---|---|---|
| 1. Leave one site out (6 sites, 263 windows) | split conformal | 93.9% | none | **holds** |
| 1. Leave one site out | block bootstrap | 89.0% | none | **holds** |
| 2. Check sites (3 sites, 134 windows) | split conformal | 77.6% | Urban1 | **breaks** |
| 2. Check sites | block bootstrap | 46.3% | all three | **breaks** |

Among the calibration cameras, a 90% range fitted on five held on the sixth.
On the three test-only GRAM-RTM cameras it did not. The conformal range held
on both highway sequences (92% and 97%) but covered only 65% of Urban1's
windows. The bootstrap range broke on all three.

## Checks

- **Part A reproduced exactly:** every site's gate-off output hashes and its
  total reference and tracker crossings.
- **All nine sites present**, every replay run twice with byte-identical output.

## Window errors (tracker count minus reference count, per ten seconds)

| Site | Windows | Labelled crossings in windows | Mean error | Largest error, either way | Windows with no error |
|---|---|---|---|---|---|
| RoundaboutHD c001 | 60 | 123 | −0.05 | 1 | 55 |
| RoundaboutHD c002 | 60 | 116 | −0.05 | 2 | 54 |
| RoundaboutHD c003 | 60 | 28 | +0.03 | 3 | 58 |
| RoundaboutHD c004 | 60 | 94 | −0.25 | 2 | 46 |
| SVMOT scene 05 | 13 | 32 | −0.08 | 1 | 12 |
| SVMOT scene 06 | 10 | 48 | −0.10 | 1 | 9 |
| GRAM-RTM M-30 | 25 | 266 | −0.44 | 2 | 14 |
| GRAM-RTM M-30-HD | 31 | 234 | −0.39 | 2 | 18 |
| Urban1 | 78 | 272 | −1.27 | 8 | 30 |

The counter mostly under-counts, and much more on Urban1, as Part A's totals
already showed.

## Ranges

- **Split conformal:** ±1 vehicle per ten seconds when fitted on all six
  calibration sites. With RoundaboutHD c004 left out, the other five had so
  few errors that the fitted range was ±0, and c004 still reached 76.7%,
  just above the floor.
- **Block bootstrap:** from −0.99 to 0 when fitted on all six. Errors are
  whole numbers, so this range admitted only windows with no error at all. The
  averaged percentile lands just inside −1, which made this method in effect
  a test of "was the count exactly right". That is a property of the frozen
  method on whole-number errors, found in this run and recorded here; the
  rule is not changed after the fact.

## What this allows

- A ten-second range fitted on these six fixed cameras **carried over between
  them**, under both methods.
- It **did not carry over to a harder camera.** Urban1, where the counter
  misses far more, needed a wider range than the calibration cameras could
  supply. This is the failure the study plan said would be worth publishing:
  a range fitted on one kind of site cannot be trusted on another.
- On the evidence so far, split conformal is the more robust of the two
  methods. Stage 3 still decides the main claim.

## Limits

Six calibration sites from two venues, most windows with no error, and
ten-second windows forced by SVMOT's short sequences. Coverage moves in steps
of one window. GRAM-RTM was only checked, never fitted on.

## Compute

Nine replays of saved detections, no detector runs and no downloads, four
sessions with 5-minute rests, one job at a time, peak memory about 395 MB.

## Fit B ranges, sealed before stage 3 (added 2026-12-01)

Computed under the
[amendment of 2026-12-01](COUNT_RELIABILITY_PART_B_PROTOCOL.md#amendment-2026-12-01-a-second-labelled-fit-that-includes-gram-rtm),
after the GRAM-RTM authors agreed in writing, from the window errors already
saved above. No replay, detector run or download; run twice with
byte-identical output, about 6 seconds, under 50 MB. Fit A was refitted from
the same windows and matched the published bands exactly. Numbers are in
[`experiments/count_reliability_part_b_fit_b_v1_result.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/count_reliability_part_b_fit_b_v1_result.json).

Window error is the tracker's count minus the true count, per ten seconds.

| Method | Fit A (6 calibration sites, 263 windows) | Fit B (with GRAM-RTM, 9 sites, 397 windows) |
|---|---|---|
| Split conformal | −1 to +1 | **−1 to +1** (unchanged) |
| Block bootstrap | −0.99 to 0 | **−2.09 to +0.002** |

- **Conformal: adding GRAM-RTM did not change the range.** Urban1's large
  errors are 78 of 397 windows, too few to move the 90th percentile of the
  absolute errors past 1. At stage 3, Fit B's conformal verdict will
  therefore equal Fit A's, which the amendment's reading calls "no better".
- **Bootstrap: the range widened on the under-count side only.** A window now
  counts as covered when the tracker is right or under-counts by one or two;
  any over-count is still outside. This matches the counter's tendency to
  miss vehicles rather than invent them.
- These are predictions sealed before the partner venue is opened. They
  decide nothing yet.

**Nine-site leave-one-out, development only (decides nothing).** Both methods
break, for one reason: with Urban1 left out, the other eight sites give
±1 (conformal) or −1 to 0 (bootstrap), and Urban1 is covered only 65% and
62% of the time. Every other site stays at 92% or above. Pooled coverage is
91.7% (conformal) and 91.2% (bootstrap). Including one hard camera in a fit
does not, on its own, make the range work for the next hard camera.
