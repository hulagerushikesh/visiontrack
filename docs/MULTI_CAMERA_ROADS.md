# One more try at finding the roads

**Status, 29 December, night:** it **helps, but not enough**. See the
[result](#result-on-towns-1-to-5). Appearance comes next.

Written 2026-12-29, before this version was run on any Synthehicle town. It follows the
[first matcher](MULTI_CAMERA_MATCHER.md), which did no better than not matching. The owner
chose this try over going straight to appearance.
Code: `experiments/multi_camera_joint.py`. Tests: `tests/test_multi_camera_joint.py`.

## What was wrong and what changes

The first matcher looked at every pair of camera sides **alone** and asked whether arrivals
follow departures more often than chance. Two things can fool that question. Traffic lights
release cars in groups, so many delays look special. And a car that passes cameras 1, 2 and
3 makes 1 and 3 look directly joined.

The new version looks at **all roads together**:

1. Every arrival is shared out between all the departures that could explain it, and the
   possibility that it came from nowhere we can see.
2. A departure can explain at most one arrival, and an arrival has at most one source.
3. From that sharing we learn each road again: how many vehicles take it and how long they
   need. Then we share again, 150 times.
4. A road must explain about four vehicles beyond what other roads already explain.
   Otherwise it disappears.
5. Two tracks are joined when the chance that they are one vehicle is above 30%, and the
   best set of joins is chosen together.

It still uses only times and picture sides. It uses no labels and never looks at the picture.

**This is not a new idea.** Learning how sensors are connected from unlabelled passings, by
this kind of repeated estimation, was published by
[Marinakis, Dudek and colleagues in 2005](https://www.cim.mcgill.ca/~mrl/pubs/dmarinak/nipsws05.pdf).
[Tieu, Dalley and Grimson, 2005](https://people.csail.mit.edu/dalleyg/pubs/iccv05.pdf) also
handle unknown matches. [Huang and Russell](https://ijcai.org/proceedings/1997/184) matched
cars between motorway cameras in 1997. We have seen only summaries of these, so they must be
read in full before anything is claimed. *(31 December: the two papers from 2005 have now been
read; see the [research page](MULTI_CAMERA_RESEARCH.md#what-others-have-done).)*

## Built on made-up towns

The method was built on a made-up town with traffic lights, queues, turning cars, junctions
no camera sees, and picture sides that sometimes mix two streets
(`experiments/multi_camera_made_up_town.py`). The "about four vehicles" and the 30% were
chosen there. No Synthehicle label was used to choose them.

Average over 12 towns, four recordings of three minutes each. These 12 towns were not used to
choose the two numbers. They were scored twice before the final version, while a mistake in
counting late departures was being corrected.

| Made-up town | No matching | First matcher | New version | Right pairs, first | Right pairs, new |
|---|---|---|---|---|---|
| Half the junctions watched, light traffic | 76.5% | 85.3% | **87.0%** | 916 of 1,044 | 1,013 of 1,102 |
| Half the junctions watched, busier | 74.5% | 84.1% | **86.5%** | 2,303 of 3,405 | 2,505 of 3,066 |
| A quarter watched, busy | 84.2% | 86.5% | **88.6%** | 888 of 1,777 | 933 of 1,310 |

When cameras shared no vehicle, it invented a road in 1 of 24 made-up towns.

**A warning written before the run.** The first matcher does well in these made-up towns and
failed on Synthehicle. So they are easier than Synthehicle, and a gain of two points here
promises little there.

## Rules for the one run

A later change must be a dated note at the end of this page.

**Data.** Towns 1 to 5, the same labelled tracks with hidden IDs, and a town's four recordings
together, as in the [first try](MULTI_CAMERA_MATCHER.md#rules-for-choosing-the-settings).
These towns are not new to us: we know the first result, and the check with known roads.
That check is why picture sides are always used this time.

**Settings tried.** Eight combinations, nothing else:

| Setting | Values |
|---|---|
| Longest travel time | 30, 60, 90 or 120 seconds |
| Smoothing of the travel times | 1 or 2 seconds |

**Main number.** Each town is scored with the setting that was best on the other four towns.
A tie goes to the shorter time, then the smaller smoothing.

**What happens next** is decided by that number alone:

| Outcome | When | Then |
|---|---|---|
| **Ready for the test towns** | It beats both no matching and blind matching in **each** of the five towns, and closes at least a quarter of the distance to a perfect score on average | Ask the owner for the labels of towns 6, 7 and 10, for the one check |
| **Helps, but not enough** | Its average beats both, but the line above does not hold | Keep it as the time part. Go to appearance. Towns 6, 7 and 10 stay closed |
| **Failed** | Its average does not beat both | Go to appearance without it |

The bar is high on purpose. With roads known from the labels, the first matcher's idea closed
about 30%.

**There is no third try** at finding roads from time alone on these towns, whatever comes out.

**Reported either way:** every setting, every town, right and wrong pairs, and how many of the
busy real roads were found.

## Result on towns 1 to 5

Added 2026-12-29, after the one run. Code: `experiments/multi_camera_joint_synthehicle.py`.
Every setting and town: `experiments/multi_camera_joint_v1_result.json`.

**It helps, but not enough.** It scored 71.8% on average, against 69.1% for no matching and
68.4% for blind matching. Each town is scored with the setting chosen on the other four.

| Town | New version | No matching | Blind | Distance to perfect closed |
|---|---|---|---|---|
| 1 | 79.0% | 75.2% | 73.0% | 15% |
| 2 | 66.1% | 64.0% | 63.9% | 6% |
| 3 | 78.9% | 77.6% | 77.1% | 6% |
| 4 | 66.4% | 61.3% | 61.1% | 13% |
| 5 | 68.7% | 67.1% | 66.8% | 5% |
| **Average** | **71.8%** | **69.1%** | **68.4%** | **9%** |

- It beat both rivals in **all five towns**. The bar for the test towns also asked for a
  quarter of the distance on average, and it closed 9%.
- **Its pairs are mostly right:** 704 of 921, about three in four. The first matcher had 789
  right of 3,108, about one in four.
- **It stays silent too often.** The vehicles made 3,752 real trips between cameras. It kept 36
  roads, and 22 of them are among the 92 busy real ones.
- Four of the five towns chose 60 seconds and 1 second of smoothing. All eight settings
  averaged between 70.8% and 71.9%.

The first matcher, scored the same way, got 67.8%.

### What follows

By the rules above: this version is kept as the time part, **appearance is next**, and the
labels of towns 6, 7 and 10 stay closed. There is no third try at the roads.

Appearance needs videos and heavy runs, so the owner decides on both first. The videos of
towns 1 to 5 are 104 files, about 5.6 GB together; only their listed sizes were looked up.

### What this does not show

These towns were already known to us, the traffic is computer-made and the tracks are
perfect. The gain is small and has not been checked on towns we had not seen. It says nothing
yet about real roads, RoundaboutHD or the motion gate.
