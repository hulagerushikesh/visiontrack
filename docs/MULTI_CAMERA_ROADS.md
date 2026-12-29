# One more try at finding the roads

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
read in full before anything is claimed.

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
