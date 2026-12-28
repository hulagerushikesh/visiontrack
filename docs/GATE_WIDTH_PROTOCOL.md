# Is it the gate, or only its limit? — frozen protocol

**Frozen 2026-12-25, before any new limit has run on any data.** This is study S5
of the [paper sprint](PAPER_SPRINT_2027_01.md#s5-gate-width-should-do), approved by
the owner on 2026-12-23. Any change must be a dated amendment written before the
first `run` step. After that step, no rule may change.

> **This describes a pattern. It does not test a new claim.** All of this data has
> been used before, and the results at both ends are published. Only the middle is
> unknown.

## The question

The motion gate refuses a pairing when its distance passes 9.4877. Switching the
gate off brings back most of the vehicle crossings it costs. A reviewer will ask
the obvious thing: **why not simply raise the number?**

## The five settings

Everything except the limit is the library default.

| Limit | Where it comes from | Sudden shape change it allows |
|---|---|---:|
| 9.4877 | today's default: 95% of a chi-square with four parts | 0.32 |
| 13.28 | the 99% value | 0.38 |
| 18.47 | the 99.9% value | 0.45 |
| 50 | the value [Liu et al.](VEHICLE_GATE_LITERATURE_CHECK.md#update-2026-12-20) used for vehicles | 0.74 |
| No gate | the gate switched off | any |

The last column is √limit × 0.105, from the
[study of the gate's limits](GATE_LIMITS_PREDICTION.md#what-the-gate-allows). It is
the jump in width-to-height ratio that a settled track accepts when nothing else
changes. A car's ratio is about 1.5.

**No other limit runs,** before or after the result. The limits were fixed in the
sprint plan on 2026-12-23.

**Our 50 copies only the number.** Liu et al. also added a fixed term to the
filter's uncertainty, which widens the gate further. So this is not a test of their
system.

## Data

| Set | Cameras or sequences | Reference crossings | Gate off gains |
|---|---:|---:|---:|
| RoundaboutHD c001, c003, c004 | 3 | 245 | 47 |
| SVMOT test | 9 | 99 | 19 |
| SVMOT extra scenes | 16 | 457 | 63 |
| **Together** | **28** | **801** | **129** |

RoundaboutHD c002 also runs, with its 116 labelled crossings and a gain of 60. It
is **development data** and is shown apart, never in the totals.

GRAM-RTM and Urban1 **stay out**. Their authors agreed to testing, not tuning, and
trying several limits looks like tuning even when no value is picked.

The saved YOLOX-X detections, lines, counters and matching limits are those of the
finished tests, through the same code.

## What had already been seen

The local folders and the public records were searched on 2026-12-25. **No run of
13.28, 18.47 or 50 was found on any data.** These things were known:

- **Both ends of the curve:**

  | 801 crossings | Correct | False | Missed |
  |---|---:|---:|---:|
  | 9.4877 | 627 | 10 | 174 |
  | No gate | 756 | 10 | 45 |

  On the 25 SVMOT sequences, ID switches fall from 2,803 to 814.

- **How far over the limit some refusals were.** The
  [missed-crossing study](GATE_MISS_EXPLANATION.md) recorded one refusal for each of
  the 19 crossings that gate off recovered on the SVMOT test. Of those 19 distances,
  6 are under 13.28, 8 under 18.47 and 15 under 50. That is 32%, 42% and 79%.
- **How much shapes changed on RoundaboutHD.** The median blocked pairing changed
  its ratio by about 0.45 ([record](ASPECT_GATE_DEVELOPMENT.md)), which is right at
  the 18.47 row above.
- **Related settings on the same data:** the aspect-free gate, and the scaled ratio
  with references 0.3, 0.4 and 0.5. Both widen one part of the gate. The rest of the
  gate kept its limit.
- **Outside evidence.** [ARC-SORT](https://arxiv.org/abs/2610.22306), a preprint on
  sports video, tried several limits. Its tracking score rose with each wider limit,
  from 71.3 at 9.49 to 76.5 at 100, and stayed below the 77.0 it reached with no
  gate.

## What is measured

**The share recovered.** Take the correct crossings at a limit, subtract those at
9.4877, and divide by what switching the gate off gains. So 0% is today and 100% is
no gate. It is a net figure: a limit can win some crossings and lose others.

Reported beside it for every limit: false and missed crossings, total errors, ID
switches (SVMOT only), and **how many pairings the gate still refuses** for every
1,000 it judges. That last figure matters. A gate that refuses almost nothing has
been switched off in all but name.

## How the result is read

**1. The main reading, from the widest limit, 50.** On the three sets together:

| Share recovered at 50 | Crossings, of 129 | Reading |
|---|---:|---|
| At least 90% | 117 or more | **Only the limit.** A wide enough gate costs almost nothing |
| At least 50%, under 90% | 65 to 116 | **Both.** Widening helps, and part of the loss remains |
| Under 50% | 64 or fewer | **The gate itself.** Five times the limit still leaves most of the loss |

**2. Is a textbook limit enough?** Yes if 18.47 recovers at least half, 65 of 129.
Half is the bar the earlier studies used for a fix.

**3. Does any limit beat no gate?** Only if it makes at least 10% fewer total errors
**and** no more false crossings, the
[same rule](VEHICLE_MOTION_SETTINGS_CONFIRMATION_PROTOCOL.md) as before. No gate makes
55 errors, 10 of them false, so a limit needs 49 or fewer. If one does, it is a hint
for new data, not a finding: four limits were compared on data already used.

The main reading is also given for each set alone. If the sets disagree, the paper
says so in the same sentence.

## The prediction

Written before the run. It decides nothing, and the result is reported against it.

| Limit | Expected share recovered | Crossings, of 129 |
|---|---:|---:|
| 13.28 | 25–45% | 33 to 58 |
| 18.47 | 35–60% | 46 to 77 |
| 50 | 70–90% | 91 to 116 |

So we expect the main reading to be **both**, no limit to beat no gate, and missed
crossings to fall at every step. Whether 18.47 reaches half is too close to call.

The ranges come from the 19 distances above. They are rough, because each uses one
refusal per crossing, and because a wider gate changes the track itself: once it
accepts a pairing, the next prediction is different.

**Written by Claude.** The owner may add their own guess here before the run.

## What a result allows the paper to say

- **Only the limit:** the standard number is wrong for vehicles, not the idea of a
  gate.
- **Both:** raising the limit recovers part of the loss, with the numbers, and even
  50 leaves some.
- **The gate itself:** raising the number is not a repair on these roads.

**In every case** the paper gives the whole curve and recommends no value from it.
Picking the best of five on data already used would be tuning. No result changes the
library default, a preset, the [default-change proposal](DEFAULT_CHANGE_PROPOSAL.md)
or an earlier verdict.

## Limits

- One detector, one tracker and two publishers.
- 25 of the 28 units are SVMOT, whose sequences share six scenes. They are not 28
  independent roads.
- The counts say how many crossings came back, not whether the same vehicles did.

## Runner

[`experiments/gate_width.py`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/gate_width.py),
committed with this protocol and tested on made-up data.

1. **`check`** replays the two published settings and stops unless every output
   fingerprint, crossing count and ID-switch total equals the published one. It never
   builds a new limit.
2. **`run`** repeats that check for each camera or sequence, then replays the three
   new limits. Every replay is done twice and must be byte-identical. It prints no
   counts.
3. **`read`** applies the rules above to the three saved parts.

It uses saved detections only: no detector, no download, no cost, and about 15
minutes of laptop time. `run` waits for this protocol to be merged and for the owner's
go-ahead. Only counts, totals and fingerprints are published.

## Controls, recorded 2026-12-25. No rule changes.

`check` ran on all three sets. All 58 results (4 cameras and 25 sequences, two
published settings each) matched the published fingerprints and crossing counts, and
the ID-switch totals where they exist. Each was replayed twice. It took about six
minutes. **No new limit has been run.**

## Result, 2026-12-25

Run once, with the owner's approval, after these rules were merged. Both published
settings matched again for every camera and sequence before any new limit ran, and
every replay was byte-identical. Full counts:
[`experiments/gate_width_v1_result.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/gate_width_v1_result.json).

**The reading is "both".** The widest limit, 50, brought back 114 of the 129
crossings (88%). "Only the limit" needed 117, so it missed that bar by three.

| 801 crossings | Correct / false / missed | Total errors | Recovered, of 129 | Refused per 1,000 judged |
|---|---|---:|---:|---:|
| 9.4877 | 627 / 10 / 174 | 184 | 0 | 113.5 |
| 13.28 | 659 / 12 / 142 | 154 | 32 (25%) | 81.9 |
| 18.47 | 698 / 11 / 103 | 114 | 71 (55%) | 60.4 |
| 50 | 741 / 10 / 60 | 70 | **114 (88%)** | 26.0 |
| No gate | 756 / 10 / 45 | **55** | 129 (100%) | none |

1. **Main reading: both.** Widening helps at every step, and at 50 the tracker still
   misses 15 more crossings than with no gate.
2. **Is a textbook limit enough? Yes by the rule,** 71 against the 65 needed. But
   RoundaboutHD carries it, with 38 of its 47. On SVMOT, 18.47 recovered 33 of 82
   (40%), under half.
3. **Does any limit beat no gate? No.** The closest, 50, makes 70 errors against 55.

**The sets disagree, narrowly:**

| Recovered | 13.28 | 18.47 | 50 | Reading at 50 |
|---|---:|---:|---:|---|
| RoundaboutHD, 3 cameras (47) | 5 | 38 | 43 (91%) | only the limit |
| SVMOT test (19) | 7 | 9 | 17 (89%) | both |
| SVMOT extra scenes (63) | 20 | 24 | 54 (86%) | both |

One crossing either way would change the first two labels, so the shares say more
than the labels do.

**Against the prediction:** 18.47 and 50 fell inside their ranges. 13.28 came out
just below its range, with 32 crossings where at least 33 were expected. Missed
crossings fell at every step in total, as predicted, though not in every sequence: at
18.47 they rose by one in c003, seq_22_morning and seq_12_morning.

**ID switches on the 25 SVMOT sequences:** 2,803, 2,457, 2,058, 1,208 and 814 from
the first row to the last.

**Development camera c002, shown apart:** the wider limits recovered 1, 11 and 32 of
its 60 crossings. Even 50 brought back only about half (53%), the weakest result of
any camera with a large loss. It was left out of the totals before the run, and
adding it would not change the main reading (146 of 189, 77%).

### How to read it

- **"Why not simply raise the number?" It helps, a lot.** On these roads most of the
  loss comes from how strict the usual limit is for vehicles.
- **It does not finish the job.** At more than five times the usual limit the gate
  still refuses 26 of every 1,000 pairings it judges, and crossings are still lost.
- **No limit from this table is recommended.** Five settings were compared on data
  that had been used before, so choosing one here would be tuning.
- **Next to the shape fix, looked at after the result:** on the 16 extra SVMOT
  sequences the [scaled-ratio gate](SCALED_RATIO_EXTRA_SCENES_PROTOCOL.md#result-2026-12-24)
  recovered 56 of 63 with 3 false crossings and 848 ID switches. Limit 50 recovered 54
  with 4 and 906. That is too close to rank them.

### Checks

A second calculation gave the same crossings for all 87 new-limit results (29 cameras
and sequences, three limits each), and the same ID switches on SVMOT. Its filter,
crossing counter and matching step were written separately from the project's code, and
it set the limit a different way, by shrinking the distance. It used the project's own
association step and ID-switch scorer.

### What this changes

No default, preset, earlier verdict or proposal. The paper may say that raising the
limit recovers part of the loss, with the whole curve, and that even 50 leaves some.
It waited for one source, [Lu et al.](PAPER_SPRINT_2027_01.md#new-reading-that-changes-the-paper),
which was read on 2026-12-28. The result is in the paper since the thirteenth draft.
