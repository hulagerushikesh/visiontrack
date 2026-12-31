# Outline: when a motion gate loses vehicles

**Outline only, 2026-12-18. Not a manuscript, not submitted anywhere.** It
fixes what a short paper on the motion gate would claim, which existing
result supports each claim, and what it would leave out. Writing it changes no
setting, no frozen rule and no published number. The owner decides whether,
when and where it is published.

## Working title

*When Pedestrian-Tuned Motion Gating Fails for Vehicles: A Controlled Study of
Traffic Counting.* This is the title of the fifteenth draft, not yet final. The
earlier one was *A motion gate tuned for pedestrians loses vehicles: frozen
line-crossing tests on fixed traffic cameras.*

## The one-sentence finding

In one ByteTrack-style tracker, the Kalman-filter motion gate (the
Mahalanobis gate) caused missed line crossings on three of four fixed-camera
traffic test sets. On SVMOT it did so even when it was given the labelled
boxes in place of detector output.

## Claims, and the result behind each

| # | Claim | Evidence | Strength |
|---|---|---|---|
| C1 | On fixed traffic cameras, turning the gate off cut missed crossings without adding many false ones, in three of four frozen tests. | [GRAM-RTM](GRAM_RTM_TEST_PROTOCOL.md) 30 → 24 missed of 502; [SVMOT](SVMOT_GATE_TEST_PROTOCOL.md) 23 → 4 of 99; [Urban1](GRAM_RTM_URBAN1_TEST_PROTOCOL.md#result-recorded-2026-11-30) 169 → 112 of 272 | Frozen rules, byte-identical repeat runs |
| C2 | One test did not support it, and the paper reports it at the same weight. | [RoundaboutHD](REAL_TRAFFIC_EVIDENCE_GATE.md): 69 → 22 missed and 3 → 6 false over 245 crossings, but one camera got worse by one error, which its rule did not allow | Frozen. Counts against C1 |
| C3 | Most of the loss comes from the gate, not from poor detector boxes. | [SVMOT label boxes](SVMOT_LABEL_BOXES_PROTOCOL.md#result-2026-12-17): 76 → 5 missed of 556 with the labelled boxes, a gap of 71 against 82 with our detector | Frozen, with one limit (see L3) |
| C4 | The likely mechanism is that the gate allows too little change for vehicles: in box shape on close, large vehicles, and in sideways position on small, fast ones. | [Gate miss explanation](GATE_MISS_EXPLANATION.md): on SVMOT the width-to-height ratio drove all 19 recovered misses; on Urban1 sideways position drove 23 of 27 for the aspect-free gate | Explanation after the fact, not a test. A [check from labels alone](GATE_LIMITS_PREDICTION.md#result-2026-12-24) supports the shape half on RoundaboutHD and SVMOT, not on GRAM-RTM, and cannot rank cameras |
| C5 | Turning the gate off barely changes pedestrian tracking. | MOT17 val-half: HOTA 47.78 → 47.97 ([record](ASPECT_GATE_DEVELOPMENT.md)) | Development run only |

Extra evidence, reported but not counted in the three-of-four tally:
[16 more SVMOT sequences](SVMOT_EXTRA_SCENES_PROTOCOL.md#result-2026-12-16)
(82 → 19 missed of 457) and the
[second-detector check](GRAM_RTM_SECOND_DETECTOR_PROTOCOL.md#result-2026-12-01)
(the gain shrank from six crossings to one with a smaller detector).
*2026-12-24:* the same smaller detector [on SVMOT and Urban1](HARD_SCENES_SECOND_DETECTOR_PROTOCOL.md#result-2026-12-24)
recovered 108 crossings of 828, against 139 with YOLOX-X. The gain is
[spread over all nine sites](CAMERA_SPREAD_ANALYSIS.md#result-2026-12-24):
12.2 fewer missed crossings per 100, 95% range 5.0 to 19.7, computed after the
results. A [fix that keeps the gate](SCALED_RATIO_EXTRA_SCENES_PROTOCOL.md#result-2026-12-24)
recovered 56 of 63 crossings on the 16 SVMOT sequences, but only 36 of 63 in
replays on GRAM-RTM.
*2026-12-25:* [raising the limit](GATE_WIDTH_PROTOCOL.md#result-2026-12-25) from 9.4877
to 50 recovered 114 of the 129 crossings lost on RoundaboutHD and SVMOT, and no limit
beat having no gate. At [lower frame rates](FRAME_RATE_PROTOCOL.md#result-2026-12-25) on
the 25 SVMOT sequences the gate cost more: 15.3 extra errors per 100 crossings at 30
frames a second, 45.7 at 15 and 67.5 at 10. 5 was not readable.
[Widening the gate to match](SLOW_VIDEO_GATE_PROTOCOL.md#result-2026-12-25) removed that
growth (10.3 and 5.6) but did not beat gate off. Both frame-rate results are in the tenth
draft; the raised limits at 30 frames a second came in with the thirteenth. The eleventh
draft rewrote the related work from full texts: who still uses the gate, what Kornfeld
et al. had already said, and FairMOT's own test, which favours it on pedestrians.

## Sections, one paragraph each in the draft

1. **Introduction.** Line counting depends on keeping one ID for each vehicle.
   The motion gate rejects pairings that look unlikely, and it was tuned on
   pedestrian data.
2. **Related work.** ByteTrack (IoU-only matching), trackers that use the
   Kalman-filter gate, gating studies, and the four datasets, with SVMOT's
   GraphiCon paper cited once it is out.
3. **Method.** One tracker, one setting, a directed line-crossing rule with
   one-to-one event matching, and rules frozen before each test set was
   opened.
4. **Results.** One table of all four tests, with the extra evidence below it.
5. **Why the gate misses.** The refusal breakdown and one figure.
6. **Limits.** L1–L5 below, written up front rather than buried.
7. **Reproduce.** Pinned code, result files and hashes; the datasets stay with
   their publishers.

## Limits the paper states plainly

- **L1.** One tracker and mainly one detector. The second detector shrank the
  benefit. *Narrowed 2026-12-19:* the gate's loss
  [replicated in official ByteTrack](SECOND_TRACKER_PROTOCOL.md#result-2026-12-19)
  (gap 180 against 192), so the limit is now one tracker family. *Narrowed
  2026-12-24:* the loss also [appeared with YOLOX-nano](HARD_SCENES_SECOND_DETECTOR_PROTOCOL.md#result-2026-12-24)
  (108 recovered of 828, against 139), so the limit is now mainly one detector
  family.
- **L2.** Turning traffic at busy junctions is untested. That is where the
  gate is most likely to help, and no source has met our terms. *Fixed
  2026-12-19:* no junction venue was in reach by the 2026-12-18 reading, so
  the paper states this as an open limit.
- **L3.** The label-boxes check gave every box a score of 1.0. *Resolved
  2026-12-18:* rerun with SVMOT's own detection scores, as Mikhail Parshikov
  suggested, the missed crossings were identical
  ([result](SVMOT_SCORES_PROTOCOL.md#result-2026-12-18)).
- **L4.** Fixed cameras over mostly straight roads, with no moving cameras.
- **L5.** C4 explains results that already existed. It is not an independent
  test.

## What the paper does not claim

- That the library default should change. That decision waits on a
  [partner venue](PARTNER_VENUE_BACKUP_RULE.md), and the
  [proposal](DEFAULT_CHANGE_PROPOSAL.md) stays as written.
- That gate off is better for every traffic scene, every detector or every
  tracker.
- Any tracker ranking.

## Before a full draft

1. The owner approves this outline.
2. ~~The SVMOT rerun with original scores (L3).~~ Done 2026-12-18.
3. Draft about six pages from the existing records, with no new runs.
4. The owner chooses where it goes and sends it to the SVMOT author.

## Timeline, set 2026-12-18

**Replaced 2026-12-23** by the [two-week paper sprint](PAPER_SPRINT_2027_01.md),
which adds six short studies and aims for the week of 11 January.

A target, not a promise. The owner posts and submits; nothing is sent to arXiv
or a conference by anyone else.

| When | Step |
|---|---|
| 2026-12-19 | Record the turning-traffic reading. It fixes limit L2. |
| 2026-12-31 | Record whether a partner venue qualified. It fixes what the paper does not claim. |
| Early January 2027 | The owner asks for an arXiv endorsement for computer vision, if needed. |
| 2–15 January | Draft about six two-column pages from the existing records, with no new runs. Cite SVMOT and its GraphiCon paper, as promised to the author on 2026-12-18. **Done early, 2026-12-20:** third draft after a full reread, about four and a half pages; every number checked against the result files; only the GraphiCon citation waits. |
| By about 25 January | The owner reads the draft, with one outside reader if possible. |
| End of January | The owner posts it to arXiv and sends it to the SVMOT author. |
| Spring 2027 | Submit to a traffic-systems conference such as IEEE ITSC, once its 2027 deadline, page limit and preprint rule are confirmed. **Confirmed 2026-12-21:** ITSC 2027 closes on 1 March 2027, expects six pages (eight at most), and does not hide author names. IEEE allows an arXiv copy before submission. Its rules prohibit manuscripts generated by language models, so the current draft needs the owner's decision D1 in the [January plan](PLAN_JANUARY_2027.md#owner-decision-d1-by-2027-01-05) before it can go there. |

Risks outside our control: a slow endorsement. The conference deadline is now
confirmed (1 March 2027) and will not be extended.
