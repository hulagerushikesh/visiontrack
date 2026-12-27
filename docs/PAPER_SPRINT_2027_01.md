# Two-week paper sprint: 24 December 2026 to 15 January 2027

Written 2026-12-23. **Goal: the gate paper live on arXiv, and the approved
LinkedIn post up, in the week of 11 to 15 January 2027.** The owner works about
five hours a day, in two roles: researcher and developer.

This replaces the paper dates in the [January plan](PLAN_JANUARY_2027.md) and
the [paper outline](GATE_PAPER_OUTLINE.md#timeline-set-2026-12-18), which aimed
for the end of January with no new runs. It changes no rule, default, verdict or
published number.

## Where the paper is weak today

Read as a reviewer would, the evidence is honest but leaves six easy
objections. The sprint answers them in order of how much damage they could do.

| # | The objection | Study | Answers it with |
|---|---|---|---|
| 1 | "Your gain nearly vanished with a second detector." It fell from six crossings to one on the motorway | **S1** | The small detector on the scenes where the gate cost most |
| 2 | "You found a problem but offer no fix" | **S2** | The scaled-ratio gate, on 16 sequences it has never seen |
| 3 | "Where are the error bars?" | **S3** | Results by camera and by site, with a 95% range |
| 4 | "Your reason came after the results" | **S4** | A calculation of what the gate allows, then a prediction made from labels alone |
| 5 | "Why not simply widen the gate?" | **S5** | Five gate widths, one of them from published work |
| 6 | "Real traffic cameras do not run at 30 frames a second" | **S6** | The same test at 15, 10 and 5 frames a second |

**What the paper can say today:** switching the gate off recovered crossings
on four datasets.

**What it could say after the sprint, if the results hold:** how much the gate
costs per camera, why, on which detectors and frame rates, and which small
change keeps the gate and most of the crossings. If a result goes the other
way, the claim narrows and the paper says so.

## The six studies

Each one is limited to a day. Every rule and prediction is committed before its
run, and every result is reported, whichever way it falls. Every protocol starts
with what had already been seen of its data, after a search of the local folders
as well as the public records
([why](GATE_PAPER_REVIEW.md#the-habit-that-let-this-through)). All six use data
already on the laptop: **no download and no cost.**

### S1. Second detector on the hard scenes (must do)

- **Question:** does the gate's cost survive a much smaller detector where it
  was largest?
- **Data:** SVMOT (25 sequences, 22,700 frames) and Urban1 (23,435 frames),
  with the YOLOX-nano file already used in the
  [motorway check](GRAM_RTM_SECOND_DETECTOR_PROTOCOL.md).
- **Compute:** that check took 6 minutes for 16,910 frames. A 20-frame timing
  comes first here too, because SVMOT's frames are larger.
- **Already known:** on 2026-11-14 this detector ran on short clips of ten of
  these 25 sequences. Gate off changed no count on the two clips where it was
  tried. The aspect-free gate changed none on 12 lines fixed in advance. The
  protocol must say so.
- **Why first:** it is the result most likely to weaken the paper. If the gain
  disappears, the abstract must say the finding depends on the detector.

### S2. A fix that keeps the gate (must do)

- **Question:** does scaling the allowed shape change to the vehicle's own
  ratio recover most of the lost crossings?
- **Known so far:** in [development](VEHICLE_MOTION_SETTINGS_DEVELOPMENT.md) it
  recovered 109 of the 126 crossings that gate off gains. Replays already
  recorded in the
  [count-reliability study](COUNT_RELIABILITY_PART_A_PROTOCOL.md) show 35 of 57
  on Urban1 and 1 of 6 on the motorway, so it is not expected to match gate off
  everywhere.
- **New data for it:** the 16 extra SVMOT sequences (457 crossings). Gate off
  gains 63 there. The fix has not been run on them.
- **Prediction, taken from the
  [frozen protocol](VEHICLE_MOTION_SETTINGS_CONFIRMATION_PROTOCOL.md):** at
  least half of that gain, false crossings within the usual allowance, and ID
  switches no more than 10% above gate on.
- **Limit:** scenes new to this fix, though short clips of two of the 16 were
  opened in November; and not a new dataset. It does not replace the partner
  venue test, which stays paused.
- **Rules written 2026-12-24, five days early:**
  [protocol](SCALED_RATIO_EXTRA_SCENES_PROTOCOL.md). It adds a second look with
  the smaller detector's saved boxes.
- **Done 2026-12-24, six days early:** the prediction is confirmed on these
  sequences. The fix recovered 56 of 63, with 3 false crossings, and gate off
  stays preferred ([result](SCALED_RATIO_EXTRA_SCENES_PROTOCOL.md#result-2026-12-24)).
  In the paper since the eighth draft.

### S3. Results by camera, with a range (must do)

- **Question:** is the effect spread over cameras, or driven by one or two?
- **First look, 2026-12-23, from counts already published:** missed crossings
  fell on 11 of 12 cameras, tied on one and rose on none. The drop is 12.2
  crossings in every 100, with a 95% range of 5.8 to 18.7 when whole cameras
  are resampled.
- **Still to do:** repeat it by site, because cameras on the same road are not
  independent; do the same for total errors, where one RoundaboutHD camera got
  worse; and label it clearly as an analysis made after the results.
- **Done 2026-12-24, three days early:** the effect is **spread**. Gate off was
  better at all nine sites on both measures: 12.2 fewer missed crossings per 100,
  95% range 5.0 to 19.7 ([result](CAMERA_SPREAD_ANALYSIS.md#result-2026-12-24)). The paper has it since the
  sixth draft.

### S4. What the gate allows, and a prediction (should do)

- **First look, 2026-12-23, from the filter's own settings:** once a track has
  settled, the gate accepts a sudden change of about 0.32 in width-to-height
  ratio, whatever the object, when nothing else changes. That is 79% of a
  standing person's ratio (0.41), but 22% of a car's (1.5) and 16% of a wider
  vehicle's (2.0). For position it accepts a jump of about 0.26 box heights.
- **The test:** from the labelled boxes alone, work out how often each camera's
  vehicles would break those limits. Write down the predicted order of the
  cameras, then compare it with the measured loss.
- **Limit:** twelve cameras are few, so only a strong pattern would show.
- **Done 2026-12-24, four days early:** the limits predict the loss **in part**.
  They pick out the lost crossings within a camera, but they cannot rank the
  cameras ([result](GATE_LIMITS_PREDICTION.md#result-2026-12-24)). The planned
  person-against-car figure became one sentence in the paper, to stay within six
  pages. The paper has the result since the seventh draft.

### S5. Gate width (should do)

- **Question:** is the gate itself the problem, or only its limit?
- **Settings, fixed now:** 9.4877 (today), 13.28 (99%), 18.47 (99.9%), 50 (the
  value [Liu et al.](VEHICLE_GATE_LITERATURE_CHECK.md#update-2026-12-20) used
  for vehicles) and no gate.
- **Data:** RoundaboutHD and SVMOT only. GRAM-RTM and Urban1 stay out, because
  their authors agreed to testing, not tuning.
- **Rule:** the paper reports the whole curve and recommends no value from it.
- **Rules written 2026-12-25, six days early**
  ([protocol](GATE_WIDTH_PROTOCOL.md)). They add one group of numbers to read the
  curve by: the share of the lost crossings that each limit brings back. The
  forecast is that 50 brings back 70–90%, so both the limit and the gate matter.
- **Result 2026-12-25: both** ([result](GATE_WIDTH_PROTOCOL.md#result-2026-12-25)).
  Of 129 lost crossings, 13.28 brought back 32, 18.47 brought back 71 and 50 brought
  back 114. No limit beat having no gate (70 errors at best, against 55). It enters
  the paper after Lu et al. has been read.

### S6. Lower frame rates (should do)

- **Question:** does the gate cost more, or start to help, when frames are
  further apart? This one can go either way.
- **Method:** keep every second, third and sixth frame of SVMOT (30 frames a
  second), so the saved detections give 15, 10 and 5. The labelled crossings
  are recounted at each rate. Every starting frame is run, not only the first.
- **Already known:** a small check on 2026-11-14, on three other clips, saw no
  clear growth in the gate's cost at lower rates. On one clip it cost three
  crossings at the original 10 frames a second and two or three at 5. On the
  other two it changed one crossing at most, in either direction.
- **Rules written 2026-12-25** ([protocol](FRAME_RATE_PROTOCOL.md)), nine days early.
  The labels alone suggest a second way to lose vehicles at 10 frames a second: a new
  track does not know a vehicle's speed yet, so the gate may refuse its second box.
  The forecast is that the gate costs more at 15 and 10. At 5 the tracker may fail
  with or without it.
- **Result 2026-12-25: the gate costs more** at 15 and 10 frames a second, and 5 is
  not readable ([result](FRAME_RATE_PROTOCOL.md#result-2026-12-25)). Extra errors per
  100 crossings went from 15.3 at 30 to 45.7 at 15 and 67.5 at 10. With the gate off
  the tracker still counted 90% at 10, against 23% with it.
  In the paper since the ninth draft.
- **The question a reviewer will ask next:** the tracker's allowed error is set per
  frame. Would widening it for slower video remove the loss? That is S7.

### S7. A gate that allows for slower video (added 2026-12-25)

- **Question:** if the gate is widened to match the gap between frames, does it still
  lose vehicles? A "no" would limit our own finding.
- **Why it was added:** S6 left the settings alone, and a reviewer will ask. The owner
  asked for it on 2026-12-25, after S1 to S6 had finished early.
- **Method:** two fixed ways to widen the gate, nothing tuned, on S6's own frames at 15
  and 10 frames a second. The headline uses the one that does best.
- **Rules written 2026-12-25** ([protocol](SLOW_VIDEO_GATE_PROTOCOL.md)). The forecast is
  that the growth goes away with the wider of the two.
- **Run 2026-12-25: "growth gone"**
  ([result](SLOW_VIDEO_GATE_PROTOCOL.md#result-2026-12-25)). Extra errors per 100
  crossings at 15 and 10 frames a second: 45.7 and 67.5 with the usual gate, 21.0 and
  25.1 with the timed one, 10.3 and 5.6 with the wide one. No gate is still best. The
  tenth draft says so, in the abstract too.

**Cut order if time runs short:** S6 first, then S5, then S4. S1, S2 and S3
stay.

**Not in this sprint:** a new dataset, a new detector family, training,
changing the library default, or C++ work.

## New reading that changes the paper

Found on 2026-12-23. Each source is read again in full before it is cited.

- **Kornfeld et al. (2024)**, already cited from its abstract. The
  [full text](https://elib.dlr.de/205301/1/Kalman_filtering_aspects_for_traffic_monitoring.pdf)
  uses a gate of the same kind, in world coordinates. It also says SORT's fixed
  aspect ratio was made for pedestrians and may not suit vehicles. So **that
  idea is not ours**; what we add is measuring what it costs. It does not
  compare the gate on and off. *In the paper since the eleventh draft.*
- **[StableTrack](https://arxiv.org/abs/2511.20418) (2025)** suggests this
  distance can reject correct matches when frames are far apart, and replaces
  it. It tests people only, and never the gate on against off. It is the
  closest work to S6.
- **[Lu et al. (AI City 2021)](https://openaccess.thecvf.com/content/CVPR2021W/AICity/papers/Lu_Robust_and_Online_Vehicle_Counting_at_Crowded_Intersections_CVPRW_2021_paper.pdf)**
  count vehicles at crowded intersections. A search summary on 2026-12-25 says they
  find a fixed gate limit hard to set for vehicles. **The paper itself has not been
  read yet,** because the site refused our reader. Read it before S5 goes into the
  paper.
- **Who still uses the gate.** The original
  [DeepSORT](https://github.com/nwojke/deep_sort) and
  [FairMOT](https://github.com/ifzhang/FairMOT) code apply it by default. A
  sample NVIDIA DeepStream configuration
  [posted on its forum](https://forums.developer.nvidia.com/t/deepsort-reid-is-not-working-in-deepstream6-2/249941)
  sets the same 9.4877, although NVIDIA's documentation appears to leave it
  unset. This shows the finding matters beyond our own tracker. *In the paper since the
  eleventh draft, from the code itself. The forum sample is not cited.*
- **[FairMOT](https://arxiv.org/abs/2004.01888) also tested it.** Found on
  2026-12-25: on pedestrians, adding the gate together with a small motion cost to
  appearance matching cut ID switches from 435 to 342. The paper now reports this
  evidence against us.

## How each day runs

| Block | Time | What it is |
|---|---|---|
| Learn | 1 hour | The one idea the day's study needs, from the course |
| Research | 1.5 hours | Question, prediction, rule, then reading the result |
| Develop | 1.5 hours | Code, tests, the run, and checking the output |
| Write | 1 hour | That day's part of the paper, in the owner's own words |

**Owner:** makes the predictions, writes the short analysis functions, reads
every result, writes the text and sends every message.

**Claude:** protocols for approval, the surrounding code and tests, the runs,
checking every number, the figures and the arXiv files.

## Day by day

As planned on 23 December. Work ran ahead of it, so the days to 8 January now follow
[the newer list](#what-is-left-from-27-december).

| Date | Researcher | Developer | Done when |
|---|---|---|---|
| **Thu 24 Dec** | Read the paper as a hostile reviewer and list ten objections. **Create the arXiv account** | Rerun one finished SVMOT test (about 3 minutes) and match its published counts | Account ready; counts match |
| Fri 25 Dec | Light day: one hour of reading | Rest | |
| **Sat 26 Dec** | S1: write the prediction and freeze the rules | S1: 20-frame timing, then the detector runs on SVMOT and Urban1 | Protocol merged before the comparison runs |
| **Sun 27 Dec** | S1: read the result and decide what the abstract may claim | S3: write the camera and site resampling | S1 recorded; S3 table ready |
| **Mon 28 Dec** | **Send the endorsement request.** S4: work out by hand what a settled track allows | S4: code it, and draw the figure of person against car | Hand and code answers agree |
| **Tue 29 Dec** | S4: write down the predicted camera order, then compare. S2: freeze the rules | S4: count limit-breaking changes in the labels | S4 recorded; S2 protocol merged |
| **Wed 30 Dec** | S2: read the result against its prediction | S2: run the fix on the 16 sequences, twice | S2 recorded |
| **Thu 31 Dec** | S5: predict the curve's shape. Midpoint review: what is the paper's one sentence now? | S5: run five widths | S5 recorded; partner venue reading done |
| Fri 1 Jan | Light day: read the paper slowly | Rest, or catch up | |
| **Sat 2 Jan** | S6: freeze the rules for each frame rate | S6: write and test the frame-skipping step | Protocol merged |
| **Sun 3 Jan** | S6: read the result | S6: run | S6 recorded |
| **Mon 4 Jan** | Finish the related work from full texts | Final tables and figures. **No new experiments after today** | Results frozen |
| **Tue 5 Jan** | Write the introduction and method | Check every number against its record | Half the draft done |
| **Wed 6 Jan** | Write the results, discussion and limits; the abstract last | Build the PDF and fix the layout | Full draft, eight pages at most |
| **Thu 7 Jan** | Send it to one outside reader. Apply the text rule below | Test the arXiv files from a clean folder | Reader has it; files build |
| **Fri 8 Jan** | Final read and corrections | **Owner submits to arXiv** | Submitted |
| Sat 9 – Sun 10 Jan | Update the numbers in the LinkedIn post and slides | Update the site page | Post ready |
| **Mon 11 – Tue 12 Jan** | Answer any arXiv question | Spare time for a late submission | Paper live |
| **Wed 13 Jan** | **Owner posts on LinkedIn**, and sends the paper to the SVMOT author | Watch for questions about the code | Posted |
| Thu 14 – Fri 15 Jan | Answer comments. Spare days | | |

**Progress, 2026-12-23.** Day 1's work was done a day early: the SVMOT test was
rerun and matched every published count and output hash, and the
[hostile review](GATE_PAPER_REVIEW.md) found three wrong statements in the
draft, now corrected. Still open from day 1: the owner's own objections.

**Progress, 2026-12-24.** The arXiv account exists. The owner moved the
endorsement request from 24 to 28 December, so that it goes out with the S1
result in the paper. S1 was started and finished two days early. **The finding
holds**: with the small detector, gate off recovered 108 of 828 crossings, against
139 with YOLOX-X, and was supported on all three sets
([result](HARD_SCENES_SECOND_DETECTOR_PROTOCOL.md#result-2026-12-24)). The paper has
it since the fifth draft, in a section of its own.

**Progress, 2026-12-27.** All seven studies are finished and in the paper, except
S5, which waits for one reading. The endorsement request went out on 25 December.
Two jobs planned for 5 and 7 January are done early:

- **Every number is tied to its record.** A
  [check](https://github.com/hulagerushikesh/visiontrack/blob/main/paper/check_gate_paper_numbers.py)
  works out each result again from the saved files and compares it with the paper.
  All 475 numbers in the text and tables have a source, and none had to be corrected.
  To test the check itself, each number was changed on purpose, 950 changes in all.
  It noticed 933. The 17 it missed are almost all single small digits in tables.
- **The arXiv files are ready to be made at any time.** One command writes a clean
  folder with the paper and its two figures, without our working notes, and the text
  for arXiv's form. The PDF built from it reads the same as ours, word for word.

The check does not see numbers written as words or drawn in the figures, and it cannot
tell whether a sentence explains its number rightly. That still needs a reader.

## What is left, from 27 December

This replaces the rest of the table above. The deadlines have not moved.

| Date | Owner | Claude |
|---|---|---|
| **Sun 27 Dec** | | Number check and arXiv files (done) |
| **Mon 28 Dec** | Read the paper once, without the list of objections, and note every doubt (about an hour) | Fix whatever arXiv's own kind of build shows |
| **Tue 29 Dec** | Ask the friend about endorsing. Open the Lu et al. paper and share the PDF, if it opens | Answer each doubt from the records |
| **Wed 30 Dec** | Explain Tables II, V and VIII aloud, without notes | Add S5 to the paper, if Lu et al. has been read |
| **Thu 31 Dec** | Midpoint: say the paper in one sentence. Start on [D1](#whose-words-the-paper-uses-decision-d1) | Partner-venue reading |
| Fri 1 Jan | Light day | |
| **Sat 2 – Sun 3 Jan** | Write the introduction and method, if Path 1 | Check numbers after each section |
| **Mon 4 Jan** | Choose "Pre-registered" or "Frozen-rule" for the title. No answer on endorsement: ask the backup | Results frozen; final tables and figures |
| **Tue 5 Jan** | **Decide D1.** Write the results and limits, if Path 1 | Layout |
| **Wed 6 Jan** | Discussion and conclusion; the abstract last | Full draft |
| **Thu 7 Jan** | Send it to one outside reader. Apply the text rule below | Run both checks on the final text; make the upload folder |
| **Fri 8 Jan** | Final read, then **submit to arXiv** | Stand by for questions |

From 9 January the dates in the table above stand.

## Dates that cannot slip

- **The endorsement.** Asked for on 25 December. This is the biggest risk, because a
  first-time author cannot submit without it, and people are away until about
  6 January. No answer by 4 January: ask the backup endorser. A friend counts too, if
  arXiv lists them as an endorser.
- **4 January: results frozen.** A study that is unfinished by then goes into a
  later version.
- **8 January: submit.** arXiv's daily cut-off is 14:00 US Eastern time, which
  is 00:30 the next day in India. A paper sent before Friday's cut-off can
  appear at 06:30 on Monday 11 January, India time. arXiv says its checks take
  one to four days, sometimes longer
  ([schedule](https://info.arxiv.org/help/availability.html)).
- **Not on arXiv by 14 January:** the owner chooses between waiting a week and
  posting with the PDF on the project site. Until then the standing decision
  holds: the post goes up only once the paper is on arXiv.

## Whose words the paper uses (decision D1)

The new date brings [D1](PLAN_JANUARY_2027.md#owner-decision-d1-by-2027-01-05)
forward. **This plan assumes Path 1**: the owner writes about an hour a day
from the [fact sheet](GATE_PAPER_FACT_SHEET.md), so the text grows with the
results instead of being left to the last week.

**The text rule, applied on 7 January:**

- **Every section is in the owner's words:** submit that version. The
  acknowledgment then covers AI help with code, number checks and grammar. ITSC
  2027 (deadline 1 March) stays open.
- **Some sections are not finished:** submit the version that keeps AI-drafted
  text, with today's acknowledgment. The owner can keep rewriting for ITSC, but
  must first check that ITSC accepts a paper whose earlier public version was
  drafted with AI.

## What would make this sprint a success

- Six objections answered, or stated plainly as limits.
- Every rule public before its run, and every result reported.
- The owner can explain each number in the paper without notes.
- The paper live, and one post, in the week of 11 January.

**What it cannot promise:** that the results help the claim, that arXiv or an
endorser answers in time, or that turning traffic at busy junctions is
covered. That last gap stays open.
