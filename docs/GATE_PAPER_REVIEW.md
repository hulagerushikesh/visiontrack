# Gate paper: ten objections from a hostile reviewer

Written 2026-12-23, day 1 of the [paper sprint](PAPER_SPRINT_2027_01.md). The
draft was read as a reviewer who wants to reject it, and each claim was checked
against the records, including the owner's local notes.

**Three statements in the draft were wrong.** All three are corrected in the
paper on the same date. No rule, count, verdict or published number changed.

| # | The objection | Is it fair? | What happens now |
|---|---|---|---|
| 1 | "You say the rules were frozen before the data was opened. Were they?" | **Yes, the claim was wrong for SVMOT** | Corrected today |
| 2 | "You say you tested no fix, but your repository shows two" | **Yes, the sentence was wrong** | Corrected today; tested properly in S2, done 2026-12-24 |
| 3 | "RoundaboutHD has four cameras. Where is the fourth?" | **Yes, it was never explained** | Disclosed today |
| 4 | "Your gain nearly vanishes with a second detector" | Yes | S1 |
| 5 | "The reference trackers do not use this gate, so who is affected?" | Partly | Related work, 4 January |
| 6 | "You tested the gate on top of box overlap. DeepSORT uses it with appearance" | Yes, and it stays open | Stated as a limit |
| 7 | "Where are the error bars?" | Yes | S3, answered 2026-12-24 |
| 8 | "Your reason came after the results" | Yes, and the paper says so | S4, answered in part 2026-12-24 |
| 9 | "Why not widen the gate, and what happens at lower frame rates?" | Yes | S5 and S6 |
| 10 | "You call pedestrians unaffected, but you never counted any" | Yes | Wording, 6 January |

**Owner's own objections:** to be added after reading the paper once without
this list. An objection that only a fresh reader sees is worth more than any
above.

## 1. The rules were not always written before the first look

The abstract said the rules were "frozen before each dataset was opened". What
the records show:

| Test | Seen before its rules were frozen |
|---|---|
| RoundaboutHD (c001, c003, c004) | Label files, for completeness, and a view image of each camera. No detection file and no tracker run |
| GRAM-RTM motorway | Label kit, for completeness counts |
| **SVMOT** | **1,058 of 8,250 test frames, with labels and some gate comparisons** |
| GRAM-RTM Urban1 | Label kit, for completeness counts |

SVMOT is the serious one. The [correction](SVMOT_GATE_TEST_PROTOCOL.md#correction-2026-12-23)
gives the clips and splits the result: in the frames nobody had opened, missed
crossings still fell from **16 to 1 of 74**. The conclusion stands. The sentence
did not.

What does hold: GitHub's own push record shows the rules of all four tests
arriving on the public repository before their results. For RoundaboutHD the
gap was six minutes.

**Still the owner's choice:** whether the title keeps "Pre-registered". The
rules were public before each run, so the word is defensible with the new
disclosure next to it. "Frozen-rule" is the safer word.

## 2. Two fixes had already been tried

The discussion said of a scaled shape allowance and a minimum position
allowance: "We did not test either." Both were tried on 30 November, in
[development](VEHICLE_MOTION_SETTINGS_DEVELOPMENT.md). The first recovered 109
of 126 crossings there, but only 35 of 57 on Urban1 and 1 of 6 on the motorway.
The second changed nothing. The paper now gives all of these.

## 3. The fourth RoundaboutHD camera

Camera c002 was used for development. That is where the effect was found:
switching the gate off cut missed crossings from 53 to 6 of 93
([record](REAL_TRAFFIC_EVIDENCE_GATE.md)). It was rightly left out of the test,
but the paper never said so.

The same goes for the first checks of the gate, on 2026-11-14. On three other
short public clips, gate off changed missed crossings from 9 to 9, from 4 to 1
and from 4 to 4 at the original frame rate. They are too small to report as
evidence, and listing them here shows nothing was hidden.

## 4. The second detector

Six crossings became one on the motorway. S1 repeats the check where the gate
cost most. The November checks are a warning. With YOLOX-nano on short SVMOT
clips, gate off changed no count on the two clips where it was tried, and the
aspect-free gate changed none on 12 lines fixed in advance. A small gain, or
none, is a real possibility.

*2026-12-24, answered:* the cost appeared with the small detector too. Gate off
recovered 108 of 828 crossings, against 139 with YOLOX-X, and was supported on all
three sets ([result](HARD_SCENES_SECOND_DETECTOR_PROTOCOL.md#result-2026-12-24)).
The gain roughly halved on SVMOT, so its size still depends on the detector.

## 5. Who still uses the gate

Official ByteTrack and BoT-SORT leave it out, so a reviewer may call this a
problem nobody has. DeepSORT and FairMOT apply it by default. The related work
needs that sentence, with sources read in full first.

*2026-12-25, done in the eleventh draft:* the official DeepSORT, JDE, FairMOT and
StrongSORT code was read. All four apply the gate by default, at 9.4877, in the stage
that matches by appearance. NVIDIA's DeepStream lists the limit but leaves it unset.
The reading also turned up **evidence against us** that the paper had missed. In
FairMOT's own test on pedestrians, adding the Kalman filter to appearance matching cut
ID switches from 435 to 342. That step adds the gate and a small motion cost together,
so it does not isolate the gate. The paper now reports it.

## 6. The gate here is not quite DeepSORT's

DeepSORT uses the gate to stop appearance matches that are too far away.
VisionTrack applies it after box overlap, which already limits distance. So the
gate has less to add here than in DeepSORT, and the result may not carry over.
Testing that needs an appearance model and a new study, so it is **not** in this
sprint. The limits section should say it plainly.

*2026-12-25, done in the eleventh draft:* the limits now say that our results do not
show that an appearance-based tracker can drop the gate.

## 7 to 9. Ranges, reasons, widths and frame rates

These are S3, S4, S5 and S6, as planned. One addition for S6: the question was
already explored on 2026-11-14, on three short clips at 15, 10 and 5 frames a
second. It saw no clear growth in the gate's cost at lower rates. On one clip
the gate cost three crossings at the original 10 frames a second and two or
three at 5. On the other two the change was one crossing at most, in either
direction, and it depended on which frame the sampling started from. So S6 must run every starting frame, and its
protocol must say that this was known.

*2026-12-24, objection 7 answered:* over nine sites the gate cost 12.2 crossings
per 100, with a 95% range of 5.0 to 19.7, and gate off was better at all nine
([result](CAMERA_SPREAD_ANALYSIS.md#result-2026-12-24)). It was computed after the results, so the paper
labels it that way.

*2026-12-24, objection 8 answered in part:* a prediction from the labelled boxes
alone, committed before it was compared, picked out the lost crossings within a
camera (140 of 201 flagged, 111 expected) but could not rank the cameras
([result](GATE_LIMITS_PREDICTION.md#result-2026-12-24)). It also showed that the
shape explanation does not reach GRAM-RTM. The paper now says both. The losses
were known beforehand, so the objection is weaker but not gone.

*2026-12-25, objection 9, first half answered:* widening the gate recovers most of the
loss but not all of it ([result](GATE_WIDTH_PROTOCOL.md#result-2026-12-25)). Of 129
crossings, limits of 13.28, 18.47 and 50 brought back 32, 71 and 114. No limit made
fewer errors than no gate. The data had been used before, so the paper shows the curve
and recommends no value. The second half, lower frame rates, is S6.

*2026-12-25, objection 9, second half answered:* at lower frame rates the gate costs
more, not less ([result](FRAME_RATE_PROTOCOL.md#result-2026-12-25)). Extra errors per
100 crossings rose from 15.3 at 30 frames a second to 45.7 at 15 and 67.5 at 10. At 5 the
tracker fails with or without the gate, so nothing is claimed there. **This opens a new
objection:** "you did not widen the allowed error for slower video." That is true. The
usual settings are per frame, and a scaled version was not tested. The paper must say
so, or test it under its own rules before 4 January. The ninth draft says so.
[Rules for that test](SLOW_VIDEO_GATE_PROTOCOL.md) were written the same day (S7).

*2026-12-25, that objection answered:* the reviewer would have been right
([result](SLOW_VIDEO_GATE_PROTOCOL.md#result-2026-12-25)). Widening the gate to match the
gap removes the growth: 10.3 and 5.6 extra errors per 100 crossings at 15 and 10 frames a
second, against 45.7 and 67.5. The gate still costs vehicles, and no gate is still best.
The ninth draft said "untested". The tenth draft, written the same day, corrects it in the
abstract, the section on lower frame rates, the limits and the conclusion.

## 10. Pedestrians

"Negligible" rests on tracking scores for MOT17, not on counted crossings, and
some of those cameras move. The paper should say the gate made no measurable
difference to *tracking scores*, not that pedestrian counting is unaffected.

*2026-12-25, done:* the ninth draft speaks of tracking scores and says that no
pedestrian crossings were counted.

## The habit that let this through

The SVMOT rules were written from the public records, and those did not mention
the local checks made a week earlier. **From now on, every protocol starts with
a search of the local folders for earlier use of the same data**, and says what
was found. That applies to S1, S2, S5 and S6.
