# Why the motion gate misses vehicles on traffic video

Written 2026-11-23 (plan item R1). **This explains results that already
exist. It tests nothing and changes no verdict.** It reuses the GRAM-RTM and
SVMOT detections from the frozen tests, so it is not fresh evidence for or
against changing the default.

## What was done

The saved detections were replayed through the gate-on tracker. Every time
the motion gate refused a pairing that the overlap and class tests would have
allowed, the refusal was recorded and its gate distance was split into four
parts: left-right position, up-down position, width-to-height ratio and
height. The split is exact, because the filter keeps the four parts
independent.

Then, for each reference crossing the gate-on tracker missed, the script
looked for a refusal on that same vehicle in the second before the crossing.
It also recorded the vehicle's speed and box height at the crossing.

**Checks.** The replay reproduced the frozen gate-on output exactly on all 11
sequences, and the same missed crossings: 30 on GRAM-RTM and 23 on SVMOT.

## Findings

![Missed crossings by vehicle size, speed and what the gate refused on](figures/gate-miss-explanation.png)

**SVMOT: the box's shape, not its speed.** Turning the gate off recovered 19
of the 23 missed crossings. In all 19, the gate had refused that vehicle on
the crossing frame itself, and in all 19 the largest part of the refusal was
the change in width-to-height ratio (a median of 90% of the gate distance).
These vehicles were large (a median of 377 pixels tall) and fast (31 pixels
per frame). Relative to their size, though, they moved only about 0.08 box
heights per frame, which is not unusual. The box changed shape more than the
gate allows. Why it did (perspective close to the camera, the detector's box
fit, or something else) was not measured.

**GRAM-RTM: a different and smaller picture.** Turning the gate off recovered
7 of the 30 missed crossings. Those vehicles were small (a median of 47 pixels
tall) and moved more relative to their size (0.16 box heights per frame).
Three refusals were mainly on height, one on up-down position and one on
width-to-height ratio. Two recovered crossings had no refusal on that vehicle
in the second before, so the gate's effect on them was indirect. Eight of the
30 misses had no gate refusal at all; turning the gate off cannot help those.

**Across all refusals,** not only those near missed crossings, the
width-to-height ratio was the largest part in 85% of the 9,077 refusals on
GRAM-RTM and 73% of the 9,984 on SVMOT. That fits the earlier
[RoundaboutHD diagnosis](ASPECT_GATE_DEVELOPMENT.md), where 86–95% of blocked
pairs failed on the ratio, counted slightly differently. That record also
gives a likely reason: the filter allows a fixed ratio change of 0.1, which is
about a quarter of a pedestrian's ratio but only about a twentieth of a car's.

## Limits

- "Largest part" is not the same as "only cause". A refusal shows the gate
  blocked a pairing; it does not prove that pairing would have been chosen
  with the gate off.
- The one-second look-back and the 0.5 overlap used to tie a refusal to a
  vehicle were chosen for this explanation, not frozen beforehand. They do not
  affect any test verdict.
- The GRAM-RTM sample is small (7 recovered crossings), so its pattern is weak.
- Both venues are fixed cameras over mostly straight roads, with one detector.

## Reproduce

```bash
python -m experiments.gate_miss_explanation \
  --gram-root <gram-rtm-intake folder> --svmot-root <svmot-test folder> \
  --output experiments/gate_miss_explanation_v1_result.json \
  --figure docs/figures/gate-miss-explanation.png
```

The run takes about two minutes and under 200 MB of memory. The datasets
stay owner-local; the result file holds only counts, distances, speeds and
sizes.

## Urban1: why the aspect-free gate trails gate off (added 2026-11-30)

December plan item B3. **This explains a result that already exists. It
tests nothing and changes no verdict.** It reuses the saved Urban1 detections
from the [frozen Urban1 test](GRAM_RTM_URBAN1_TEST_PROTOCOL.md#result-recorded-2026-11-30),
so it is not fresh evidence.

On Urban1 the aspect-free gate missed **31 more crossings** than gate off (143
against 112). The saved detections were replayed through the aspect-free-gate
tracker, recording every pairing its gate refused although the overlap and
class tests would have allowed it. Each refusal was split into the three
parts that gate tests: left-right position, up-down position and height. The
replay reproduced the frozen aspect-free and gate-off outputs exactly, and the
same missed counts.

**Findings.**

- **Gate off caught everything the aspect-free gate caught, and 31 more.**
  There was no crossing that only the aspect-free gate caught.
- **For 27 of those 31, the aspect-free gate had refused that vehicle in the
  second before its crossing.** In **23** the largest part of the refusal was
  **left-right position** (a median of 94% of the gate distance); in 4 it was
  height. The other 4 had no refusal on that vehicle, so the gate's effect on
  them was indirect.
- **Across all 11,619 refusals,** left-right position was the largest part in
  86%, height in 13% and up-down position in under 1%. Traffic in this view
  runs left and right.
- **The vehicles involved were small and quick for their size:** a median of
  36 pixels tall, moving 6 pixels per frame, about 0.19 box heights per frame.

**What this suggests.** Removing the width-to-height test fixed the shape
problem found on SVMOT, but the remaining position test still refuses small
vehicles that move fast relative to their size. In this filter the allowed
position change is set in proportion to box height, so a 36-pixel car gets a
narrow allowance for a sideways jump. That fits the GRAM-RTM pattern above,
where the recovered vehicles were also small and quick for their size. Gate
off has no such test, which is why it catches them. It is a likely reason,
not a proven one: a refusal shows the gate blocked a pairing, not that the
pairing would have been chosen without it.

**Limits.** One camera and one detector; the one-second look-back and the 0.5
overlap were chosen for this explanation, not frozen beforehand; the 112
crossings both variants missed are mostly detector-limited (only 30 had any
aspect-free refusal nearby, and gate off has none). The replay took under a
minute and about 360 MB of memory. Only aggregate counts are published; the
per-crossing rows, which carry label frame numbers and IDs, stay owner-local
under the Urban1 terms.

```bash
python -m experiments.urban1_aspect_lag --root <gram-rtm-intake folder> \
  --output experiments/urban1_aspect_lag_v1_result.json
```

## SVMOT with the label boxes (added 2026-12-17)

**This explains a result that already exists and changes no verdict.** The
[label-boxes check](SVMOT_LABEL_BOXES_PROTOCOL.md#result-2026-12-17) reran the
SVMOT comparison with the labelled boxes in place of our detector's, on all 25
sequences. The gate-on tracker still missed 76 of 556 crossings, and gate off
missed 5. The gap was 71, against 82 with our detector.

So on SVMOT, poor detector boxes are not needed to explain most of the loss:
the gate loses vehicles on clean boxes too. That fits the finding above that
the gate allows less change of box shape than these vehicles show, but the
check did not measure why each box was refused, so it does not prove it.

Every box was given a score of 1.0, so the tracker's low-score stage was never
used. The effect of the original scores
[has not been tested](SVMOT_LABEL_BOXES_PROTOCOL.md#limit-added-after-the-run-2026-12-17-every-box-had-the-same-score).

*Added 2026-12-18:* rerunning it with the boxes' original scores gave the same
missed crossings (76, 5 and 12) and the same gap of 71
([result](SVMOT_SCORES_PROTOCOL.md#result-2026-12-18)).
