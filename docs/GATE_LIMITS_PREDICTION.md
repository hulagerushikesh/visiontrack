# Do the gate's own limits predict where it costs crossings?

Study S4 of the [paper sprint](PAPER_SPRINT_2027_01.md). Method written
**2026-12-24**, before the prediction was computed.

> **The losses were already known.** This asks whether an explanation holds
> together, using results that already exist. It is not a fresh test. A good
> match supports the explanation without proving it. No rule, verdict or
> default changes, whatever comes out.

## Question

The paper explains the gate's cost after the fact: it looks at the pairings
the gate refused. A reviewer can say the reason was fitted to the results. So
this study starts from the other end. It uses only the filter's settings and
the **labelled** boxes, with no detector and no tracker run, and predicts
which cameras should lose the most crossings. Then it compares.

## What the gate allows

The gate refuses a pairing when its distance passes 9.4877. That distance is a
sum of four parts: sideways position, up-and-down position, width-to-height
ratio and height. If only one part changes, it may reach √9.4877 = 3.080
standard deviations.

**Ratio, by hand.** The filter's noise settings for the ratio are 0.01 for how
much it may drift per frame and 0.1 for how noisy a measurement is. They are the
same for every object. The ratio's own speed setting is so small (0.00001) that
the filter in practice assumes the ratio does not change steadily. For that
model the settled variance before a measurement is

P = (q + √(q² + 4qr)) / 2, with q = 0.01² and r = 0.1², so P = 0.00105.

- **A sudden change:** the allowed spread is √(P + r) = 0.105, so the gate
  accepts a jump of up to 3.080 × 0.105 = **0.324**.
- **A steady change:** each frame the filter corrects only P / (P + r) = 9.5% of
  the error. If the ratio keeps changing by *d* a frame, the filter falls behind
  by *d* / 0.095. That passes 0.324 once *d* is about **0.031 a frame**, which is
  0.92 a second at 30 frames a second and 0.46 a second at 15.

| Object | Usual ratio | Sudden change allowed, as a share |
|---|---|---|
| Standing person | 0.41 | 79% |
| Car | 1.5 | 22% |
| Wider vehicle | 2.0 | 16% |

A standing person would have to look almost 80% wider from one frame to the next.
A car changes shape a lot just by turning: one that is 1.8 m wide, 1.5 m tall and
4.5 m long has a ratio of 1.2 from the front and 3.0 from the side.

**Position, from the code.** The position noise grows with box height. A settled
track accepts a sudden jump of about **0.26 box heights**. Steady movement is
followed, because position has a real speed setting. Only changes of speed cause
a lag.

## What was already known

Stated here so nobody has to find it later:

- **The measured loss of every camera**, published between 2026-11-20 and
  2026-12-24 and listed by camera in the
  [camera study](CAMERA_SPREAD_ANALYSIS.md#result-2026-12-24).
- **The refusals themselves** ([record](GATE_MISS_EXPLANATION.md)): ratio was the
  largest part on SVMOT, RoundaboutHD and the motorway. On Urban1 the
  gate without ratio still refused on sideways position.
- **SVMOT with labelled boxes** ([record](SVMOT_LABEL_BOXES_PROTOCOL.md)): the
  whole tracker was run on those labels, and by scene the gate cost 4, 36, 2,
  10, 3 and 16 crossings. That run mixes up vehicles as a real tracker does.
  This study does not. Still, for six of the twelve cameras something close to
  the answer has been seen.
- **The sudden-jump limits**, worked out on 2026-12-23 for the sprint plan.

A search of the public records and the owner's local folders found no earlier
measure of how often the labelled boxes alone break the limits. The steady-change
limit had not been worked out either.

## Method

1. **Follow each labelled vehicle with the library's own filter.** Every box is
   the vehicle's own label, so there are no detector errors and no mix-ups. The
   filter predicts through frames with no label. It starts again after a gap of
   more than 30 frames, when the tracker would have dropped the track.
2. **Mark a refusal** when the label is further than 9.4877 from the prediction
   *and* the two boxes still overlap by at least 0.3. Below that overlap the
   tracker would refuse the pairing without a gate as well. The filter is then
   updated with the label anyway.
3. **Flag a crossing** if its vehicle has a refusal in the second up to and
   including the crossing: 15 frames on RoundaboutHD and 30 elsewhere, the
   look-back of the earlier explanation.
4. **The prediction** for a camera is the share of its reference crossings that
   are flagged. The predicted order is saved and committed **before** it is
   compared with anything.

The cameras, lines and reference crossings are those of the four published
tests: 12 cameras and 1,575 crossings.

## Two comparisons, with readings fixed now

**1. Between cameras.** The rank correlation, over the 12 cameras, between the
predicted share and the measured drop in missed crossings per 100. It **holds**
if the correlation is positive and shuffling the cameras gives one at least as
strong less than 5% of the time.

**2. Between crossings of the same camera.** A crossing counts as *recovered* if
the gate-on tracker missed it and the gate-off tracker found it. Are recovered
crossings flagged more often than the others at the same camera? It **holds** if
they are, and shuffling the flags within each camera gives a difference that
large less than 5% of the time (two-sided, computed exactly). This one cannot be
explained by one camera being harder than another.

| Outcome | Reading |
|---|---|
| Both hold | **The limits predict the loss** |
| One holds | **The limits predict the loss in part** |
| Neither holds | **The limits do not predict the loss** |

**Also reported, whatever they show:**

- The correlation over the nine sites.
- The share of all labelled vehicle-frames refused, as a second prediction.
- Which part was the largest in the flagged crossings.
- **A check on the check:** crossings missed with the gate on *and* off are hard
  for some other reason. If they are flagged as often as the recovered ones, the
  flag marks hard vehicles, not the gate's work.

## Expected weak points

- **Labels are smoother than detections.** The gate sees detector boxes, which
  jitter. The prediction leaves that out, so it should come out too low,
  mostly where vehicles are small. Urban1 is the likely miss.
- **Twelve cameras are few.** Only a strong pattern can pass.
- **A flag is not a miss.** A refused vehicle can be picked up again before the
  line. The share flagged should be larger than the share lost.
- **Some labels began as machine output** (SVMOT and RoundaboutHD), so they carry
  some detector behaviour.

Runner:
[`experiments/gate_limits.py`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/gate_limits.py).

## Result (2026-12-24)

**Reading: the limits predict the loss in part.** They do not tell which cameras
lose the most. Within a camera, they do tell which crossings are lost.

| Comparison | Result | Holds? |
|---|---|---|
| Between the 12 cameras | rank correlation **0.17**; shuffling gives one as strong 59% of the time | **No** |
| Between crossings of the same camera | **140 of 201** recovered crossings were flagged, against 111 if the two were unrelated; odds 2.8 times higher, about 1 chance in 8 million | **Yes** |

The prediction was committed before the comparison ran, in the order shown.

| Predicted order | Flagged per 100 crossings | Measured drop in missed crossings per 100 | Recovered crossings that were flagged |
|---|---:|---:|---:|
| RoundaboutHD c001 | 99.2 | 22.8 | 30 of 30 |
| GRAM-RTM M-30-HD | 98.7 | 0.0 | none recovered |
| RoundaboutHD c003 | 92.9 | 3.6 | 1 of 1 |
| RoundaboutHD c004 | 75.5 | 19.1 | 20 of 23 |
| SVMOT scene 2 | 65.3 | 20.7 | 43 of 46 |
| SVMOT scene 6 | 43.3 | 25.4 | 16 of 17 |
| SVMOT scene 4 | 41.2 | 8.5 | 13 of 14 |
| SVMOT scene 1 | 40.0 | 4.0 | 1 of 2 |
| GRAM-RTM Urban1 | 32.4 | 21.0 | 13 of 58 |
| SVMOT scene 3 | 15.0 | 5.0 | 1 of 1 |
| SVMOT scene 5 | 9.4 | 6.2 | 2 of 2 |
| GRAM-RTM M-30 | 1.1 | 2.3 | 0 of 7 |

The gate-off tracker recovered 201 crossings and lost 9 that the gate-on tracker
had found, which gives the published net gain of 192.

**What the other checks showed:**

- **Ratio is the limit that real vehicles break.** It was the largest part in 776
  of the 811 flagged crossings. No detector was run, so this is mostly how the
  vehicles' own shapes change in the picture. The SVMOT and RoundaboutHD labels
  began as machine output, but M-30-HD was labelled by hand and shows the same.
- **The flag marks the gate's work more than it marks hard vehicles.** Crossings
  missed with the gate on *and* off were flagged about as often as the rest: 79 of
  172, against 72 expected (p = 0.14).
- **Nine sites** give no order either (0.22, p = 0.58). Nor does the share of
  labelled frames refused (−0.04, p = 0.92).

## A look made after the comparison

These two were chosen after seeing the result. They suggest reasons and test
nothing.

**A refusal costs a crossing only if it comes close to the line.** On M-30-HD
almost every vehicle breaks the limit in the second before the line, yet the gate
cost nothing there. Its last refusal came a median of 8 frames before the line, and
only 8% of vehicles were refused on the crossing frame itself. The tracker had
time to pick them up again. A shorter look-back fits better, but the order of the
cameras still does not pass:

| Look-back | Between cameras | Within cameras: odds for recovered | Odds for missed by both |
|---|---|---:|---:|
| One second (the method above) | 0.17, p = 0.59 | 2.8 | 1.4 |
| 10 frames | 0.29, p = 0.35 | 3.5 | 1.5 |
| 3 frames | 0.49, p = 0.11 | 5.3 | 1.4 |
| The crossing frame only | 0.57, p = 0.06 | 5.1 | 1.8 |

With the shorter look-backs, the crossings missed by both are also flagged
somewhat more often than chance (p = 0.04 at 10 frames and 0.02 on the crossing
frame). So part of the link is simply that some vehicles are hard to follow, though
a much smaller part than for the recovered ones.

**The shape explanation fits two data sets and not the third.** On RoundaboutHD
and SVMOT, 127 of 136 recovered crossings were flagged, against 92 expected. On
GRAM-RTM it was 13 of 65, against 19 expected, so the flag says nothing there. Those
vehicles are small, and the earlier record found sideways position behind many of
the Urban1 refusals. The likely cause is the detector's boxes jumping about, which
labels cannot show. That part remains unproven.

## Checks

- The gate-on and gate-off runs were repeated. Every output matched its published
  fingerprint and every count its published total.
- The filter was written a second time, one box part at a time, without the
  library. It gave the same flagged crossings and refused frames on all 12
  cameras.
- SciPy gives the same rank correlation, and 20,000 random draws give the same
  expected count.
- The hand limits agree with the library's filter: 0.3238 and 0.3239 for a sudden
  change, 0.0308 and 0.0309 a frame for a steady one.

## What this changes

- The paper can say that vehicles' own shape changes break the gate, measured
  without a detector, and that this goes with the crossings lost on RoundaboutHD
  and SVMOT.
- It must also say that the limits **do not** predict which camera will suffer, and
  that GRAM-RTM needs another explanation.
- Nobody should use this to decide whether their camera is safe with the gate on.

Records:
[`gate_limits_v1_prediction.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/gate_limits_v1_prediction.json),
[`gate_limits_v1_result.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/gate_limits_v1_result.json)
and
[`gate_limits_v1_exploration.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/gate_limits_v1_exploration.json).
They hold totals only, with no label frames or vehicle IDs.
