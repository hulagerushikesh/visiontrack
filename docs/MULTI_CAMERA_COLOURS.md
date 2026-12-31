# Can cameras learn how each of them changes colours?

*Rules written 2026-12-31, before the run. The owner agreed to this test the same day.*

## Why

In the [looks simulation](MULTI_CAMERA_RESEARCH.md), learning roads and looks together was our
best idea: 84.1 where adding looks at the end gave 75.3. It broke when every camera changed the
colours a lot: 73.7, worse than adding looks at the end (74.4). Real cameras do differ, through
light, angle and make. So this must be repaired before any video is worth downloading.

## This is not a new idea

- **Removing each camera's average look** is ordinary practice in re-identification. A
  [2025 study](https://arxiv.org/abs/2502.10195) of people reports clear gains from it, and
  worse results with very few pictures per camera (read in part).
- **Learning colours and links between cameras side by side, without labels**, was done by
  [Gilbert and Bowden in 2006](https://mlanthology.org/eccv/2006/gilbert2006eccv-tracking). We
  could read only the abstract. It must be read in full before we claim anything of our own.

What we ask is narrower: does either repair rescue **our** matcher, and which one is needed?

## The two repairs

| Repair | How it works | Where it could go wrong |
|---|---|---|
| **Average removed** | Subtract the average look of all vehicles in that camera | If one camera really sees more trucks, that difference is removed too |
| **Shift learned too** | Start from the average. In each of the 150 rounds, compare the two looks of every likely match and correct the camera's shift, held to its start as if by five vehicles | If the early matches are wrong, it learns from its own mistakes |

Both work separately for each camera **and** each recording, because light changes.
Neither sees a label. For comparison: no repair, looks added at the end (with and without the
average removed), and the true shift given to the matcher, which is the ceiling.

## The cases

Vehicles, timing and random draws are those of the earlier simulation, so *no repair* must give
the earlier 84.1, 81.4 and 73.7 again in the first three cases. If it does not, something is
broken and the run does not count. A shift of 1 is as big as the usual difference between vehicles.

| Case | Shift | What else |
|---|---|---|
| No shift | 0 | Does the repair do harm? |
| Small, large, very large shift | 0.5, 1, 2 | |
| New in each recording | 1 | Another shift in each of the four recordings |
| Weak looks | 1 | 11 in 100 instead of 27 in 100 |
| Stretched colours | 1 | Cameras also strengthen or weaken colours, which **neither** repair models |
| Different traffic | 0 and 1 | Vehicles first seen by the same camera share half of their looks |

## How we will read it

Average score over the five towns, two draws each.

1. **The repair works** if, at the large shift, it wins back at least half of what was lost:
   **78.9 or more**, on the way from 73.7 to 84.1.
2. **It is safe** if it costs at most one point when there is no shift.
3. **We use the simpler one**, removing the average, unless learning the shift is at least one
   point better in two or more cases and never more than one point worse.
4. If no repair passes both 1 and 2, asking for video is off the table until we know why.

Every case is reported. No setting will be changed after the run.

## What this cannot show

It is still a simulation. The made-up looks come from the labels, the tracks are perfect, and
the matcher is told how noisy its eyes are. These towns have been used three times before. The
made-up shift is the kind that both repairs assume, except in the stretched case, so **a good
result only says that real video is worth trying**. It is not a third try at finding roads from
time alone, and the test towns stay closed.

Code: `experiments/multi_camera_colours.py`.
