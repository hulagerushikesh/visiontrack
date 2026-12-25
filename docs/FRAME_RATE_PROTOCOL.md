# What does the gate cost at lower frame rates? — frozen protocol

**Frozen 2026-12-25, before any tracker has run on these sequences below 30 frames
a second.** This is study S6 of the
[paper sprint](PAPER_SPRINT_2027_01.md#s6-lower-frame-rates-should-do), approved by
the owner on 2026-12-23. Any change must be a dated amendment written before the
first `run` step. After that step, no rule may change.

> **Old footage at new speeds.** All 25 sequences have been used before, at 30
> frames a second. Only the lower rates are unknown.

## The question

Every result so far on these roads is at 30 frames a second. Many traffic cameras
send fewer. **Does the motion gate cost more, or start to help, when frames are
further apart?**

It can go either way. Between two frames a vehicle moves further and changes shape
more, so the gate should refuse more true pairings. But wrong pairings should become
more common too, and stopping those is what a gate is for.

## How the lower rates are made

Keep every second, third or sixth frame, and throw the rest away. The detector looks
at one frame at a time, so its saved results are exactly what it would have found.

| Frames a second | Keep every | Starting frames | Labelled crossings left, per starting frame |
|---:|---:|---:|---|
| 30 (published) | frame | 1 | 556 |
| 15 | 2nd | 2 | 555, 552 |
| 10 | 3rd | 3 | 551, 551, 546 |
| 5 | 6th | 6 | 540, 538, 535, 543, 542, 538 |

**Every starting frame is run.** Keeping frames 1, 3, 5 and keeping 2, 4, 6 are both
fair ways to get 15 a second, and the answer should not depend on which one we
picked. They show the same vehicles, so they are repeats, **not extra evidence**.

**The labelled crossings are counted again at each rate,** from the thinned labels
and by the same rule. A few disappear because the vehicle was not labelled on both
sides of the line any more. The numbers above come from the labels alone.

**Limits given in time stay in time.** A vehicle that crosses back within one second
still cancels out, and a counted crossing must still be within 0.2 seconds of the
labelled one. At 5 frames a second that is one frame either way. The line, the road
area and the distance limit do not change.

## What runs

| Run | Decides? | Why it is there |
|---|---|---|
| Gate on (library default) | **Yes** | |
| Gate off | **Yes** | |
| Aspect-free gate | No | Does ignoring shape still repair the gate? |
| Gate on and gate off, settings in seconds | No | See below |

**Settings in seconds.** The tracker confirms a vehicle after 3 frames and forgets it
after 30 missed ones. At 5 frames a second, 30 frames is six seconds. The main runs
keep these defaults, because that is what someone gets who just points the library
at a slower camera. The extra runs confirm after 2 frames and forget after one
second (15, 10 and 5 frames).

## What had already been seen

The local folders and the public records were searched on 2026-12-25. **No run of
these sequences below 30 frames a second was found.** These things were known:

- **The cost at 30 frames a second, on all 25 sequences:**

  | 556 crossings | Correct | False | Missed | Errors |
  |---|---:|---:|---:|---:|
  | Gate on | 451 | 7 | 105 | 112 |
  | Gate off | 533 | 4 | 23 | 27 |
  | Aspect-free gate | 519 | 7 | 37 | 44 |

  The gate costs 85 errors, which is **15.3 per 100 crossings**.

- **A small check on 2026-11-14,** on three other clips. At AICC22 the gate cost
  three crossings at its original 10 frames a second, and three or two at 5. At Hanoi
  and A40, thinned from 30 to 15 and 10, switching the gate off changed the count by
  one crossing at most, in either direction, and it depended on the starting frame.
  It saw **no clear growth**.
- **A made-up test** of the filter at wider frame spacing, and a test of its noise
  settings on made-up paths, Hanoi and AICC22
  ([record](PROCESS_NOISE_CROSSING_FINDINGS.md)).
- **The closest paper.** [StableTrack](https://arxiv.org/abs/2511.20418) argues that
  this distance may reject correct matches when detections are far apart, and replaces
  it. With one detection a second, its replacement scores 64.9 HOTA on MOT17 against
  55.2 for the usual distance. With every frame, the two are level. It tests people only,
  does not switch the gate off on its own, and reports no counts.
- **A quick web search** found no study of vehicle counts with the gate on and off at
  several frame rates. That is not proof that none exists.

## A first look, from the labels alone

This was worked out before freezing, and the prediction below uses it. It reads
labelled boxes only. No detection and no tracker was involved.

When the tracker sees a vehicle for the first time, it does not know its speed. It
guesses "standing still", and the gate then allows the second box to be **0.42 box
heights** away. For a car 1.5 m tall, driving across the picture, that is 0.64 m
between frames:

| Frames a second | 30 | 15 | 10 | 5 |
|---|---:|---:|---:|---:|
| Fastest car a new track accepts, km/h | 69 | 34 | 23 | 11 |

The overlap check has its own limit: two boxes that overlap by less than 0.3 are
refused with or without the gate. So for each of the 556 labelled crossings we asked:
**if the tracker had first seen this vehicle one frame before the line, would it
accept the next box?**

| Frames a second | Accepted | **Only the gate refuses** | Overlap refuses | No earlier label |
|---:|---:|---:|---:|---:|
| 30 | 548 | **8** (1%) | 0 | 0 |
| 15 | 478 | **74** (13%) | 1 | 3 |
| 10 | 268 | **276** (50%) | 6 | 6 |
| 5 | 83 | **212** (38%) | 246 (44%) | 15 |

This suggests a second way for the gate to hurt. At 30 frames a second the trouble is
mostly shape. At 10 it may be **speed**: new tracks that never get started. It also
warns that at 5 the tracker may fail with or without the gate.

It is not a forecast of the counts. Most vehicles are first seen well before the line,
and once a track knows a vehicle's speed the gate follows it.

Numbers:
[`experiments/frame_rate_v1_labels.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/frame_rate_v1_labels.json).

## How the result is read

**The measure is the gate's cost:** total errors (false plus missed) with the gate on,
minus errors with it off, for every 100 labelled crossings. At 30 frames a second it
is 15.3. Below zero, the gate helps. At each rate it is taken over all 25 sequences
and all starting frames together.

**1. Does the tracker still work?** With the gate off it must count at least half of
the labelled crossings correctly. If not, that rate is **not readable**. The numbers
are published, but they say nothing about the gate.

**2. At each readable rate, compared with 30 frames a second:**

| The gate's cost | and | Reading |
|---|---|---|
| At least 5 higher (20.3 or more) | every starting frame is above 15.3 | **Costs more** |
| At least 5 lower (10.3 or less) | every starting frame is below 15.3 | **Costs less** |
| Anything else | | **About the same** |

**3. At each readable rate, on its own:** the gate **costs** if the figure is 2 or
more and above zero at every starting frame. It **helps** if it is −2 or less and
below zero at every starting frame. Otherwise there is **no clear difference**.

**4. The overall reading** is the answer to question 2 if all readable rates give the
same one. If they differ, it is **"it depends on the rate"**, and the paper gives each
rate. It needs at least two readable rates. A rate that is not readable is named in
the same sentence.

**Reported beside it, deciding nothing:**

- Correct, false and missed crossings and ID switches for every run.
- The same readings with settings in seconds. If the overall reading differs, the
  paper says so in the same sentence.
- The share of the gate-off gain that the aspect-free gate brings back.
- Pairings the gate refuses per 1,000 judged, for new and for confirmed tracks.
- The cost in each of the six scenes.

## The prediction

Written before the run. It decides nothing, and the result is reported against it.

| Frames a second | Expected cost per 100 crossings |
|---:|---:|
| 15 | 18 to 35 |
| 10 | 30 to 55 |
| 5 | 15 to 45 |

So we expect the gate to **cost more** at 15 and 10, with the peak at 10. At 5, whether
the tracker still works is too close to call. We also expect the aspect-free gate to
bring back **less than half** of the gain at 10, against 68 of 82 at 30, because it
still limits speed.

This goes against the small November check, which saw no growth. That check had at
most 17 labelled crossings a clip.

**Written by Claude.** The owner may add their own guess here before the run.

## What a result allows the paper to say

- **Costs more:** on these roads the gate's cost grows as frames get further apart,
  with the figures for each rate.
- **About the same, or costs less:** the 30-frame figure is not an underestimate for
  slower cameras, and may be too high for them.
- **It depends on the rate:** the three figures, without a single claim.
- **Helps, at any readable rate:** this goes in the abstract, because it limits the
  paper's main claim.

**In every case** the finding is about one publisher's roads. No result changes the
library default, a preset, the [default-change proposal](DEFAULT_CHANGE_PROPOSAL.md) or
an earlier verdict, and none is advice on settings for slow cameras.

## Limits

- Thinned video is not a slow camera. A real one may have more motion blur and
  stronger compression, so detections there could be worse.
- One detector, one tracker and one publisher. The 25 sequences come from six scenes,
  and two of them supply more than two thirds of the crossings.
- No range is given for the cost. Six scenes are too few for a fair one, and starting
  frames share the same vehicles.
- The counts say how many crossings were found, not whether each vehicle kept its
  identity.

## Runner

[`experiments/frame_rate.py`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/frame_rate.py),
committed with this protocol and tested on made-up data.

1. **`labels`** gives the two label-only tables above.
2. **`check`** replays the three published settings at 30 frames a second, through the
   new counting code. It stops unless every output fingerprint, crossing count and
   ID-switch total equals the published one. It never drops a frame.
3. **`run`** repeats that check for each sequence, then runs the lower rates. Every
   replay is done twice and must be byte-identical. It prints no counts.
4. **`read`** applies the rules above to the two saved parts. It stops if the labelled
   crossings differ from the table above.

It uses saved detections only: no detector, no download, no cost, and about 20 minutes
of laptop time. `run` waits for this protocol to be merged and for the owner's
go-ahead. Only counts, totals and fingerprints are published.

## Controls, recorded 2026-12-25. No rule changes.

`check` ran on both sets. All 75 results (25 sequences, three published settings each)
matched the published fingerprints, crossing counts and ID-switch totals, through the
new counting code. Each was replayed twice. **No lower rate has been run.**

## Result, 2026-12-25

Run once, with the owner's approval, after these rules were merged. All three
published settings matched again for every sequence before any lower rate ran, and
every replay was byte-identical. Full counts:
[`experiments/frame_rate_v1_result.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/frame_rate_v1_result.json).

**The reading is "costs more" at 15 and 10 frames a second. 5 is not readable,**
because there the tracker counts only 37% of the crossings even with the gate off.

| Frames a second | The gate's cost per 100 | Each starting frame | Readable? | Against 15.3 at 30 |
|---:|---:|---|---|---|
| 15 | **45.7** | 44.0, 47.5 | Yes | **Costs more** |
| 10 | **67.5** | 67.2, 68.6, 66.7 | Yes | **Costs more** |
| 5 | 30.5 | 29.9 to 31.6 | **No** | No reading |

**What the tracker counts,** as a share of the labelled crossings:

| Frames a second | Correct, gate on | Correct, aspect-free gate | Correct, gate off |
|---:|---:|---:|---:|
| 30 | 81.1% | 93.3% | 95.9% |
| 15 | 49.4% | 58.1% | 94.4% |
| 10 | **22.8%** | 31.2% | **90.0%** |
| 5 | 5.8% | 9.5% | 36.8% |

Correct / false / missed, added over all starting frames. The same vehicles appear
once per starting frame, so these are repeats and not a larger sample.

| Frames a second | Labelled | Gate on | Aspect-free gate | Gate off |
|---:|---:|---|---|---|
| 30 | 556 | 451 / 7 / 105 | 519 / 7 / 37 | 533 / 4 / 23 |
| 15 | 1,107 | 547 / 14 / 560 | 643 / 12 / 464 | 1,045 / 6 / 62 |
| 10 | 1,648 | 375 / 14 / 1,273 | 514 / 18 / 1,134 | 1,483 / 10 / 165 |
| 5 | 3,236 | 188 / 6 / 3,048 | 308 / 19 / 2,928 | 1,190 / 22 / 2,046 |

1. **The loss with the gate grows quickly. Without it, the count barely changes** down
   to 10 frames a second.
2. **The gate does not buy fewer false crossings** at 15 or 10. It has 14 at each, against
   6 and 10 without it.
3. **Settings in seconds give the same reading:** 40.6 at 15 and 65.6 at 10. So the
   tracker's waiting times do not explain it.
4. **Ignoring shape no longer repairs the gate.** The aspect-free gate brings back 83%
   of the gate-off gain at 30 frames a second, 19% at 15 and 13% at 10.
5. **Every scene agrees.** The cost at 15 and at 10 is above the cost at 30 in all six:

   | Cost per 100 | Scene 1 | 2 | 3 | 4 | 5 | 6 |
   |---:|---:|---:|---:|---:|---:|---:|
   | 30 | 8.0 | 20.7 | 5.0 | 9.1 | 9.4 | 23.9 |
   | 15 | 11.1 | 59.8 | 25.0 | 47.0 | 19.0 | 40.3 |
   | 10 | 37.0 | 76.1 | 32.2 | 81.8 | 12.0 | 62.0 |

   Scene 5 is the exception in size: 12.0 at 10 frames a second.

**ID switches per starting frame,** gate on and gate off: 2,803 and 814 at 30, 1,521 and
492 at 15, 1,253 and 382 at 10.

**Against the prediction:** the direction, the peak at 10 and the aspect-free gate's
small share came out as predicted. The size did not. Both readable rates are **above**
their ranges (18 to 35, and 30 to 55), so the forecast was too low.

### Where the refusals grow

This was among the figures promised beforehand, but the explanation was put together
**after** seeing it.

| Pairings refused per 1,000 judged | 30 | 15 | 10 |
|---|---:|---:|---:|
| New tracks | 171 | 418 | 576 |
| Confirmed tracks | 144 | 153 | 163 |

Almost all of the growth is in new tracks. That fits the label-only look above: a new
track does not know its vehicle's speed, the vehicle has moved too far by the next
frame, and the track never gets started.

### How to read it

- **The 30-frame figure is not the worst case.** On these roads, slower video made the
  gate's cost about three times as large at 15 and more than four times at 10.
- **It is a finding about usual settings, not about every possible gate.** The tracker's
  allowed error is set per frame, as in DeepSORT and ByteTrack, and we did not widen it
  for wider frame spacing. Doing that might remove much of the loss. **It was not
  tested**, and the paper must say so. *Tested later the same day in
  [S7](SLOW_VIDEO_GATE_PROTOCOL.md#result-2026-12-25): it removes the growth, not the
  whole loss.*
- **It may not carry to other roads.** The November check, on three small clips, saw no
  clear growth. These 25 sequences come from one publisher.
- **Nothing is claimed at 5 frames a second** beyond "the tracker does not work well
  enough there to judge the gate".

### Checks

A second calculation gave the same crossings and ID switches for **all 1,375 lower-rate
results** (25 sequences, 11 starting frames, five runs), and the same cost at every
starting frame. Its filter, frame picking, crossing counter, time limits and matching step
were written separately. It used the project's own association step, file readers and
ID-switch scorer, so an error in those would not show up here.

### What this changes

No default, preset, earlier verdict or proposal. The paper may say that on these roads
the gate's cost grows as frames get further apart, with the figures for each rate, and
that 5 frames a second could not be read.
