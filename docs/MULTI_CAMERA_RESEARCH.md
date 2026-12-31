# Where can multi-camera tracking really improve?

Started 2026-12-31, after the owner asked for deeper research and a stronger direction.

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
