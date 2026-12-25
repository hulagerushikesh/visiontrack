# Does a gate that allows for slower video still lose vehicles? — frozen protocol

**Frozen 2026-12-25, before either widened gate has run on these sequences below 30
frames a second.** This is study S7. It was not in the
[paper sprint](PAPER_SPRINT_2027_01.md). The owner added it on 2026-12-25, after the
[S6 result](FRAME_RATE_PROTOCOL.md#result-2026-12-25). Any change must be a dated
amendment written before the first `run` step. After that step, no rule may change.

> **A follow-up to a known result, on the same videos.** The cost of the usual gate at 15
> and 10 frames a second is already known, and this study was designed after seeing it.
> Only the widened gates are unknown there.

## The question

In S6 the gate's cost grew from 15.3 extra errors per 100 crossings at 30 frames a second
to 45.7 at 15 and 67.5 at 10. But the gate's allowed error is set **per frame**, and S6
left it alone. When two of every three frames are dropped, vehicles move three times as
far between frames, and the gate still allows only the old distance.

**If the gate is widened to match the gap, does it still lose vehicles?**

A "no" would limit our own finding: the paper would have to say that the growth comes from
settings that were not adjusted, not from having a gate.

## Two ways to widen it

Both are fixed by the frame spacing alone. **Nothing is tuned,** and no other value will
be tried. With *n* the number of original frames between two kept ones (2 at 15 frames a
second, 3 at 10):

| | What changes | Why it is there |
|---|---|---|
| **Timed gate** | The motion filter is stepped *n* times instead of once. Its limit stays 9.4877 | The textbook way: the filter is told how much time has passed, so its uncertainty grows as it would over *n* unseen frames |
| **Wide gate** | The filter stays as it is. The limit becomes 9.4877 × *n*² (37.95 and 85.39) | The simple way: a miss may be *n* times as large. A new track then accepts the same speed as at 30 frames a second |

At 30 frames a second *n* is 1, so both are exactly the published gate.

What a new track accepts, for a car 1.5 m tall driving across the picture:

| | 30 | 15 | 10 |
|---|---:|---:|---:|
| Usual gate, km/h | 69 | 34 | 23 |
| Timed gate, km/h | 69 | 45 | 39 |
| Wide gate, km/h | 69 | 69 | 69 |

These are the gate's own limits. The overlap check still applies, and it stops this new
track at 65 km/h at 15 frames a second and 44 km/h at 10, whatever the gate says. The wide gate also allows
*n* times as much change of shape. The timed gate hardly does, because its allowance for
shape comes from measurement error, which does not grow with time.

## What had already been seen

The local folders and the public records were searched on 2026-12-25. **No run of a widened
gate on these sequences below 30 frames a second was found.** These things were known:

- **Everything in S6,** including the usual gate on, gate off and the aspect-free gate at
  15 and 10 frames a second.
- **Raising the limit at 30 frames a second** ([S5](GATE_WIDTH_PROTOCOL.md#result-2026-12-25)),
  on these same 25 sequences and RoundaboutHD: limits of 18.47 and 50 brought back 71 and
  114 of 129 lost crossings. So a wider limit was known to help at 30.
- **A small check on 2026-11-15** ([record](PROCESS_NOISE_CROSSING_FINDINGS.md)), on two
  other clips. At AICC22, 10 frames a second, multiplying one part of the filter's
  uncertainty by 3 and by 9 raised the count from 1 to 2 and 3 of 5 crossings. At Hanoi,
  30 frames a second, it changed nothing. It did not change the filter's clock.
- **The labels-only look below.**

## A first look, from the labels alone

Worked out before freezing, and the forecast uses it. It reads labelled boxes only. No
detection and no tracker was involved. As in S6: if the tracker had first seen each of the
556 vehicles one kept frame before the line, would it accept the next box?

| Only the gate refuses | 15 | 10 |
|---|---:|---:|
| Usual gate (from S6) | 74 | 276 |
| Timed gate | 40 | 72 |
| Wide gate | 3 | 2 |

The timed gate removes about half of these refusals at 15 and three quarters at 10. The
wide gate removes nearly all. At 30 frames a second the usual gate refuses 8 and still
costs 15.3 per 100, so this look does not cover every cause.

Numbers:
[`experiments/slow_video_gate_v1_labels.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/slow_video_gate_v1_labels.json).

## What runs

Everything else is exactly as in S6: 25 sequences, every starting frame, the same saved
detections, lines, counter, matching and labelled crossings (1,107 at 15 and 1,648 at 10,
over all starting frames), and the library's waiting times in frames.

| Run | Compared with | Decides? |
|---|---|---|
| Timed gate on | The same timed filter with the gate off | **Yes** |
| Wide gate on | Gate off, recorded in S6 | **Yes** |
| Timed gate on | Gate off, recorded in S6 | No |
| Timed aspect-free gate | Timed filter, gate off | No |

Each deciding comparison has the same filter on both sides, so the gate is the only
difference.

**5 frames a second is left out.** S6 could not read it, even with the gate off.

## How the result is read

**The measure is S6's:** total errors (false plus missed) with the gate on, minus errors
with it off, for every 100 labelled crossings, over all sequences and starting frames.

**1. Does the tracker still work?** As in S6, with the gate off it must count at least half
of the labelled crossings. If not, that comparison is not readable.

**2. Each widened gate, at each rate.** The first line that fits is the reading:

| The gate's cost per 100 | Reading | In words |
|---|---|---|
| Below 2 | **Loss gone** | Widening leaves no cost worth a name. It may even help |
| Below 20.3 | **Growth gone** | It still costs, but no more than at 30 frames a second |
| At most half of S6's figure (22.85 at 15, 33.75 at 10) | **At most half** | Widening helps a lot, and slower video still costs more |
| Anything else | **Still there** | More than half of the cost remains |

2 and 5 (20.3 is 15.3 plus 5) are the margins S6 used.

**3. The headline uses the widened gate that costs least** at each rate. This favours the
gate, not our finding. Both gates are published with equal weight.

**4. The overall reading** is the headline if both rates give the same one. If not, it is
**"it depends on the rate"** and both are given.

**5. If a single starting frame alone would give another reading,** the paper says so in
the same sentence.

**Reported beside it, deciding nothing:** the two other comparisons above; correct, false
and missed crossings and ID switches for every run; refusals per 1,000 pairings judged, for
new and confirmed tracks; and the cost in each of the six scenes.

## The forecast

Written before the run. It decides nothing, and the result is reported against it.

| Expected cost per 100 crossings | 15 | 10 |
|---|---:|---:|
| Timed gate | 18 to 38 | 22 to 48 |
| Wide gate | 1 to 10 | 1 to 10 |

So we expect the headline to be **growth gone**, from the wide gate, and the timed gate to
remove only part of the loss. We expect gate off still to make no more errors than either.
S6's forecast was too low, so this one may be wrong as well.

**Written by Claude.** The owner may add their own guess here before the run.

## What a result allows the paper to say

- **Loss gone:** the paper must say, in the abstract if S6 is there, that the cost at lower
  frame rates comes from settings that were not adjusted for frame spacing.
- **Growth gone:** the same, and that the gate still costs vehicles once it is adjusted.
- **At most half, or still there:** adjusting for frame spacing does not remove the growth,
  with the figures for both gates.
- **It depends on the rate:** the figures, without a single claim.
- **Helps** (a cost of −2 or less, at every starting frame): this goes in the abstract,
  because it limits the paper's main claim.

**In every case** the wide gate's refusals per 1,000 are given beside its cost. A gate that
refuses almost nothing is close to no gate, and that is not a repair. No result changes the
library default, a preset or an earlier verdict, and none is advice on settings.

## Limits

- Designed after seeing S6, on the same vehicles. It explains that result and is not new
  evidence that the gate costs crossings.
- Two ways of widening, not all of them. A gate tuned on slow video might do better.
- One detector, one tracker, one publisher, six scenes. Thinned video is not a slow camera.
- Starting frames show the same vehicles, so they are repeats and not extra evidence.

## Runner

[`experiments/slow_video_gate.py`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/slow_video_gate.py),
committed with this protocol and tested on made-up data. It uses S6's own code for frames,
counting and matching.

1. **`labels`** gives the labels-only table above.
2. **`check`** uses known results only. At 30 frames a second all four new runs must equal
   their published twins, and at 15 and 10 the usual gate on and off must equal S6. A
   widened gate never sees a lower rate.
3. **`run`** repeats that check for each sequence and only then runs the widened gates.
   Every replay is done twice and must be byte-identical. It prints no counts.
4. **`read`** applies the rules above to the two saved parts, next to the recorded S6 runs.

Saved detections only: no detector, no download, no cost, and about 20 minutes of laptop
time. `run` waits for this protocol to be merged and for the owner's go-ahead. Only counts,
totals and fingerprints are published.

## Result, 2026-12-25

Run once, with the owner's approval, after these rules were merged. The known results
came back for every sequence before any widened gate ran at a lower rate, and every
replay was byte-identical. The owner added no guess of their own. Full counts:
[`experiments/slow_video_gate_v1_result.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/slow_video_gate_v1_result.json).

**The headline is "growth gone" at both rates.** It comes from the wide gate, which still
loses vehicles, but fewer than the usual gate does at 30 frames a second. **So S6's growth
came from settings that were not adjusted for frame spacing.**

| Extra errors per 100 crossings | 30 | 15 | 10 |
|---|---:|---:|---:|
| Usual gate (S6) | 15.3 | 45.7 | 67.5 |
| **Timed gate** | same | **21.0** (20.4, 21.7) | **25.1** (25.6, 24.7, 24.9) |
| **Wide gate** | same | **10.3** (9.7, 10.9) | **5.6** (5.8, 6.0, 5.1) |

In brackets: each starting frame alone. None would change a deciding reading.

| | 15 | 10 | Overall |
|---|---|---|---|
| Timed gate | At most half | At most half | **At most half** |
| Wide gate | Growth gone | Growth gone | **Growth gone** |

At 15 the timed gate is only just over the bar of 20.3. Compared with the usual tracker
without a gate, a comparison that decides nothing, it costs 20.6, and its first starting
frame alone would read "growth gone".

**What the tracker counts,** correct / false / missed, added over all starting frames:

| | 15 (1,107 labelled) | 10 (1,648 labelled) |
|---|---|---|
| Usual gate (S6) | 547 / 14 / 560 (49.4%) | 375 / 14 / 1,273 (22.8%) |
| Timed gate | 822 / 11 / 285 (74.3%) | 1,117 / 12 / 531 (67.8%) |
| Wide gate | 937 / 12 / 170 (84.6%) | 1,391 / 11 / 257 (84.4%) |
| Timed aspect-free gate | 978 / 6 / 129 (88.3%) | 1,358 / 17 / 290 (82.4%) |
| Usual filter, gate off (S6) | 1,045 / 6 / 62 (94.4%) | 1,483 / 10 / 165 (90.0%) |
| **Timed filter, gate off** | **1,050 / 6 / 57 (94.9%)** | **1,533 / 15 / 115 (93.0%)** |

1. **Widening removes most of the extra loss.** The timed gate costs 46% of S6's figure
   at 15 and 37% at 10. The wide gate costs 23% and 8%.
2. **No widened gate beat having no gate,** at either rate. The gate also made more ID
   switches: 1,713 against 983 at 15 for the wide gate, and 1,507 against 1,146 at 10.
3. **The textbook way was not enough.** Telling the filter how much time has passed
   still leaves more loss than at 30 frames a second in five of six scenes.
4. **Shape matters again once the clock is right.** With the timed filter, ignoring shape
   cuts the gate's cost from 21.0 to 6.5 at 15 and from 25.1 to 10.7 at 10.
5. **The wide gate costs less than the usual gate at 30 in all six scenes:**

   | Cost per 100 | Scene 1 | 2 | 3 | 4 | 5 | 6 |
   |---|---:|---:|---:|---:|---:|---:|
   | Usual gate, 30 | 8.0 | 20.7 | 5.0 | 9.1 | 9.4 | 23.9 |
   | Timed gate, 15 | 11.1 | 30.0 | 15.0 | 10.4 | 6.3 | 33.6 |
   | Timed gate, 10 | 13.0 | 36.4 | 23.7 | 13.9 | 5.4 | 33.0 |
   | Wide gate, 15 | 5.1 | 15.1 | 2.5 | 5.8 | 4.8 | 14.2 |
   | Wide gate, 10 | 2.1 | 8.3 | 0.0 | 3.5 | 0.0 | 9.0 |

### Why the wide gate looks so good

| Pairings refused per 1,000 judged | 30 | 15 | 10 |
|---|---:|---:|---:|
| Usual gate: new / confirmed tracks | 171 / 144 | 418 / 153 | 576 / 163 |
| Timed gate | same | 266 / 131 | 307 / 118 |
| Wide gate | same | 95 / 65 | 53 / 28 |

**The wide gate loses fewer vehicles partly because it refuses less.** At 10 frames a
second it refuses 53 of every 1,000 pairings for new tracks and 28 for confirmed ones,
far fewer than at 30. It is on its way to being no gate. Its low cost is not a sign that
the gate works better on slow video.

**Against the forecast:** three of the four figures fell inside their ranges. The wide
gate at 15 was just above its range (10.3, against 1 to 10). The headline came out as
expected.

### Checks

A second calculation gave the same crossings and ID switches for **all 500 new results**
(25 sequences, five starting frames, four runs), and the same cost at every starting
frame. Its filter, frame picking, crossing counter and matching step were written
separately. The library steps its filter once per frame, and the second one jumps the
whole gap at once. It used the project's own association step, file readers and ID-switch
scorer, so an error in those would not show up here.

### What this changes

The paper's statement that a widened gate is untested is now out of date. It must say, in
the abstract too, that **the growth on slower video comes from per-frame settings that were
not adjusted**, that the gate still costs vehicles once they are, and how little the wide
gate refuses. No default, preset, earlier verdict or proposal changes, and this is not
advice on settings.
