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
