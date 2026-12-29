# Gate paper: fact sheet for the rewrite

Prepared 2026-12-22 for **Path 1** of decision D1 in the
[January plan](PLAN_JANUARY_2027.md#owner-decision-d1-by-2027-01-05), where the
owner rewrites [the paper](https://github.com/hulagerushikesh/visiontrack/blob/main/paper/visiontrack-gate.tex) in their own words.
It lists, section by section, the facts and numbers the paper rests on, each
with the record it comes from. **Entries are short notes, not paper
sentences**, so the wording in the paper is the owner's own. Where a note still
reads like a sentence, rephrase it rather than copy it.

Every number below was checked against its record on 2026-12-22. It changes no
rule, default, verdict or published number.

## How to use it

- Write one section at a time from the facts below, without the current draft
  open.
- Keep every number exactly as listed. If a number looks wrong, check the
  record first. A record is corrected before the paper is, never the other way
  round.
- Under the ITSC rule, AI may only check grammar and spelling. Claude also
  checks each number against the records after a section is written. Claude
  does not suggest wording.
- The tables, the two figures and the bibliography entries are built from the
  records and code, so they stay as they are.
- **One wording to keep right while rewriting** is listed at the end.

## Title

- Main finding: the gate was tuned for pedestrians and loses vehicles.
- Method words: pre-registered; line-crossing tests; fixed traffic cameras.

## Abstract: what it must contain

- The gate: Kalman-filter motion gate; Mahalanobis distance; fixed chi-square
  limit; designed with pedestrian video in mind.
- The question: does it help or harm vehicle counting on fixed traffic cameras?
- The method: one ByteTrack-style tracker; only the gate switched off; directed
  line crossings counted against human-labelled trajectories; rules frozen
  before each run (corrected 2026-12-23; see section 3).
- The four results (missed crossings, gate on → off):
  - GRAM-RTM motorway: 30 → 24.
  - SVMOT: 23 → 4.
  - GRAM-RTM Urban1: 169 → 112.
  - The first three were within the false-count allowance and supported.
  - RoundaboutHD: 69 → 22, but one camera gained one error and its rule
    allowed none. Not supported.
- Labelled boxes instead of detector output on SVMOT: the gate still added
  71 missed crossings of 556, with uniform and with original scores alike.
- Official ByteTrack code, with the gate added through its own unused
  function: it cost 180 crossings across the four sets, against 192 in
  VisionTrack, in the same direction on every set.
- Size over all the data: 192 of 1,575 crossings, 12.2 per 100, with a 95% range
  over nine sites of 5.0 to 19.7. Say that it was computed after the results.
- Smaller detector on SVMOT and Urban1: 108 of 828 recovered, against 139.
- Why: the refusals point to shape change and to small, fast vehicles.
  - A fixed aspect-ratio noise does not allow for shape change.
  - A height-scaled position noise does not allow for small, fast vehicles.
- MOT17 pedestrians: negligible change.
- Limits: one tracker family; mainly one detector family; mostly straight roads;
  turning traffic at junctions untested.

## 1. Introduction

- Fixed-camera counting = a tracked vehicle crossing a virtual line.
- Missed crossing = a vehicle never counted. So: track survival across the
  line > identity scores.
- SORT [bewley2016sort] predicts each track with a Kalman filter.
- DeepSORT [wojke2017deepsort] added the gate. It forbids a pairing when the
  squared Mahalanobis distance exceeds the 95% chi-square quantile. Trackers
  that follow its design can inherit it, as VisionTrack did.
- ByteTrack [zhang2022bytetrack] associates by box overlap (IoU) alone.
- The noise settings come from pedestrian benchmarks such as MOT16
  [milan2016mot16], where boxes are upright and change shape slowly.
- Vehicles near a traffic camera grow, shrink and change aspect ratio quickly.
- The question: in a ByteTrack-style tracker, does turning the gate off change
  how many vehicle crossings are missed?
- Eight contributions:
  1. Four frozen tests. Each froze its line, matching rule and decision rule
     before its run. Three support gate off and one does not; all
     four are reported at equal weight.
  2. A repeat with a much smaller detector.
  3. A replication in the official ByteTrack code.
  4. A labelled-box check with uniform and with original scores.
  5. A decomposition of the gate's refusals.
  6. Two repairs that keep the gate: a scaled shape allowance, and wider limits.
  7. A test at lower frame rates, with the gate as usual and widened to match.
  8. Released code, per-sequence results and hashes; the datasets stay with
     their publishers.
- Not claimed: that the gate should be removed from every tracker, or that
  VisionTrack ranks above any other tracker.

## 2. Related work

Source for the search and the gate papers:
[vehicle gate literature check](VEHICLE_GATE_LITERATURE_CHECK.md).

- **DeepSORT** [wojke2017deepsort]: appearance plus a Mahalanobis gate. The
  eight-dimensional state is box centre, aspect ratio and height, plus their
  velocities.
- **ByteTrack** [zhang2022bytetrack]:
  - no appearance and no gate;
  - matches low-score detections in a second stage;
  - its official code contains a gate function the tracker never calls.
- **OC-SORT** [cao2023ocsort] and **BoT-SORT** [aharon2022botsort]: revise the
  motion model for occlusion and camera motion.
  - BoT-SORT swaps aspect ratio for width and changes the noise at the same
    time. It reports the two only together, on pedestrians.
  - Its code also has an uncalled gate function.
- **Effect on VisionTrack:** keeping the gate by default departs from both
  reference implementations.
- **ARC-SORT** [arcsort], a 2026 preprint on sports video: the only comparison
  found that switches the gate by itself. A hard gate lowered the tracking score at every
  threshold tried.
- **Liu et al., AI City 2020** [liu2020counting]:
  - raised the DeepSORT limit from 9.4877 to 50 and added a fixed covariance
    term;
  - reason given: vehicle speed changes sharply at intersections;
  - no comparison with the gate off. Checked in the CVF PDF, sections 3 and 4,
    on 2026-12-20.
- **Lu et al., AI City 2021** [lu2021counting], from an overlapping team (read in full
  2026-12-28):
  - keeps the DeepSORT gate and a similar added term; states no limit;
  - calls a fixed limit hard to set, because vehicle speed changes sharply;
  - its worry is the *opposite* of ours: the distance can become too small when a
    vehicle accelerates;
  - no comparison with the gate off, and none of the added term by itself.
- **GIAOTracker** [du2021giaotracker]: noise scaled by detection confidence, on
  drone video.
- **UncertaintyTrack** [lee2024uncertaintytrack]: the detector's own
  uncertainty replaces the fixed noise, on road scenes; the effect was about
  neutral.
- **FastTracker** [hashempoor2025fasttracker]:
  - occlusion-aware re-identification and road-structure-aware track
    refinement;
  - releases an urban CCTV benchmark;
  - no gate on/off comparison in the parts read. The arXiv abstract and v5 HTML
    were read in part.
- **Kornfeld et al.** [kornfeld2024kalman]:
  - Kalman state in world coordinates, mapped to image boxes through the
    measurement model;
  - association in physical space;
  - full text searched 2026-12-23: squared Mahalanobis gate in world
    coordinates; SORT's static aspect ratio named as a pedestrian assumption; no
    gate on/off comparison found. Read in full 2026-12-25: the test compares position
    error on one reference vehicle.
  - **So the idea that pedestrian shape assumptions may not suit vehicles is theirs.**
    What we add is the cost in counted vehicles.
- **Who still uses the gate** (code read 2026-12-25): DeepSORT, JDE [wang2020jde],
  FairMOT [zhang2021fairmot] and StrongSORT [du2023strongsort].
  - All four apply it by default, at 9.4877, in the appearance stage only.
  - NVIDIA's DeepStream 9.2 [nvidia2026nvtracker] lists the limit; its default is unset.
- **FairMOT's own test** (Table 7), on pedestrians, *points the other way*:
  - appearance only: IDF1 70.3, 435 ID switches;
  - appearance plus the Kalman filter: 71.8 and 342.
  - The Kalman step adds the gate **and** a small motion cost, so it does not isolate
    the gate.
- **The search:** about 32 web searches, the issue trackers of nine tracker
  code bases, and the papers above.
  - It found no published test on image boxes that switches the gate off for
    vehicles with all else fixed.
  - Some publishers blocked automated reading, so a small study in a transport
    journal could have been missed.
  - The claim is only "we found none".
- **Counting evaluation:**
  - CLEAR MOT [bernardin2008clear] and HOTA [luiten2021hota] score identity on
    every frame.
  - The AI City counting track [naphade2021aicity] scores movement counts over
    time windows.
  - This paper scores single crossing events one-to-one, so an extra count
    cannot cancel a miss.
- **Datasets:** GRAM-RTM [guerrero2013gram], SVMOT [parshikov2026svmot,
  parshikov2026graphicon] and RoundaboutHD [lin2025roundabouthd]. All are fixed
  cameras with human-checked vehicle labels.

**Table I (test sets):**

| Test set | Frames | Detections | Decision unit | Record |
|---|---|---|---|---|
| GRAM-RTM motorway, 2 seq. | 16,910 | YOLOX-X | sequence | [GRAM-RTM protocol](GRAM_RTM_TEST_PROTOCOL.md) |
| GRAM-RTM Urban1 | 23,435 | YOLOX-X | block of frames | [Urban1 protocol](GRAM_RTM_URBAN1_TEST_PROTOCOL.md) |
| SVMOT, 2 scenes, 9 seq. | 8,250 | YOLOX-X | sequence | [SVMOT protocol](SVMOT_GATE_TEST_PROTOCOL.md) |
| RoundaboutHD, 3 cameras | 27,000 | YOLOv12x, supplied | camera | [real-traffic evidence gate](REAL_TRAFFIC_EVIDENCE_GATE.md) |

The motorway figure is M-30 (7,520 frames) plus M-30-HD (9,390). RoundaboutHD
is three cameras of 9,000 frames each.

## 3. Method

Source: the four test protocols above, and the
[aspect-free gate record](ASPECT_GATE_DEVELOPMENT.md).

- **Tracker:**
  - VisionTrack, open source, ByteTrack-style.
  - Built from first principles in Python with NumPy, to understand each part:
    its own Kalman filter, Hungarian assignment and two-stage association, with
    no tracking library. The filter follows DeepSORT's design, not its code.
  - Constant-velocity Kalman filter over centre (x, y), aspect ratio a and
    height h, as in DeepSORT.
  - First stage: detections scoring 0.5 or more are matched by IoU and through
    the gate.
  - Second stage: detections scoring 0.1 to 0.5 continue a confirmed track by
    IoU alone, with no gate.
  - A new track needs a score of 0.6.
  - The gate refuses a pairing when the squared Mahalanobis distance over
    (x, y, a, h) exceeds 9.4877, the 95% chi-square quantile for 4 degrees of
    freedom.
  - Aspect noise is a fixed 0.1 in absolute units; position and height noise
    scale with box height.
- **Variants:**
  - Gate on is the default.
  - Gate off skips only the gate test; everything else is unchanged.
  - Aspect-free gate: drops a from the gate, leaving 3 degrees of freedom and a
    limit of 7.8147. It was first tried on short SVMOT clips and then developed
    on RoundaboutHD, so only its GRAM-RTM results are fully fresh (corrected
    2026-12-23).
- **Detections:**
  - GRAM-RTM and SVMOT: one pinned YOLOX-X [ge2021yolox] at 640-pixel input,
    confidence floor 0.1, the four COCO vehicle classes.
  - RoundaboutHD: the archive's own raw detector output for every frame, used
    unchanged (scores from 0.30, about 21 boxes per frame). The dataset's
    README names the detector as YOLOv12x (added 2026-12-28).
  - RoundaboutHD's labels were corrected by the publisher on 2026-12-11. Every
    count was repeated on them and none changed
    ([record](ROUNDABOUTHD_CORRECTED_LABELS_PROTOCOL.md)).
  - RoundaboutHD's labels were made by correcting detector proposals, so the
    detections and the reference may share box errors. This affects both
    variants equally.
- **Counting:**
  - One directed line per sequence or camera, placed by a fixed rule or by hand
    on a camera-view image before any tracker output was seen.
  - A crossing is a change of side of the box centre between adjacent frames of
    one track ID.
  - GRAM-RTM, SVMOT and Urban1 cancel a crossing reversed within one second;
    RoundaboutHD uses the plain rule.
  - Reference crossings come from the labelled trajectories through the same
    rule.
  - Predicted and reference crossings in the same direction are matched
    one-to-one within a fixed window of frames and pixels. An unmatched
    prediction is false; an unmatched reference is missed.
- **Decision rule**, fixed before each run. "Supported" means all of these:
  - pooled missed crossings fall;
  - pooled false crossings rise by no more than 2, or 10% of the pooled gain in
    correct crossings, whichever is larger;
  - no unit's total errors (false plus missed) rise by more than a fixed amount.
- **The amount per test:**
  - GRAM-RTM and SVMOT: no sequence by more than 2.
  - Urban1: no block of frames by more than 2.
  - RoundaboutHD: no camera by any amount, the strictest of the four.
  - SVMOT and Urban1 also cap the rise in pooled ID switches at 10%.
- **Pre-registration and repeats:**
  - Each protocol was committed to the public repository before its run, so the
    history dates every rule.
  - Every variant ran twice per sequence, and both runs gave byte-identical
    output.
- **What had been seen before** (added 2026-12-23,
  [correction](SVMOT_GATE_TEST_PROTOCOL.md#correction-2026-12-23)):
  - Rules came before each run, not always before any look at the data.
  - RoundaboutHD's fourth camera, c002, showed the effect first: 53 → 6 missed
    of 93. It is not one of the three tested cameras.
  - SVMOT: 1,058 of 8,250 test frames, from eight of nine sequences, none after
    frame 300, opened a week before the rules.
  - SVMOT after frame 300: 16 → 1 missed of 74, false 0 → 0 (split made after
    the result).
  - GRAM-RTM and Urban1: only label completeness had been checked.
  - Aspect-free gate: first tried on short SVMOT clips, then developed on
    RoundaboutHD. Only its GRAM-RTM results are fully fresh.

## 4. Results

**Table II (frozen tests, gate on → off):**

| Test set | Reference | Missed | False | Verdict | Record |
|---|---|---|---|---|---|
| GRAM-RTM M-30, M-30-HD | 502 | 30 → 24 | 2 → 1 | Supported | [GRAM-RTM protocol](GRAM_RTM_TEST_PROTOCOL.md) |
| SVMOT, 2 test scenes | 99 | 23 → 4 | 2 → 2 | Supported | [SVMOT protocol](SVMOT_GATE_TEST_PROTOCOL.md) |
| GRAM-RTM Urban1 | 272 | 169 → 112 | 8 → 13 | Supported | [Urban1 protocol](GRAM_RTM_URBAN1_TEST_PROTOCOL.md) |
| RoundaboutHD, 3 cameras | 245 | 69 → 22 | 3 → 6 | Not supported | [real-traffic evidence gate](REAL_TRAFFIC_EVIDENCE_GATE.md) |

- **Motorway:** six crossings recovered, all on M-30; M-30-HD unchanged.
- **SVMOT test scenes:**
  - 19 of 23 missed crossings recovered; 17 of the 19 are in scene 6.
  - ID switches 583 → 244.
- **Urban1, a dense two-way street:**
  - 57 crossings recovered.
  - False crossings up 5, inside the allowance of 5.7.
  - ID switches 2,694 → 2,212.
- **RoundaboutHD:**
  - Pooled misses 69 → 22, and false crossings up 3, inside the allowance.
  - But camera c003 went from 5 to 6 total errors with an allowance of 0, so
    the result is not supported.
  - Cause: one track's box centre crossed the line three times within ten
    frames. That is a weakness of the counter, which the gate change exposed.
  - The gains come from c001 and c004, which have long, fast arms close to the
    camera.

**Table III (total errors per unit, gate on → off):**

| Test set (allowed rise) | Errors per unit |
|---|---|
| GRAM-RTM motorway (≤2) | M-30 20→13; M-30-HD 12→12 |
| SVMOT scene 5 (≤2) | 2→0, 3→2, 1→1, 0→0 |
| SVMOT scene 6 (≤2) | 5→0, 5→0, 6→0, 1→0, 2→3 |
| Urban1 blocks (≤2) | 37→32, 33→24, 35→24, 33→21, 39→24 |
| RoundaboutHD (0) | c001 33→7; c003 5→6; c004 34→15 |

- Of the 19 units, 14 improved, 3 were unchanged and 2 got worse by one error:
  - one SVMOT sequence, inside its allowance of 2;
  - RoundaboutHD c003, where the allowance was 0.
- **Supporting evidence only, not counted:**
  - **SVMOT extra scenes** ([protocol](SVMOT_EXTRA_SCENES_PROTOCOL.md)):
    16 sequences from four other scenes, 457 crossings. Misses 82 → 19; false
    5 → 2. Not counted: SVMOT was re-chosen after its first result was known.
  - **Second detector** ([protocol](GRAM_RTM_SECOND_DETECTOR_PROTOCOL.md)):
    YOLOX-nano on the motorway pair. Gate off was supported again, but the gain
    shrank from 6 to 1, so the size of the effect depends on the detector.
  - **Second detector on the hard scenes, Table V** ([protocol](HARD_SCENES_SECOND_DETECTOR_PROTOCOL.md#result-2026-12-24)):
    YOLOX-nano on SVMOT (25 sequences) and Urban1, 828 crossings.
    - Gate off supported on all three sets. Misses 489 → 381, so 108 recovered.
      With YOLOX-X: 274 → 135, so 139.
    - Split: Urban1 63 (YOLOX-X 57); SVMOT 45 (YOLOX-X 82). Quote both.
    - False crossings 34 → 28; ID switches 1,708 → 801.
    - Nano misses far more overall. Gate off removed 22% of its misses, against
      51% of YOLOX-X's.
    - The rules allow the abstract to say the cost appeared with both detectors
      on the hard scenes, if both gains are given.
    - Not a new venue: all these videos had been used before.
- **Spread over cameras, Table IV** ([record](CAMERA_SPREAD_ANALYSIS.md#result-2026-12-24), made after the results):
  - 12 cameras; 9 sites, with RoundaboutHD's three cameras as one and the two
    motorway sequences as one. 1,575 crossings, 192 recovered.
  - Drop in missed crossings per 100, 95% range: cameras 12.2 (5.7 to 18.8);
    sites 12.2 (5.0 to 19.7); sites with equal weight 12.4 (5.4 to 19.3).
  - Drop in false plus missed: cameras 11.9 (5.9 to 18.2); sites 11.9 (5.3 to
    18.9); equal weight 12.7 (6.7 to 18.8).
  - Missed: 11 of 12 cameras better, M-30-HD tied. Total errors: 10 better,
    M-30-HD tied, c003 worse. Sites: 9 of 9 better on both.
  - Uneven: Urban1 and SVMOT scene 2 give 103 of the 192. Without them 8.2 (2.4
    to 18.0). At three SVMOT sites the gain is one or two crossings.
  - Method: whole units drawn with repeats, 100,000 times; Student-t range for
    equal weight. Six of the nine sites come from one publisher.
- **Line placement** (fixed in advance, [GRAM-RTM protocol](GRAM_RTM_TEST_PROTOCOL.md)):
  - Sensitivity lines at 40% and 60% of the frame height.
  - Pooled misses 36 → 33 at 40%, and 38 → 30 at 60%.
  - The direction did not depend on the line.
- **Aspect-free gate, with YOLOX-X:**
  - SVMOT test scenes: 4 misses, the same as gate off, but 2 more false
    crossings.
  - Motorway: none of the 6 recovered.
  - Urban1: 26 of gate off's 57 recovered (143 missed against 112).
  - SVMOT extra scenes: 33 missed against 19.
  - Frozen verdicts: supported on SVMOT; "no harm" on GRAM-RTM and Urban1.
- **Pedestrians** ([record](ASPECT_GATE_DEVELOPMENT.md)): MOT17 validation
  half, public detections. HOTA 47.78 → 47.97; ID switches 190 → 185.
  Negligible.

## 5. A second implementation

Source: [second-tracker protocol](SECOND_TRACKER_PROTOCOL.md).

- **Purpose:** to test whether the loss belongs to the gate or to VisionTrack's
  code.
- **Setup:**
  - The official ByteTrack code at a pinned commit. Its matching module has a
    Mahalanobis gate function the tracker never calls.
  - Gate off is the published code.
  - Gate on adds one call to that function in the first association and in the
    association for unconfirmed tracks, the same places VisionTrack gates.
  - ByteTrack's own Kalman filter and published MOT17 settings, on the same
    saved detections, lines and matching.
  - Rules frozen before the run.
  - SVMOT here covers all 25 sequences, including the 16 supporting ones.

**Table VI (missed crossings, ByteTrack gate on → off):**

| Test set (reference) | ByteTrack | Gap | VisionTrack gap |
|---|---|---|---|
| GRAM-RTM motorway (502) | 11 → 7 | 4 | 6 |
| GRAM-RTM Urban1 (272) | 138 → 67 | 71 | 57 |
| SVMOT, 25 seq. (556) | 91 → 14 | 77 | 82 |
| RoundaboutHD (245) | 32 → 4 | 28 | 47 |
| Pooled (1,575) | 272 → 92 | 180 | 192 |

- 180 is above the frozen replication threshold of 96, and the gap points the
  same way on every set.
- ID switches with the gate removed: Urban1 1,187 → 156; SVMOT 3,651 → 308.
- Published ByteTrack missed fewer crossings than VisionTrack with its gate off
  on every set. The two differ in filter and matching details, and the reason
  was not studied.

## 6. Does the loss need detector errors?

Sources: [label-boxes protocol](SVMOT_LABEL_BOXES_PROTOCOL.md) and
[scores protocol](SVMOT_SCORES_PROTOCOL.md).

- Two possible causes of a miss: a poor detection, or the gate refusing a good
  one.
- **The suggestion came from the SVMOT authors.**
- **Setup:**
  - SVMOT's labelled boxes in place of detector output, on all 25 sequences
    (556 crossings).
  - Identities removed, one shared class, boxes sorted by position.
  - Rules frozen in advance.

**Table VII (missed crossings, SVMOT, 25 sequences):**

| Boxes given to the tracker | Gate on | Gate off | Aspect-free |
|---|---|---|---|
| Our detector (YOLOX-X) | 105 | 23 | 37 |
| Labelled boxes, score 1.0 | 76 | 5 | 12 |
| Labelled boxes, original scores | 76 | 5 | 12 |

- Clean boxes: the gate cost 71, against 82 with the detector.
- No scene reversed. Labelled-box misses, gate on → off, scenes 1 to 6:
  - 5 → 1, 36 → 0, 2 → 0;
  - 12 → 2, 5 → 2, 16 → 0.
- A score of 1.0 on every box bypasses the low-score stage, so the check was
  repeated with the publisher's original scores:
  - 0.68% of those scores fall below 0.5;
  - the low-score stage then made about 1,100 matches and lowered ID switches
    slightly;
  - every missed-crossing count was identical.
- Conclusion: detector errors not needed for most of the loss (this dataset).

## 7. Why the gate refuses vehicles

Source: [gate miss explanation](GATE_MISS_EXPLANATION.md).

- **Method:**
  - The saved detections were replayed through the gate-on tracker.
  - Every pairing that passed the IoU and class tests but failed the gate was
    recorded.
  - The measurement components are independent, so each refusal's distance
    splits exactly into position, aspect-ratio and height parts.
- **SVMOT:**
  - In all 19 recovered crossings, the gate had refused that vehicle on the
    crossing frame itself.
  - Aspect change was the largest part every time, a median of 90% of the
    distance.
  - These were large vehicles close to the camera.
- **Across all refusals,** aspect was the largest part in 73% on SVMOT and 85%
  on GRAM-RTM.
- **What the gate allows** ([record](GATE_LIMITS_PREDICTION.md#what-the-gate-allows)):
  - The aspect noise is the same for every object, so a settled track accepts a
    sudden aspect change of up to 0.32, or a steady one of 0.03 a frame.
  - The sudden limit is 79% of a standing person's ratio (0.41), but 22% of a
    car's (1.5).
  - For position, a sudden jump of about 0.26 box heights.
- **Urban1, aspect-free gate:** 31 more misses than gate off.
  - 27 of the 31 had a refusal in the second before the crossing.
  - In 23, sideways position was the largest part, a median of 94%.
  - In 4, height was the largest part.
  - The other 4 had no refusal on that vehicle.
  - These vehicles were small (a median of 36 pixels tall) and fast for their
    size.
  - Position noise scales with box height, so a small vehicle gets a narrow
    allowance for a sideways jump.
- **Check from labels alone** ([record](GATE_LIMITS_PREDICTION.md#result-2026-12-24)):
  - Each labelled vehicle was followed by the filter alone: no detector, no
    pairing. A crossing is flagged if its vehicle's labels broke the gate in the
    second before it.
  - Method and predicted camera order committed before comparing. The losses were
    already known.
  - **Between cameras it failed:** rank correlation 0.17, p = 0.59. It flagged 99%
    on M-30-HD, where the gate cost none.
  - **Within cameras it held:** gate off recovered 201 crossings (and lost 9, so
    192 net). 140 of the 201 were flagged, against 111 by chance; odds ratio 2.8,
    p about 0.0000001.
  - Missed by both variants: 79 of 172 flagged, 72 by chance, p = 0.14.
  - Aspect was the largest part in 776 of 811 flagged crossings.
  - RoundaboutHD and SVMOT: 127 of 136 flagged. GRAM-RTM: 13 of 65, so no link
    there.
- **Limit:** these explanations came after the tests and are likely reasons,
  not proven ones. Refusal = the gate blocked a pairing; not proof the pairing
  would have won without the gate.

## 8. Discussion: points to make

- **The reference trackers already leave the gate out.**
  - Official ByteTrack and BoT-SORT match by overlap alone, so part of the
    finding is that their authors' choice suits vehicles.
  - Trackers that restore the DeepSORT gate should check what it costs on
    traffic.
  - On MOT17 the gate made no measurable difference here.
- **Refusals fragment tracks.**
  - A refused detection leaves the track on prediction alone, and the refused
    box may start a new track, so one vehicle gets two IDs.
  - Gate off cut ID switches by 18% on Urban1 (2,694 → 2,212) and 58% on the
    SVMOT test scenes (583 → 244).
  - In official ByteTrack the cut is more than 85% on both (Urban1 87%, SVMOT
    92%).
  - Each break near the line: a chance of a miss or a double count.
- **A fix that keeps the gate works on some roads.**
  - The aspect-free gate sits between the two: with labelled boxes on SVMOT it
    missed 12, against 76 with the gate and 5 without; on Urban1, 143 against
    169 and 112.
  - **Scaled aspect noise** (the allowed shape change grows with the box's own
    ratio; one number, 0.3):
    - chosen on RoundaboutHD and the SVMOT test after their tests: 109 of the 126
      crossings gate off gains ([record](VEHICLE_MOTION_SETTINGS_DEVELOPMENT.md));
    - then rules fixed in advance on the 16 further SVMOT sequences, new to the
      fix: **56 of 63**, 3 false crossings (gate on 5, gate off 2), 848 ID switches
      (2,220 and 570)
      ([result](SCALED_RATIO_EXTRA_SCENES_PROTOCOL.md#result-2026-12-24));
    - the bar was half, and low: dropping the aspect term had already given 49;
    - with YOLOX-nano boxes: 20 of 31, but 13 false crossings against 10;
    - in replays on GRAM-RTM: 35 of 57 on Urban1 and 1 of 6 on the motorway, so 36
      of 63;
    - gate off had fewer total errors: 21 against 29 on the 16 sequences, 150
      against 177 on GRAM-RTM. On the three RoundaboutHD test cameras they tied
      at 28.
  - **A minimum position allowance in pixels:** tried in development only; no
    crossing changed.
- **Raising the limit recovers most of the loss, not all of it**
  ([result](GATE_WIDTH_PROTOCOL.md#result-2026-12-25)). In the paper since the
  thirteenth draft.
  - RoundaboutHD (3 cameras) and SVMOT (25 sequences), 801 crossings. Gate off
    gains 129.
  - Recovered at 13.28, 18.47 and 50: 32, 71 and **114** (25%, 55%, 88%).
  - Total errors from 9.4877 to no gate: 184, 154, 114, 70, 55. No limit beat no
    gate.
  - The sets differ: at 18.47, 38 of 47 on RoundaboutHD but 33 of 82 on SVMOT.
  - Rules fixed before the run, but on data already used, with both ends known. Give
    the whole curve and recommend no value.
  - 50 is Liu et al.'s number only. They also added a fixed term to the uncertainty.
- **At lower frame rates the gate costs more**
  ([result](FRAME_RATE_PROTOCOL.md#result-2026-12-25)). In the paper since the ninth draft.
  - SVMOT, 25 sequences, 30 frames a second thinned to 15, 10 and 5. Every starting
    frame ran, and the labelled crossings were recounted.
  - Extra errors with the gate, per 100 labelled crossings: 15.3 at 30, **45.7** at 15,
    **67.5** at 10.
  - Crossings counted correctly, gate on and off: 81% and 96% at 30, 49% and 94% at
    15, 23% and 90% at 10.
  - 5 is **not readable**: 37% correct even with the gate off. Say so in the same
    sentence as the result.
  - Same reading when the tracker's waiting times are kept in seconds: 40.6 and 65.6.
  - The aspect-free gate brings back 83%, 19% and 13% of the gain at 30, 15 and 10.
  - All six scenes cost more at 15 and at 10 than at 30.
  - Refusals grow in new tracks (171, 418, 576 per 1,000) and hardly in confirmed ones
    (144, 153, 163). The speed explanation came after the result.
  - Rules fixed before the run. Old footage, thinned; starting frames are repeats, not
    extra evidence. A small November check on three other clips saw no clear growth.
  - Closest work: StableTrack (people only, no counts, gate never switched off alone).
- **Widening the gate for slower video removes that growth, not the whole loss**
  ([result](SLOW_VIDEO_GATE_PROTOCOL.md#result-2026-12-25)). In the paper since the tenth
  draft.
  - Same videos at 15 and 10 frames a second, two fixed ways to widen, nothing tuned.
  - Extra errors per 100 crossings: usual gate 45.7 and 67.5. Filter told the time that
    passed: 21.0 and 25.1. Limit times the square of the gap: **10.3 and 5.6**.
  - Correct at 10: 23% usual gate, 68% timed, 84% wide, 90% gate off (93% with the timed
    filter and no gate).
  - So the growth in S6 came from settings that were not adjusted. Say this wherever the
    45.7 and 67.5 appear.
  - The wide gate refuses little: 53 per 1,000 pairings for new tracks at 10, against 171
    at 30. Always say so beside its low cost.
  - The timed gate at 15 is only just over the bar (21.0 against 20.3).
  - Designed after seeing the slower-video result, on the same vehicles.
- **Removing the gate can expose the counter.**
  - The RoundaboutHD failure was one wobbling track, and RoundaboutHD was the
    only test with the plain counter.
  - Advice: pair gate off with a counter that cancels quick reversals or needs a
    few frames on the new side.
- **Freezing the rules mattered.**
  - RoundaboutHD allowed no camera to worsen at all. With "no more than two", as
    on the other tests, it would have passed, but it is reported as frozen.
  - Fixed rules turned the replication and the clean-box check into yes-or-no
    questions.

## 9. Limitations

- **One tracker family, mainly one detector family.**
  - The ByteTrack replication shares VisionTrack's design and data, and the
    gate's placement in it was our choice.
  - The two detectors are sizes of one model and differ in input size too, so
    neither can be blamed alone for the smaller gain. Other tracker and detector
    designs are untested.
- **No turning traffic.**
  - All views are elevated roads with mostly straight paths. Busy junctions,
    where the gate may help, are untested.
  - A public junction dataset with complete labels and suitable terms was
    requested, and none was available.
- **Fixed cameras only.** Moving, drone and in-vehicle cameras are untested.
- **Labels began with machines.**
  - SVMOT: detector and tracker output, then checked and corrected by people on
    every frame.
  - RoundaboutHD: corrected detector proposals.
  - Leftover errors could favour either variant.
- **Small tests, wide ranges.**
  - Each test has 99 to 502 reference crossings, and its verdict has no
    interval, so a gap as small as the motorway's 6 could be chance.
  - The ranges over sites were added after the results and rest on nine sites,
    so the size of the effect is known only roughly.
- **Usual settings at lower frame rates.** The tracker's allowed error is set per frame,
  as in DeepSORT and ByteTrack. Widening it to match removed the growth in the loss, but
  both ways of widening were chosen after the first result. Thinned video is not a real
  slow camera.
- **Our own rules.** Fixed in advance, but not reviewed by anyone else.
- **Post-hoc mechanism.** Section 7 explains results after the fact; it is not
  an independent test. The check from labels cannot tell which camera will lose
  crossings.

## 10. Conclusion: points to make

- Gate off reduced missed crossings in all four pre-registered tests and met
  the frozen rule in three.
- The gate cost crossings again in the official ByteTrack code, and on SVMOT
  even with labelled boxes.
- Advice: anyone counting vehicles with a DeepSORT-style gate should check
  whether it refuses their vehicles, starting with the aspect-ratio part.
- Open questions: busy junctions, and other tracker families.

## Reproducibility and acknowledgment under Path 1

- **Reproducibility:** where the code, frozen protocols, per-sequence results
  and hashes live; and that datasets come from their publishers.
- **Acknowledgment:** the paper's only AI statement. It then covers only:
  - AI use for developing the code;
  - AI use for checking numbers against the released outputs;
  - light grammar and spelling editing, which ITSC allows.
  - It no longer says the text was drafted by AI.
- **Thanks, if wanted:** for example, the SVMOT authors for the labelled-box
  suggestion. That is the owner's choice.

## One wording to keep right while rewriting

- **The aspect-free gate is said to have "never" done better than gate off.**
  The draft said this in section 4, under "The aspect-free gate", until
  2026-12-23. It is true for every YOLOX-X run.
- **One run is an exception.** With the second detector (YOLOX-nano) on the
  motorway pair, the aspect-free gate missed 25 crossings and gate off missed
  26. The aspect-free gate was preferred there under that protocol's rule
  ([second detector protocol](GRAM_RTM_SECOND_DETECTOR_PROTOCOL.md)).
- **Fix:** limit the claim to YOLOX-X, or mention the one-crossing exception.
