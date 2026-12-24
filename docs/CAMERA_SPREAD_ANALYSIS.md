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
