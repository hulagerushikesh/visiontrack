# Is the gate's cost spread over cameras?

Study S3 of the [paper sprint](PAPER_SPRINT_2027_01.md). Method written
**2026-12-24**, before the site results were computed.

> **This is an analysis made after the results, not a frozen test.** Every
> count it uses was already published. It opens no new data, runs no tracker,
> and changes no rule, verdict or default. Read it as a description of how
> evenly the effect is spread, not as fresh evidence that the effect exists.

## Question

The gate paper pools its counts. A pooled total can come from one or two
cameras. So: is the gain from switching the gate off spread over the cameras,
or driven by a few?

## What was already known

- **The counts themselves.** All of them are in result files published between
  2026-11-20 and 2026-12-24.
- **A first look on 2026-12-23**, recorded in the sprint plan: missed crossings
  fell on 11 of 12 cameras, tied on one and rose on none. The drop was 12.2 in
  every 100 crossings, with a 95% range of 5.8 to 18.7 when whole cameras are
  resampled.
- **Uneven gains were already reported.** SVMOT scene 6 supplies 17 of the 19
  test-scene gains, scene 2 supplies most of the extra-scene gain, and
  RoundaboutHD camera c003 made one more error with the gate off.

The site grouping, the range for total errors and the check that removes the
largest sites had not been computed when this page was written.

## Units

**Cameras (12).** RoundaboutHD c001, c003 and c004; GRAM-RTM M-30, M-30-HD and
Urban1; SVMOT scenes 1 to 6. The 25 SVMOT sequences are added up within their
scene, because sequences from one scene share a camera and a line. RoundaboutHD
c002 is left out, as in the paper: it is where the question came from.

**Sites (9).** Cameras on the same road are not independent, so some are merged:

| Site | Cameras | Why |
|---|---|---|
| RoundaboutHD | c001, c003, c004 | One town and shared vehicles across cameras |
| M-30 | M-30, M-30-HD | The same motorway |
| Urban1 | Urban1 | One street |
| SVMOT 1 to 6 | one scene each | The publisher lists six scenes. One frame from each was looked at on 2026-12-24, and they show six different roads |

Six of the nine sites still come from one publisher, with similar cameras and
probably one city. The site ranges cannot remove that.

## Measures

Both compare gate off with gate on, using YOLOX-X on GRAM-RTM and SVMOT and the
publisher's detections on RoundaboutHD:

- **Missed crossings:** the drop per 100 reference crossings.
- **Total errors:** the drop in false plus missed crossings, per 100 reference
  crossings.

A positive number means gate off did better.

## Method

1. **Pooled drop.** Add the counts over all units, then divide by the reference
   crossings.
2. **Range.** Draw as many whole units as there are, with repeats allowed,
   100,000 times with a fixed seed. The 95% range is the middle 95% of the
   pooled drops.
3. **Second range, for small samples.** With 9 or 12 units that method tends to
   give ranges that are too narrow. So the average of the units' own drops, each
   unit counting the same, is also given with a Student-t range.
4. **Direction.** Units better, worse and tied, with a two-sided sign test that
   leaves out ties.
5. **Dependence on a few.** Remove each unit in turn. Then remove the two whose
   removal hurts the pooled drop most, and compute the range again.

**Reading.** The effect is called **spread** if all three hold at site level,
for both measures. Otherwise it is **concentrated**, and the paper says which
sites carry it.

- both ranges stay above zero;
- gate off is better at more than half of the sites;
- with the two most helpful sites removed, the pooled drop is still positive
  and its range stays above zero.

**Also reported, deciding nothing:** the same numbers for official ByteTrack
(12 cameras) and for the small YOLOX-nano detector (9 cameras, because
RoundaboutHD was not repeated).

Script:
[`experiments/camera_spread.py`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/camera_spread.py).

## Result, 2026-12-24

**Reading: spread.** At site level, all three conditions hold for both measures.
The full numbers are in
[`experiments/camera_spread_v1_result.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/camera_spread_v1_result.json).

**Drop per 100 reference crossings when the gate is switched off (95% range):**

| Units | Missed crossings | Total errors |
|---|---|---|
| 12 cameras, pooled | 12.2 (5.7 to 18.8) | 11.9 (5.9 to 18.2) |
| **9 sites, pooled** | **12.2 (5.0 to 19.7)** | **11.9 (5.3 to 18.9)** |
| 9 sites, each counting the same | 12.4 (5.4 to 19.3) | 12.7 (6.7 to 18.8) |
| 7 sites, without Urban1 and SVMOT scene 2 | 8.2 (2.4 to 18.0) | 8.3 (2.8 to 17.4) |

**Direction, gate off against gate on:**

| Units | Missed: better / tied / worse | Total errors: better / tied / worse |
|---|---|---|
| 12 cameras | 11 / 1 / 0 (p = 0.001) | 10 / 1 / 1 (p = 0.012) |
| 9 sites | 9 / 0 / 0 (p = 0.004) | 9 / 0 / 0 (p = 0.004) |

**Each camera, gate on → gate off:**

| Camera | Reference | Missed | False | Missed drop per 100 |
|---|---|---|---|---|
| RoundaboutHD c001 | 123 | 33 → 5 | 0 → 2 | 22.8 |
| RoundaboutHD c003 | 28 | 3 → 2 | 2 → 4 | 3.6 |
| RoundaboutHD c004 | 94 | 33 → 15 | 1 → 0 | 19.1 |
| GRAM-RTM M-30 | 266 | 18 → 12 | 2 → 1 | 2.3 |
| GRAM-RTM M-30-HD | 236 | 12 → 12 | 0 → 0 | 0.0 |
| GRAM-RTM Urban1 | 272 | 169 → 112 | 8 → 13 | 21.0 |
| SVMOT scene 1 | 50 | 6 → 4 | 4 → 2 | 4.0 |
| SVMOT scene 2 | 222 | 57 → 11 | 0 → 0 | 20.7 |
| SVMOT scene 3 | 20 | 1 → 0 | 0 → 0 | 5.0 |
| SVMOT scene 4 | 165 | 18 → 4 | 1 → 0 | 8.5 |
| SVMOT scene 5 | 32 | 4 → 2 | 2 → 1 | 6.2 |
| SVMOT scene 6 | 67 | 19 → 2 | 0 → 1 | 25.4 |

### What it says

- **The gain does not rest on one or two sites.** Leaving out any one site keeps
  the drop in missed crossings between 10.4 and 17.3 per 100. Leaving out the two
  whose removal lowers it most still leaves 8.2.
- **It is still uneven.** Those two, Urban1 and SVMOT scene 2, supply 103 of the
  192 recovered crossings. The drop runs from nothing on M-30-HD to 25 per 100 on
  SVMOT scene 6.
- **"Nine of nine" needs care.** At three SVMOT sites the gain is only one or two
  missed crossings, too few to say much alone. Merging cameras also hides M-30-HD,
  which tied, and c003, which made one more error in total.
- **The size is not well known.** The site range is wide, from 5 to 20 crossings
  per 100.

### Reported only

| Setting | Units | Missed crossings | Total errors |
|---|---|---|---|
| Official ByteTrack | 9 sites | 11.4 (4.1 to 20.4), 9 of 9 better | 11.2 (4.1 to 19.8), 9 of 9 better |
| YOLOX-nano | 8 sites | 8.2 (1.8 to 18.0), 7 better, 1 tied | 8.6 (2.0 to 18.6), 7 better, 1 worse |

The small detector's result is weaker here too. With each site counting the same,
its range for total errors starts at 0.3, barely above zero.

### Limits

- **Made after the results.** It describes the published counts. It is not a
  fifth test.
- **Few units.** Nine sites is a small sample for any range.
- **Three publishers.** Six of the nine sites come from SVMOT, so they are less
  varied than nine unrelated places.
- **Straight or roundabout roads only.** No busy junction with turning traffic is
  among them.

### Checks

- The run was repeated and gave an identical file.
- A second route recomputed every main range. It listed every possible draw
  instead of sampling 100,000, took the Student-t range from SciPy, and typed the
  RoundaboutHD and GRAM-RTM counts from their published tables. The SVMOT counts
  were added up again from the result files, using the publisher's scene list. The
  largest difference was 0.07 crossings per 100.
- The 192 and 180 recovered crossings match the paper's table for both trackers.
