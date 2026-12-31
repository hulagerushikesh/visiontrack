# Multi-camera vehicle tracking: research plan

Written 2026-12-28. This is a **second goal**, on its own branch
(`research/multi-camera`). The first goal is unchanged: the
[gate paper](PAPER_SPRINT_2027_01.md) goes to arXiv on 8 January 2027.

## The idea in one paragraph

So far VisionTrack follows vehicles inside **one** camera's view. Multi-camera
tracking asks whether the car leaving camera 1 is the same car that enters
camera 3 a minute later. The gate paper found that one common tracker setting,
the motion gate, breaks a vehicle's track into pieces. The next question follows
from it: **do those broken tracks also spoil the matching between cameras, and
how much of that damage can a later repair step undo?**

## Why this question

- **It continues our own result.** On the RoundaboutHD test, the tracker handed
  out these numbers of IDs from the same detections:

  | Camera | Gate on | Gate off |
  |---|---|---|
  | c001 | 1,305 | 590 |
  | c003 | 1,186 | 551 |
  | c004 | 1,088 | 429 |
  | **Total** | **3,579** | **1,570** |

  The labels hold 262, 279 and 257 vehicles on those cameras. They leave out
  parked cars, which the tracker also follows, so the counts are not directly
  comparable. The gap between the two columns is the point.
- **Others already pay to repair broken tracks.**
  [EASE-MCVT](https://arxiv.org/abs/2511.13904) adds a step that rejoins them
  before matching cameras. On RoundaboutHD that step alone raised the
  multi-camera score (IDF1) from 64.92 to 68.75. Its tracker is ByteTrack, which
  has no motion gate, so the breaks it repairs have other causes.
- **We found no one who has tested it.** Whole trackers have been swapped: in
  [CityFlow](https://arxiv.org/abs/1903.09254) (2019, Table 9) the choice of
  single-camera tracker moved the multi-camera score by up to several points. We
  found no test that changes one tracker setting and keeps the rest fixed. That
  comes from nine searches, not a full review, and one close paper, an
  [ablation study](https://doi.org/10.1117/12.3055212) by the RoundaboutHD team, is
  behind a paywall. **It must be read before we claim anything is new.**
- **People in the field can use the answer.** DeepSORT, where the gate comes from,
  is the single-camera tracker in the same team's earlier
  [camera link paper](https://arxiv.org/abs/2405.11345).

## The questions

| | Question | What would answer it |
|---|---|---|
| **Q1** | Does switching the gate off raise the multi-camera score? | The same detections and the same camera matcher, with only the gate changed |
| **Q2** | Is anything left once broken tracks are rejoined? | The same comparison with a rejoining step added to both sides |
| **Q3** | How much can travel time and road layout do without looking at the car? | A matcher that uses only time and exit/entry zones |

**Q2 is the one that matters.** Fewer broken tracks should raise the score almost
by definition, so a yes to Q1 alone would surprise nobody. If rejoining removes
the whole difference, the honest finding is that the gate is harmless in a system
that repairs tracks, and we would say so.

## Rules that protect the paper

1. **The paper comes first.** Its step for the day is finished before anything
   here starts. Until it is on arXiv and the LinkedIn post is up (13 January), only
   [stage 1](#starting-early) may use spare time. *(The owner allowed an early start
   on 28 December. The first version of this rule allowed none.)* *(On 29 December, with
   stage 1 finished, the owner allowed stage 2 to start as well, on this branch only.)*
2. **Nothing merges to `main`** from this branch before then, unless the paper itself
   needs it. The paper's text, numbers and checks live on `main` only.
3. **No multi-camera claim enters the gate paper.** That paper is about one
   camera at a time.
4. **If the paper slips, this slips by the same number of days.**
5. **The library stays as it is.** New code goes under `experiments/`, and no
   default changes.
6. **The usual research rules hold:** rules committed before each run, a search
   for earlier use of the data, every result reported, and no source images
   published.

## Stages

The dates assume about five hours a week after the holiday ends on 8 January.
Each stage ends in a decision, and stopping is an allowed answer.

| Stage | Dates | What happens | Continue if |
|---|---|---|---|
| **0. Plan** | 28 Dec | This page. Then the branch waits | |
| **1. Ruler** | 14–24 Jan | Build the multi-camera score and compare it with the [dataset authors' script](https://github.com/siri-rouser/multi_camera_tracking_labelling_tool). Write down what may be learned from which data | Both give the same score on made-up cases |
| **2. Simple matcher** | 25 Jan – 7 Feb | Match cameras by travel time and exit/entry zone only. Develop it away from RoundaboutHD. Try it on perfect tracks first, to find its ceiling | Perfect tracks score clearly better than chance. If not, go to stage 4 first |
| **3. Main test** | 8–21 Feb | Freeze the rules, then run Q1 and Q2 once on RoundaboutHD, with the gate on, off and scaled to the vehicle's shape | Always reported, whichever way it falls |
| **4. Appearance** | not before 13 Jan, owner's choice | Add what the car looks like, [learned together with the roads](MULTI_CAMERA_RESEARCH.md). Needs the videos of towns 1 to 5 (about 5.6 GB) and heavy runs | The owner approves the download and the run |
| **5. Second place** | March | Repeat stage 3 on another set of cameras | A data set with suitable terms exists |
| **6. Write-up** | from late March | A short second paper, or a section on the site if the result is small | |

**First real answer: about 21 February.** ITSC 2027 closes on 1 March. If the gate
paper goes there, its last checks take priority over stage 3.

### Starting early

Stage 1 can be done in pieces before 14 January, because it needs no video, no heavy
run and no result. In this order:

1. Write the multi-camera score and test it on made-up vehicles. **Done 28 December:**
   [how it works](MULTI_CAMERA_SCORE.md).
2. Compare it with the authors' script on the same made-up cases. **Done 28 December:**
   [same counts in all 61 scenes](MULTI_CAMERA_SCORE.md#compared-with-the-authors-script).
3. Write down which data may be used to develop what. **Done 28 December:**
   [the data rules](MULTI_CAMERA_DATA_RULES.md).

Stage 2 has also begun. **Done 29 December:** the [simple matcher](MULTI_CAMERA_MATCHER.md),
tested on made-up roads, and the rules for choosing its settings. The same day the owner
approved the Synthehicle labels for towns 1 to 5 (44 MB), and the matcher was tried on
them: [no better than not matching](MULTI_CAMERA_MATCHER.md#result-on-towns-1-to-5). Its
weak step is finding which cameras are joined by a road. The owner
chose [one more try](MULTI_CAMERA_ROADS.md) at finding the roads, with its rules written
first. It scored 71.8% against 69.1% for no matching: a small gain in all five towns, but
below the bar. It is kept as the time part, and **appearance comes next**. That needs the
owner's yes for the videos and for the heavy runs.

**Added 31 December:** the [research page](MULTI_CAMERA_RESEARCH.md) compares published work and
tests, with made-up looks, how good appearance must be. Weak looks may be enough if roads and
looks are learned together. That is now the first direction, next to the stage 3 question.
The idea broke when cameras change colours a lot; [removing each camera's average
look](MULTI_CAMERA_COLOURS.md) repairs that for a fixed shift. The next step needs real pictures.

The real multi-camera labels stay unopened until the stage 3 rules are frozen.
Finishing early moves stage 2 forward. Not finishing costs nothing, because the
dates above already assume a start on 14 January.

### A separate study, 14 to 24 January

Agreed with the owner on 29 December: what happens to tracking when the time between frames
is uneven. We remove frames unevenly from public video already held, and compare the usual
tracker, one that uses the real frame times, and one with no gate. Using real frame times is
not a new idea, so published work is checked first. A fair final test needs video not used
before. The gate paper does not change for it.

## Data

What each set may and may not be used for is fixed in the
[data rules](MULTI_CAMERA_DATA_RULES.md).

| Data | Use | Terms | Watch out for |
|---|---|---|---|
| **RoundaboutHD** (4 real cameras, no overlap, 15 frames a second) | The main test, stage 3 | MIT, confirmed by the authors for the whole archive | The authors [published corrected labels](https://github.com/siri-rouser/RoundaboutHD) on 11 December 2026. This study uses only the corrected ones. The multi-camera file was downloaded with them on 28 December: its rows were counted, and nothing else was looked at |
| **Synthehicle** (simulated towns, many cameras) | Developing the matcher, stage 2; possibly stage 5 | [CC BY-NC-SA 4.0](https://github.com/fubel/synthehicle/wiki/Download): non-commercial, and shared changes keep the same licence. The labels come as a separate file, without the video | Computer-made traffic says little about real motion, so it cannot settle a question about the motion gate |
| **CityFlowV2** (46 real cameras) | Possible second place, stage 5 | Non-commercial academic use only; NVIDIA can withdraw it. The owner would have to accept the agreement | Only vehicles seen by two or more cameras are labelled, so correct tracks of other vehicles can count as errors |

I24-3D's cameras overlap, so it does not fit this question. For this study, nothing
has been downloaded apart from the RoundaboutHD label files. *(Corrected 28 December: an
earlier check used a 200-frame clip that appears to come from CityFlowV2, through
another deposit.)* Each download needs the
owner's yes, with the file and size stated.

## What could go wrong

- **One place, four cameras.** RoundaboutHD has 310 vehicles seen by at least two
  cameras. A result there describes one road in one ten-minute recording.
- **We know this data already.** Every camera's frames were used in the gate test.
  The multi-camera labels have never been opened, but the tracker results on
  the same video are known. Any test there is confirmation on familiar data.
- **No tuning allowed.** The authors recommend using the whole set as a test set.
  The matcher has to be developed elsewhere.
- **Time alone may be too weak.** Cars often follow each other a few seconds apart,
  so travel time cannot always separate them. We found no published score for a
  matcher that ignores appearance; older traffic-engineering work still has to be
  searched. Stage 2 finds out cheaply.
- **The laptop.** Stages 1 to 3 need no images and should be light. Stage 4 is not.

## Working with the dataset's authors

Their dataset, their repair step and our gate result fit together. The useful
moment to write to them is **after stage 1**, with the frozen question on one
page, so that they can object before anything runs. The owner decides whether to
write and what to propose. Nothing is promised to them now.

## What this plan does not say

It has produced no result. The table of ID counts comes from the earlier gate
test. The expectation that fewer broken tracks help camera matching is a guess
until stage 3.
