# Where can multi-camera tracking really improve?

Started 2026-12-31, after the owner asked for deeper research and a stronger direction.

## The short answer

**Beating the top scores is not a realistic goal for us. Removing what those scores depend on
may be.** The best systems reach about 85% on CityFlow with entry zones and travel times that
people set by hand for every camera. Take that knowledge away and scores fall sharply. So the
interesting question is: *can cameras work out the roads by themselves, well enough to replace
the hand-made map?*

In a simulation on five computer-made towns, they came close, on one condition: **the roads
and the looks must be learned together, each helping the other.** It is a simulation, not a
result about real cameras. It also shows clearly how the idea fails.

## What others have done

Read on 31 December. "Part" means only part of the paper could be read, or that some numbers
come from an automatic summary of it. Check those before quoting them anywhere.

| Work | What it shows | Read |
|---|---|---|
| [CityTrack](https://arxiv.org/html/2307.02753), 2023 | 85.45% on CityFlowV2. Its zones are drawn by hand and its limits set per camera. Its abstract says 84.91% | Full |
| [Camera links with a transformer](https://ar5iv.labs.arxiv.org/html/2301.07805), 2023 | 34.74% with no road knowledge, 73.68% with hand-set zones and time windows | Full |
| [Traffic-aware tracking](https://arxiv.org/abs/2008.09785), 2020 | About 52% without camera links, 71% with links learned once from training data | Part |
| [Self-learned camera links](https://arxiv.org/abs/2405.11345), 2024 | 61.07% with no hand-made map: links come once from the surest appearance matches | Earlier |
| [EASE-MCVT](https://arxiv.org/abs/2511.13904), 2026 | 71.63% on RoundaboutHD. Its self-learned links add 1.72 points alone, rejoining broken tracks 3.83, both 6.71 | Earlier |
| [Multi-Cuts](https://arxiv.org/html/2410.02638v1), 2024 | 66.0% on Synthehicle, but only where cameras overlap. We found no published score for its non-overlapping towns | Part |
| [Joint re-ID and camera map](https://arxiv.org/abs/1710.00983), 2017 | Map and matches improved in turn until they agree. **People, not vehicles** | Part |
| [Pasula and others](https://ijcai.org/proceedings/1999/165), 1999 | Simulated motorway, road order known. Chances for matches and travel times are learned together. **Counts from origin to destination stay good when single matches fail** | Full |
| [Tieu and others](https://people.csail.mit.edu/dalleyg/pubs/iccv05.pdf), 2005 | Finds links without knowing which vehicle is which, one pair of cameras at a time. More cameras at once is left as future work. Uses colour too | Full |
| [Marinakis and Dudek](https://www.cim.mcgill.ca/~mrl/pubs/dmarinak/nipsws05.pdf), 2005 | All links at once from timing alone, by repeated estimation. Checks the map, not the matching of single objects | Full |

Three things follow:

1. **Road knowledge is worth more than anything else in these tables**, and the best of it is
   made by hand.
2. **Learning roads and matches together is not a new idea.** It exists for people (2017) and
   for a simulated motorway (1999). In the vehicle papers we read, links are set by hand or
   learned **once**. We found none that improves both in turn, without labels, for vehicles on
   real roads. That comes from about a dozen searches and is **not** a claim that none exists.
3. **Our gate question is still open.** [CityFlow](https://arxiv.org/abs/1903.09254) swapped
   whole trackers. We found no test that changes one tracker setting and keeps the rest.

## A check before any video is downloaded

*Written 2026-12-31, before the run.*

The [second matcher](MULTI_CAMERA_ROADS.md) uses only time and picture sides. The next step
is appearance, which needs 5.6 GB of video and heavy runs. Before asking for either, we can
find out **how good a car's looks must be to help**, with a made-up signal.

**How it works.** Every labelled vehicle of towns 1 to 5 gets a made-up "look": 16 random
numbers. Each camera sees that look with noise added. More noise means weaker eyes. The
strength is stated as: *shown the right car among 100, how often does it look most alike?*

A second version gives several vehicles exactly the same look, as with two white cars of one
model. That matters here, because a computer-made town has a limited number of car models.

**Four ways of using the looks**

| Way | What it knows about roads |
|---|---|
| Looks only | Nothing. Any other camera within 60 seconds is possible |
| Added at the end | Roads learned from time alone, as on 29 December |
| Learned together | Roads learned from time **and** looks at once |
| Roads from labels | Roads and travel times counted in the town's other recordings. Not a method: it shows the ceiling |

**What we want to know**

1. How strong must looks be to close a quarter of the distance to a perfect score? That was
   the bar the time-only version missed.
2. Does learning roads and looks **together** beat adding looks at the end?
3. When the matcher says "80% sure", is it right 80% of the time?
4. Are the vehicle counts between two cameras right even when single matches are wrong?

**What this is not.** It needs the labels to make the looks, so it is a simulation, not a
method and not a third try at finding roads from time alone. No result here counts as evidence
that a real system works. Real looks go wrong in patterns (light, angle, similar cars), while
these go wrong at random, so **real looks of the same strength will probably do worse**. These
towns have been used twice before. There is no pass mark; every number is reported.

**Settings.** 60 seconds and 1 second of smoothing, chosen on 29 December. Two draws of
made-up looks per town. Code: `experiments/multi_camera_looks.py`.

## What the check showed

*Added 2026-12-31, after the run.* Average score over the five towns, in percent. No matching
scores 69.1. Joining every trip shorter than 60 seconds correctly would score 91.7.

| Right car picked among 100 | Looks only | Added at the end | **Learned together** | Roads from labels |
|---|---|---|---|---|
| No looks at all | 69.1 | 71.9 | 71.9 | 77.5 |
| 5 times | 69.1 | 72.7 | **74.5** | 79.7 |
| 11 times | 69.1 | 73.7 | **78.0** | 81.8 |
| 27 times | 70.4 | 75.3 | **84.1** | 85.3 |
| 57 times | 76.7 | 77.2 | **88.5** | 88.6 |
| 84 times | 84.2 | 78.6 | **90.0** | 90.0 |
| Every time | 91.6 | 79.2 | 91.1 | 91.5 |

1. **Weak looks may be enough.** Picking the right car 11 times in 100 closed 29% of the
   distance to a perfect score, just over the quarter that time alone missed.
2. **Together beats one after the other, by a lot.** At 27 in 100, adding looks at the end gave
   75.3 and learning together 84.1, close to the 85.3 with roads taken from the labels. Weak
   looks are useless alone, and weak timing finds few roads, but each removes different mistakes.
3. **The matcher is too modest.** At 27 in 100, pairs it called about 60% sure were right 84% of
   the time, and pairs it called 81% sure were right 98% of the time. Its chances cannot be
   quoted as they stand.
4. **Counts between cameras.** With no looks, they were wrong by about half a vehicle per real
   trip when we learned the roads, and by a fifth with roads from the labels. So good counts
   need good roads. The second figure is partly just the other recordings' traffic, so it is
   weak support for the 1999 finding.

**Cars that look the same.** With perfect eyes but only 30 different-looking vehicles, learning
together still scored 88.7, and looks alone 70.3. Time and roads separate the twins.

### Trying to break it

*These cases were chosen after seeing the numbers above.* All at 27 in 100 except where stated.

| Case | Added at the end | Learned together | Sure looks first |
|---|---|---|---|
| Looks at 11 in 100 | 73.7 | **78.0** | 69.2 |
| Looks at 27 in 100 | 75.3 | **84.1** | 73.6 |
| Looks at 57 in 100 | 77.2 | **88.5** | 85.6 |
| Matcher thinks its eyes are better than they are | 74.6 | **77.5** | 74.5 |
| Matcher thinks its eyes are worse | 74.7 | **82.4** | 69.1 |
| Every camera changes the colours a little | 75.2 | **81.4** | 72.8 |
| **Every camera changes the colours a lot** | **74.4** | 73.7 | 70.7 |
| Only 100 different-looking vehicles as well | 75.1 | **83.4** | 70.7 |

"Sure looks first" is our own simple stand-in for published methods that learn links once from
their surest matches. We tried it with roads needing one join and four, and show the better.
It is not their code and may be weaker than theirs.

- **It fails when cameras see colours very differently.** Then learning together is worse than
  adding looks at the end. That is a real risk, because light and angle do differ.
  **Repaired later the same day:** [removing each camera's average look](MULTI_CAMERA_COLOURS.md)
  brings 73.7 back to 84.0, for a fixed shift.
- **It must know how good its eyes are.** Overconfidence cost 6.6 of its 15 points.

### What this does not show

Everything in "What this is not", above, still holds. The looks were made up from the labels,
the tracks are perfect, the traffic is computer-made, and the matcher was told exactly how noisy
the looks are, except in the two cases that say otherwise. "11 in 100" cannot be compared with
published accuracies directly, because those use other galleries. As a rough guide, the
RoundaboutHD authors' three models, trained on ordinary pictures only, put the right car first
[9 to 45 times in 100](https://arxiv.org/abs/2507.08729).

## Directions, in order

| | Direction | Why it is worth it | Cost | Stop when |
|---|---|---|---|---|
| **1** | **Cameras that learn their own map.** Roads, travel times, looks and each camera's colour shift, learned together without labels | It aims at the part everyone else does by hand. Strongest number we have | The [colour shift](MULTI_CAMERA_COLOURS.md) is done, on made-up looks. Next: real looks, 5.6 GB of video and heavy runs, with the owner's yes | Real looks do not beat adding them at the end in at least four of five towns |
| **2** | **Does a tracker setting still matter after broken tracks are rejoined?** The [plan's](MULTI_CAMERA_PLAN.md) main question | It continues the gate paper, on real cameras, and nobody we found has tested it | Light. 8 to 21 February, rules first | It is reported either way |
| **3** | **Say how sure each match is, and leave the doubtful ones out** | A city can use "these 70% are right" more safely than one overall score | Light, part of direction 1 | Stated chances stay more than 5 points off on towns not used to correct them |
| **4** | **Counts and travel times between cameras instead of single cars** | What traffic engineers use, and it needs no list of who went where | Light once 1 works | Counts are no better than those from joined pairs |

**Not chosen:** a bigger appearance model, joining several models, or a leaderboard entry. Teams
with many more computers do that already. A
[July 2026 paper](https://arxiv.org/abs/2607.22068) reports that one strong ready-made model with
simple re-ranking beats adding more parts, so we would use a ready-made model too. (Summary only.)

**What a good result would be:** on real cameras, a self-learned map that comes within a few
points of a hand-made one. RoundaboutHD can only test that once, with rules frozen first and
nothing tuned on it.
