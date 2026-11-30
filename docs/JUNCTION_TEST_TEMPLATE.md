# Junction turning-traffic test — template

**Written 2026-11-30 (December plan item B2). A template, not a frozen
protocol.** No junction venue is cleared yet. When one is (TUMTraf
Intersection or another; RPTU was ruled out on 2026-11-30 because its video
cannot be shared and its boxes were made by a tracker), this page is copied to a venue protocol, the venue
sheet at the end is filled in, and that protocol is merged **before** any image
from the venue is downloaded or viewed, any detector runs on it, or any
counting line touches its labels. Every rule below carries into the venue
protocol unchanged unless a dated note on this page changes it first.

## Why a template

Every traffic test so far, four venues, has been over mostly straight roads.
The motion gate was designed for crossing paths, and the
[miss explanation](GATE_MISS_EXPLANATION.md) found that it mostly refuses
vehicles whose box changes shape. Turning vehicles change shape the most, so a
junction is where switching the gate off is most likely to hurt. Fixing the
rules now means a cleared venue can be tested within days, and the rules cannot
be chosen after seeing its data.

## The lesson from Urban1

Urban1 was planned as a turning test, but its camera turned out to show one
road with two-way traffic: **1 turning vehicle of 243 and no turning
crossings** ([record](GRAM_RTM_URBAN1_TEST_PROTOCOL.md#label-only-steps-recorded-2026-11-27)).
The test ran as a harm check on straight traffic and could say nothing about
turning. This template therefore checks that the venue has enough turning
traffic, from the labels alone, **before** any image is downloaded or detector
time is spent.

## What a venue must have

1. **Fixed camera** video or frames that our detector can run on.
2. **Image boxes with track identities** across frames, checked by people, not
   produced by a tracker alone.
3. **Every vehicle labelled** in the labelled area of each labelled frame. A
   set that labels only selected vehicles cannot be used: unlabelled vehicles
   would count as false crossings.
4. **Written terms** that allow local, non-commercial research use and
   publishing aggregate counts.
5. Footage that no VisionTrack comparison has touched.

## Step 1: label-only checks (no image opened)

Run with the owner's approval, on the label files and any map or region file
only. Recorded in the venue protocol before step 2.

- **Completeness:** frames, boxes, identities, frame size and frame rate, and
  any gaps in tracks.
- **Turning split:** each labelled vehicle is classed exactly as on Urban1. It
  is **turning** if the direction from the mean centre of its first quarter of
  frames to the mean centre of its second quarter, and the same for its last
  two quarters, differ by more than **45 degrees**. Vehicles that move less than
  20 pixels in either half are unclassified. This definition is not tuned.
- **Lines and reference crossings,** placed as in the next section.
- **Go or stop:**
  - At least **30 reference crossings by turning vehicles**: go on to step 2.
  - Fewer than 30 turning crossings, but at least 30 crossings in all: the venue
    **cannot judge turning traffic**. It is not run as a turning test. The
    owner may choose to run it as a plain harm check, under the same rules,
    reported as such.
  - Fewer than 30 crossings in all: **inconclusive**; stop.

## Counting lines

A junction has several approach roads ("arms"). There is **one line per arm**,
across the arm, so a turning vehicle crosses one line on the way in and
another on the way out. Lines are set by the first rule that applies, and
never from where labelled vehicles go:

1. **From a map or region file supplied with the venue** (lane polygons, a road
   mask or an exclusion map). Each arm is a connected part of the road area that
   reaches the image edge. Its line runs across the arm, at right angles to the
   arm's direction, **halfway between the image edge and the edge of the
   central junction area**.
2. **From the first frame only,** if no such file exists. The first image is
   opened for geometry alone: the junction area and the arms are marked, and the
   lines are placed by the same halfway rule. No detector runs and no label is
   scored before the coordinates are recorded, with the image's SHA-256, in the
   venue protocol.

There are no sensitivity lines. A crossing whose point lies in an area the
venue marks as unlabelled is dropped from the reference and from every
variant. Detections are not filtered.

## Detector

The same pinned YOLOX-X as every earlier venue: SHA-256
`c892d7aaf1c4746d8a4d675bec669a4db4f434b4ee1efb654bc9b353379c7c55`, 640-pixel
input, `legacy` resize with BGR frames, confidence floor 0.10, NMS 0.45, COCO
car, motorcycle, bus and truck, each its own class. If the venue supplies its
own detections and the owner prefers them, that choice is made and recorded in
the venue protocol before any are read. The detector runs in owner-approved
sessions of at most 40 minutes with a 5-minute rest between them, saving
resumable parts. The joined detections are hashed and replayed identically into
every variant.

## Counter, matching and identity

Earlier venues ran at 30 frames per second, so their windows are set here in
seconds and rounded to whole frames at the venue's stated rate:

- The cancel-reversals counter with a **1.0-second** window (30 frames at 30 fps).
- Matching: same direction, at most **0.2 seconds** apart (6 frames at 30 fps),
  crossing points at most **3.9% of the frame width** apart.
- **ID switches:** TrackEval's CLEAR metric at IoU 0.5 against the full labels.

If the venue does not state its frame rate, the step stops until the authors
confirm it.

## Variants

Gate on (the default), gate off, and the aspect-free gate, every other setting
at the library default. Each runs twice, and both runs must give byte-identical
output.

## Decision rule

**Blocks:** if the venue has at least five separate clips, each clip is a
block. Otherwise each clip is cut into five equal blocks of consecutive frames
and like-numbered blocks are pooled. A crossing belongs to the block of its
frame. For each candidate against gate on:

- **Supported** if pooled missed crossings fall; pooled false crossings rise by
  no more than 2, or by 10% of the gain in correct crossings, whichever is
  larger; no block's total errors (false plus missed) rise by more than 2;
  **missed turning crossings rise by no more than 2, or by 5% of the turning
  reference crossings, whichever is larger**; and ID switches rise by no more
  than 10%.
- **No harm** if not supported, but total errors rise by no more than 2, the
  same turning limit holds, and ID switches rise by no more than 10%.
- **Harmful** otherwise. A candidate that breaks the turning limit is
  **harmful for turning traffic**, whatever its other numbers.

If both candidates pass, the aspect-free gate is preferred unless gate off has
at least 10% fewer total errors and no more false crossings: the rule used on
SVMOT and Urban1.

The turning limit is the one change from the Urban1 rule. Urban1's flat limit
of 2 was set for a venue expected to have few turning crossings; a venue that
passes step 1 has at least 30, so the limit also scales with their number.

## What a result allows

One junction venue is a check for harm, not proof of benefit.

- **Gate off harmful for turning traffic:** a default change to gate off is
  blocked, whatever UA-DETRAC shows, until the harm is explained and a new
  frozen test passes. The opt-in [traffic preset](TRAFFIC_PRESET.md) gets a
  written warning about junctions.
- **Gate off supported or no harm:** the "turning traffic is untested" limit in
  the [proposal draft](DEFAULT_CHANGE_PROPOSAL.md) is narrowed to "tested at one
  junction venue". It does not replace UA-DETRAC as the partner venue.
- **Cannot judge turning, or inconclusive:** nothing changes.
- Every number is published with the venue protocol, whatever the result. Only
  code, counts and hashes are published, never the venue's images or labels.

## Order of work for a cleared venue

1. Copy this page to a venue protocol and fill in the sheet below; merge it.
2. Label-only checks (step 1), with the owner's approval; record them.
3. Extend the runner for the venue and test it on made-up files.
4. With the owner's approval each time, and the file, source and size stated:
   the download, the format check, the detector sessions and the comparison.
5. Record the result in the venue protocol and update the proposal draft,
   preset page and test plan.

## Venue sheet (filled in per venue)

| Item | Value |
|---|---|
| Venue and citation | |
| Written permission: from whom, date, what it allows | |
| Clips, frames, frame size, frame rate | |
| Who made and checked the boxes and identities | |
| Every vehicle labelled? (evidence) | |
| Map or region file, if any | |
| Line placement rule used (map or first frame) | |
| Classes counted as vehicles | |
| Expected detector time and number of sessions | |
| Download size and files | |
