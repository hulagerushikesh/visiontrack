# Second source screen, 2026-11-30

A desk screen from public pages only. **Nothing was downloaded and no form
was filled in.** It looks for traffic video that no VisionTrack comparison has
touched, so that the evidence no longer hangs on UA-DETRAC alone. Sources
already judged in the [first turning screen](TURNING_TRAFFIC_SCREEN.md) and
the [evidence gate](REAL_TRAFFIC_EVIDENCE_GATE.md) keep their status there.

## What a usable source needs

The same four needs as before: video from a **fixed** camera that our
detector can run on; per-vehicle identities as **image boxes**, checked by
people; ideally turning traffic; clear terms and footage we have never used.

## Worth asking

| Source | Fits | Gaps | Terms and access |
|---|---|---|---|
| [LoRFT](https://github.com/YvfanZhu/LoRFT) (arXiv 2607.19911, July 2026) | Fixed roadside and gantry cameras at **22 expressway sites**, including merge and diverge areas; MOT-style image boxes with persistent IDs; 6,601 trajectories over 366,109 frames at 25 fps; boxes from a detector and tracker, then **checked frame by frame by eight annotators** | No junction turning; very low original resolution (352×288, the README and paper disagree on this); the paper is unpublished and asks not to be cited as a paper yet | Labels public; videos by **request form and a signed data-use agreement**. Code MIT, data under controlled-access terms |
| [RPTU junction trajectories](https://eit.rptu.de/en/jem/research/datasets/trajectories) | About **20 hours at four junctions**; per-object image boxes and track IDs; cars, trucks, buses, bikes and people; direction-of-travel field suggests turning traffic | The page does not say whether video is included, how boxes were made (by hand or by a tracker), the camera type, or any licence | Open download links, but **no licence stated**, so ask the group first |
| [TrafficMOT](https://github.com/lihaoliu-cambridge/trafficmot) | Fixed CCTV traffic tracking set from a published paper | Already on hold since 2026-11-20: no asset licence or file list shown | Ask the authors for terms before any download |

## Weaker leads

| Source | Why weaker |
|---|---|
| [Bengaluru Mobility Challenge 2024](https://ieee-dataport.org/node/13083) | Fixed junction cameras (23 Safe City cameras) with turning-count tasks, so real turning traffic. But the truth is counts per 30-minute clip, not per-vehicle boxes, and the licence field is blank. It could only support a count-level check under a new protocol. |
| Bengaluru entry and exit set (arXiv 2607.10949) | Fixed junction cameras with expert entry and exit regions, but tracks come from a tracker, and the set is not released yet. |
| Morris fisheye roundabout ([US DOT](https://rosap.ntl.bts.gov/view/dot/94151)) | CC0 and a fixed camera at a roundabout, but the trajectories are detector output, not checked by people. |

## Screened and not usable

[FLUID](https://doi.org/10.6084/m9.figshare.29974954) (drone video, labels
from a tracker), [UrbanIng-V2X](https://github.com/thi-ad/UrbanIng-V2X)
(fixed cameras are thermal; labels are 3D; no derivatives allowed),
[PINNS](https://github.com/Songan-Lab/PINNS) (vehicles labelled only in a
top-down view; YouTube webcams; no licence stated). A 2025 junction tracking
paper in *Automation* could not be read here.

## Update, later on 2026-11-30

Reading the LoRFT README and request form closely raised two problems the
table above does not show. The form requires a **university email and
affiliation**. The labels are described as selected observed/reference
trajectory pairs and average about **7 boxes per frame**, so not every
vehicle may be labelled; a crossing test needs every vehicle labelled. The
README also now gives the videos as 1920×1080, with labels made at 352×288
and scaled up. The owner asked the authors about both problems before
signing anything. Requests to all three sources went out on this date; the
[December plan](PLAN_DECEMBER_2026.md#track-a-widen-the-data-window-owner-sends-every-request)
records how each was sent.

**RPTU answered the same day.** The video recordings cannot be shared for
privacy reasons, and the boxes and track IDs were produced automatically by a
tracker. Research use of the trajectory files is allowed with a citation of
the website. Without video the tracker cannot be run, and tracker-made boxes
cannot serve as the reference, so RPTU is closed as a test venue and item 3
below no longer applies. Turning traffic still has no usable source.

## Recommendation

1. **Ask all three in the first table now,** so several answers can arrive
   while UA-DETRAC is pending. The owner sends every request; a signed
   agreement (LoRFT) is the owner's decision.
2. **LoRFT is the best new lead.** It is the only one with confirmed
   human-checked image boxes and a clear way to get access. It would test the
   gate on fast expressway traffic and merges, not turning.
3. **RPTU is the best turning lead,** if its answers come back well: video
   included, boxes checked by people, terms that allow research use.
4. Any source that arrives gets a frozen protocol **before** its images are
   opened, as with Urban1. Nothing is downloaded without the owner's
   approval, with the file, source and size stated.
