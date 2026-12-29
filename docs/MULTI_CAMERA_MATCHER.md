# The simple camera matcher, and the rules for choosing its settings

Written 2026-12-29. Stage 2 of the [multi-camera plan](MULTI_CAMERA_PLAN.md).
Code: `experiments/multi_camera_match.py`. Tests: `tests/test_multi_camera_match.py`.

**Nothing real has been matched.** Every number on this page comes from made-up roads.
The Synthehicle labels have not been downloaded, and the real multi-camera labels are
still unopened.

## What it does

It decides which vehicle leaving one camera is the vehicle entering another. It uses
only two facts about each track: **when** it starts and ends, and **which side of the
picture** is nearest at those moments. It never looks at the picture.

1. **Find the roads.** For every pair of exits and entries, count how many vehicles
   arrive a fixed time after others leave. If the cameras are joined by a road, one
   delay stands out. A road is kept only if that count would be very unlikely by chance.
2. **Weigh every possible pair.** A pair gets more weight when its delay is close to
   the usual travel time, and less when many unrelated vehicles arrive there anyway.
3. **Choose the best set of pairs together.** Each exit and each entry is used at most
   once. A vehicle without good evidence stays unmatched.
4. **Give each chain one ID.**

The method learns the travel times from the tracks themselves, so it needs no labels.
That is what the [data rules](MULTI_CAMERA_DATA_RULES.md) ask for on RoundaboutHD.
Learning how cameras connect without knowing which vehicle is which is an old idea:
see [Makris, Ellis and Black, 2004](https://mlanthology.org/cvpr/2004/makris2004cvpr-bridging/).
We have read only its abstract, so it must be read in full before we describe the
difference.

## What made-up roads show

Three cameras stand in a row on a one-way road. Every vehicle passes all three, and its
tracks are perfect. The score is IDF1 across cameras. "Blind" makes the same number of
pairs at random. Each line is the average of 10 roads, each filmed for 10 minutes.

| Mean time between vehicles | Travel times differ by (s.d.) | Matcher | No matching | Blind |
|---|---|---|---|---|
| 20 s | 1 s | 94.5% | 35.0% | 41.3% |
| 20 s | 4 s | 77.8% | 35.1% | 40.4% |
| 10 s | 2 s | 84.8% | 35.8% | 38.5% |
| 5 s | 2 s | 75.1% | 35.4% | 36.8% |
| 2.5 s | 1 s | 79.5% | 35.2% | 35.0% |
| 2.5 s | 4 s | 50.3% | 35.2% | 35.7% |

Two lessons for the real test:

- **Dense traffic is the limit.** When vehicles follow each other more closely than
  their travel times differ, time cannot separate them. On the last line only one pair
  in five was right.
- **Three minutes are too short to learn a road in light traffic.** Synthehicle's
  recordings last three minutes. With a vehicle every 20 seconds and a spread of 2
  seconds, learning from one recording scored 53.7%. Learning from four recordings of
  the same cameras together scored 91.7%. At one vehicle every 2.5 seconds it hardly
  mattered (56.4% and 57.9%). RoundaboutHD lasts ten minutes.

When the cameras shared no vehicle at all, the matcher invented a road in 5 of 300
tries. It is set to do so about once in 100.

These roads are kinder than real ones. There are no traffic lights, no queues, no other
exits and no broken tracks. The numbers come from a one-off script around the made-up
roads in the test file; the script is not kept, because nothing is decided from them.

## Rules for choosing the settings

Fixed before any Synthehicle label was downloaded. A later change must be a dated note
at the end of this page, saying what had been seen by then.

**Tracks.** The labelled boxes themselves, with new IDs that say nothing about other
cameras. This gives the matcher's ceiling: no tracker can hand it better tracks.
Only vehicles are kept. Pedestrians, if the files hold any, are removed first.

**Learning.** Roads are learned from a town's four recordings together, because the
cameras are the same. If two recordings of a town turn out to hold the same traffic,
only one of them is used, and that is reported.

**Settings tried.** 24 combinations, nothing else:

| Setting | Values |
|---|---|
| Longest travel time | 30, 60, 90 or 120 seconds |
| Width of the travel-time window | 2–4–8, 4–8–16 or 8–16–32 seconds |
| Sides of the picture | used, or not |

The chance of inventing a road stays at 1 in 100.

**Choice.** The combination with the highest average IDF1 over towns 1 to 5. A tie goes
to the shorter travel time, then the narrower window, then not using sides. We also
report each town's score with settings chosen on the other four, which is the more
honest number.

**One check on towns 6, 7 and 10.** The matcher passes if both hold:

1. in **each** of the three towns it beats both no matching and blind matching
   (average of 20 draws);
2. on average it closes at least **a quarter** of the distance between the better of
   those two and a perfect score.

The quarter is our own choice. It asks for a clear effect and not a good system.

**If it fails,** time alone is too weak. The plan then goes to appearance first, or
stops. The three towns are not used again to repair the matcher.

**Reported either way:** every combination, every town, and the number of roads found.

## What this does not show

It shows that the method works on roads we made up for it. It says nothing yet about
Synthehicle, RoundaboutHD or the motion gate.
