# Multi-camera study: which data may be used for what

Written 2026-12-28. Stage 1, step 3 of the [multi-camera plan](MULTI_CAMERA_PLAN.md).
These rules were written before any matcher exists and before the real multi-camera
labels were opened. Any later change must be a dated note at the end of this page,
saying what had been seen by then.

## The rule in one sentence

**Everything we choose is chosen on other data. RoundaboutHD only gives the final
answer, once.**

A setting chosen on the test data would score well there partly by luck, and nobody
could tell how much.

## What each data set may be used for

| Data | May be used to | May not be used to |
|---|---|---|
| **Made-up vehicles** | Test the code | Support any claim about traffic |
| **Synthehicle, towns 1 to 5**, cameras that do not overlap (20 recordings, 104 cameras) | Build the camera matcher and choose its settings | Answer whether the motion gate matters. The cars are computer-made |
| **Synthehicle, towns 6, 7 and 10**, cameras that do not overlap (12 recordings, 84 cameras) | Check the finished matcher **once**, for the decision that ends stage 2 | Choose or change anything |
| **SVMOT, training scenes 1 to 4** (real, one camera each) | Choose the settings of the step that rejoins broken tracks | Count as new evidence about the gate. We have already tested the gate there |
| **RoundaboutHD** (real, 4 cameras) | The main test, stage 3, once | Choose any setting, or look at a score and try again |
| **GRAM-RTM and Urban1** | Nothing here | Tuning is outside what its authors agreed to |
| **CityFlowV2** | Nothing until the owner decides on its agreement | |

**Tracker settings are not chosen at all.** Both sides use the settings already
published in the gate tests, and only the gate changes.

## Four rules for a fair test

1. **The rejoining step is tuned for the side we expect to lose.** Its settings are the
   ones that work best with the gate **on**, and the same settings are then used with
   the gate off. If a difference remains, nobody can say that the repair was set up to
   favour us.
2. **Count towns, not recordings.** Synthehicle records each town in four kinds of
   weather with the same cameras. That is five places to learn from, not twenty. Every
   setting is chosen by its average over towns.
3. **Travel times on RoundaboutHD need their own source.** Times learned in a computer
   town do not fit a real road. Two sources are allowed: the published camera positions
   with a speed range fixed in advance, or a method that estimates the times from the
   tracker's own output. That method must be fixed on Synthehicle first and run
   separately for each side. The real labels are never a source.
4. **Exit and entry zones** come from a method fixed on Synthehicle, or are drawn by
   hand and committed before any matching. They are the same for both sides.

## What stays closed until the stage 3 rules are frozen

All of these belong to RoundaboutHD, and each gives away part of the answer:

- the multi-camera label file. It is on the laptop, and only its rows were counted;
- `final_redict.json`, which links each camera's IDs to the shared IDs. Not downloaded;
- the sheet of vehicle makes and colours. Not downloaded;
- the vehicle pictures for matching by appearance, **and their file names**.

**The file names are a leak we found today.** Each name holds the vehicle's shared ID,
the camera and the frame, so a list of names shows how long cars took between cameras.
A list of all 65,522 names has been on the laptop since the first look at the archive.
About 75 of them were shown on screen while this page was being prepared. No travel time
was worked out from them and none will be. The stage 3 rules must repeat this.

The single-camera labels are different. All four cameras' labels were used in the
[gate test](REAL_TRAFFIC_EVIDENCE_GATE.md) and in
[later development](ASPECT_GATE_DEVELOPMENT.md). Their IDs belong to one camera only,
so they do not show which car is which elsewhere. They must still not be used to choose
a setting here.

## What was used before

We searched this project's pages and the local research folders on 28 December.

| Data | Earlier use found |
|---|---|
| RoundaboutHD | All four cameras, for gate tests and development. **The final test is on familiar video** |
| SVMOT | Gate tests on all six scenes |
| Synthehicle | None |
| CityFlowV2 | **One 200-frame clip that appears to come from it** (scene S01, camera c002, through [another public deposit](https://zenodo.org/records/18195750)) was used on 14 November for a counting check. Switching the gate off helped there too, so scene S01 is no longer unseen |
| MEVID, MTID | MEVID shows people, and MTID is one junction filmed from two angles. Neither fits this question |

## The files stage 2 would need

Each one needs the owner's yes. *(The first was approved and downloaded on 29 December;
see the note at the end. The second has not been downloaded.)*

| File | Size | Terms |
|---|---|---|
| Synthehicle labels, towns 1 to 5: 104 text files from the authors' [Hugging Face page](https://huggingface.co/datasets/fubel/synthehicle) | 44 MB | [CC BY-NC-SA 4.0](https://github.com/fubel/synthehicle/wiki/Download): name the authors, non-commercial, and share changed data under the same licence. No form to sign |
| Synthehicle labels for the test towns: `gt.zip`, linked by its [author](https://github.com/fubel/synthehicle/issues/7) | 9 MB | The same. To be downloaded only when the matcher is finished |

No video is needed. What we know about Synthehicle so far:

- **Cars seen by one camera are labelled too**
  ([paper](https://arxiv.org/abs/2208.14167), section 3.3). That is kinder to a tracker
  than labels of shared cars only.
- **The cameras are far apart.** In towns 1 to 5 the closest two are 72 to 172 metres
  apart, and the furthest 246 to 781 metres, in a straight line. We worked this out from
  the authors' public camera files.
- **Each recording lasts only three minutes**, at 10 frames a second. Slow trips between
  distant cameras will be cut off.
- **IDs should be shared between cameras and frames should start at 1.** We read this
  in the program that made the data. It has to be checked in the files themselves.

CityFlowV2 is real and has 46 cameras, but its
[agreement](https://www.aicitychallenge.org/wp-content/uploads/2022/02/Dataset-License-AIC2022.pdf)
allows only non-commercial academic use and can be withdrawn by NVIDIA. Its page says
that clicking the download link accepts the agreement, so nobody here clicks it unless
the owner decides to.

## What this leaves unsolved

- **Computer-made cars may teach the wrong lessons.** A matcher that works in
  Synthehicle can still fail on a real roundabout. If it does, stage 3 will not be able
  to say much about the gate.
- **The rejoining step learns from single cameras only**, on scenes where we already
  know that the gate loses vehicles.
- **There is one real test place.** Whatever stage 3 shows, it describes four cameras
  on one road for ten minutes.

## Notes added later

**29 December 2026.** The owner approved the labels for towns 1 to 5. We downloaded 104
files (44 MB, version `e686f58` of the authors' page), and every checksum matched. What the
files show:

- IDs are shared between the cameras of one recording, and frames run from 1 to 1,800.
- They hold vehicles only.
- The four recordings of a town hold different traffic, so all four are used.
- **Some cameras do overlap in time.** A few vehicles are still in one camera when they
  enter the next: at most 1 per recording in town 1, but up to 46 in town 5. The matcher
  cannot join those.
- Some vehicles leave a camera and come back later. Their boxes keep one ID, so they count
  as one long track, as the rules say.

No rule on this page was changed.
