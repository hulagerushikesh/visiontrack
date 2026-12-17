# LoRFT gate test — draft protocol

**Closed 2026-12-17: LoRFT does not qualify.** The label check found **187
reference crossings, and the rule needs 200**
([result](#result-of-the-label-check-2026-12-17)). No video was downloaded and
no tracker was run. The rest of this page is kept as it was written.

**Draft, 2026-12-16. Not frozen, and nothing may run under it.** No LoRFT
video, label or map file was opened to write it. It uses only the dataset's
public description and file listing, while a download link is awaited, so
that a qualifying answer can be acted on quickly. It is frozen by a dated note
here, after the [conditions](#before-it-can-be-frozen) are met and before any
video is opened.

LoRFT is a candidate under the
[backup partner venue rule](PARTNER_VENUE_BACKUP_RULE.md). It **does not
qualify today**. That rule is unchanged, and it wins wherever this page
differs from it.

## The question

Does switching the motion gate off make the tracker count fast expressway
traffic better than the default, at many separate camera sites?

## What the dataset says about itself

From the [LoRFT repository](https://github.com/YvfanZhu/LoRFT), read
2026-12-16:

- 22 expressway scenes, 60 clips, 366,109 frames, fixed cameras, 25 frames per
  second, 1920×1080.
- 6,600 trajectories and 2,694,888 boxes, described as manually verified.
- The labels were made at 352×288 and scaled up, so each box edge is only known
  to about 5 pixels across and 4 down.
- Each scene has one map file with road centrelines and boundaries.
- **Videos, labels and map files are all under the controlled-access terms**,
  not the code's MIT licence. So the label files also stay closed until the
  terms are agreed, although they can be seen publicly.

## The main doubt

The release describes selected pairs of "observed" and "reference" track
segments, and averages only about 7 boxes per frame. Both suggest that some
vehicles have no label. Each unlabelled vehicle that crosses the line would be
scored as a false crossing. That could make the better tracker look worse, so
two checks below can stop the test, whatever the authors answer.

## Before it can be frozen

All of these, in writing:

1. The authors say that **every vehicle** in the labelled clips is labelled.
2. The terms allow local, non-commercial research use and publishing aggregate
   counts. If an agreement must be signed, the owner reads it and decides.
3. The download size is known, and the owner has approved the file, source and
   size.
4. The map format has been read, and the line rule below written as tested code.

If the answer to item 1 or 2 is no, LoRFT is ruled out and this draft is closed.

### The authors' answers, 2026-12-16

Received by email. No rule on this page changes, and it is still not frozen.

| Condition | Status |
|---|---|
| 1. Every vehicle labelled | **Answered yes:** "all vehicles that can be visually identified in each frame" are annotated, not only selected trajectories. The label check by eye below still applies, because small, distant vehicles may have been left out |
| 2. Terms | **Partly open.** The one-page agreement allows scientific or academic research only, and forbids commercial or promotional use and redistribution. It does not mention publishing aggregate counts. *Later on 2026-12-16* the owner signed it and wrote that the signature rests on being allowed to publish code, aggregate results and checksums, and that nothing is downloaded until the authors confirm this. No answer yet |
| 3. Download size and approval | **Open.** Size not stated |
| 4. Map format and line rule | **Code ready, not yet tried on a real map.** See [the label-stage code](#the-label-stage-code-2026-12-16). The map files stay closed until the terms are confirmed |

An independent researcher may apply. The video link is sent only after the
request form and the signed agreement. The agreement also says that access can
end at any time without notice and that disputes fall under the jurisdiction of
the People's Republic of China. Signing was the owner's decision.

## Which frames: a fixed sample

All 366,109 frames would need about 130 hours of detector time, against the
10-hour limit in the backup rule. So the sample is set by rule, from file names
alone:

- **One clip per scene: the clip whose name ends in `_1`.** Every one of the 22
  scenes has one.
- From it, the **middle 1,250 consecutive frames** (50 seconds). A shorter clip
  is used whole.

That is at most **27,500 frames**, about **9.9 hours** at 1.3 seconds each.
Every site counts once, so each gives one unit of the sign test. No clip is
swapped or added after any label is read.

## Order of work

1. **Labels and maps only**, for the 22 sampled clips. Set the lines from the
   maps, then count the reference crossings.
2. **Size check.** The backup rule needs at least **200 reference crossings**,
   10 clips and 3 sites. Below that, LoRFT does not qualify, the count is
   published, and no video is downloaded.
3. **Gap check.** The observed and reference segments of one vehicle may have a
   gap between them. A crossing is *unclear* if the vehicle has no label for
   more than 0.2 seconds around the moment it passes the line. If more than
   **5%** of reference crossings are unclear, the test stops.
4. **Video**, with a per-file SHA-256 receipt.
5. **Label check by eye, before any detector run.** In each sampled clip, at
   the first, middle and last sampled frame, count the vehicles within one
   vehicle length of the line and how many of them have no label. If more than
   **5%** of them have none, the test stops and LoRFT is ruled out.
6. **Detector**, in sessions of at most 40 minutes with 5-minute rests, then
   one **run** of the comparison.

Steps 1, 4 and 6 each need the owner's approval.

## Counting line

One line per scene, from its map file alone and never from where labelled
vehicles go: across the road, at right angles to the centreline, at half the
road's length in the image, reaching from boundary to boundary. Where a map has
several roads, as at a merge, the longest centreline sets the place and the
line spans every road there. The exact construction is fixed when the map
format is read, before any label is.

## The label-stage code, 2026-12-16

Steps 1 to 3 above are written as
[`experiments/lorft_gate.py`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/lorft_gate.py)
and tested on made-up maps and labels only. The map layout was taken from the
MIT-licensed code in the LoRFT repository, not from a map file. Writing it
settled these details, before any LoRFT file was opened:

- **Road length** counts only the part of a centreline inside the image.
- **Road direction** at the line is the straight line between the points 5% of
  the road's length before and after its middle, so one uneven map point cannot
  tilt it.
- **Line ends** are the outermost places where a boundary meets the line. If
  one side has no boundary, the code stops and the case is settled by a dated
  note, not by guessing.
- **Short label gaps are filled.** The counter compares neighbouring frames, so
  a vehicle with even one unlabelled frame at the line would silently vanish
  from the reference, and a correct count would be scored as false. Gaps of up
  to 0.2 seconds (5 frames) are filled in a straight line. Only longer ones are
  *unclear*. Unclear crossings are left out of the reference, and never count
  towards the 200.
- **Order is enforced:** lines before labels, lines fixed once counted, and no
  counting once a video folder exists.

If a real map file turns out different, the code is adjusted and the change
noted here before the freeze.

### The lines on the real maps, 2026-12-17

The authors confirmed in writing that code, aggregate results and checksums may
be published if the paper is cited and no dataset material is shared. The owner
then approved downloading the 22 map files (9.5 MB) and the 22 sampled label
files (26.5 MB) from the LoRFT repository, commit `fd281552ae6f`. **This section
was committed after the maps were read and before any label file was
downloaded.**

- The map layout matched the code. Every scene got a line and none needed a
  decision by hand.
- **One rule changed: a ramp no longer sets the line's place.** In 3 of the 22
  scenes (G0512-K82, G5013-K141, S8-K75) the longest centreline was a ramp. In
  two of them the line covered only that ramp, and in the third it ran almost
  along the main road instead of across it. The longest of the two *main-road*
  centrelines is now used. Ramp boundaries still count, so the line still spans
  a ramp beside the road. The other 19 lines did not move.
- **Most lines cover one direction of travel.** The two carriageways spread
  apart in the picture, so a line at right angles to one usually ends where the
  other begins. This follows from the rule and is kept.
- SHA-256 of the lines file: `17a45d82825290a09c4c6c2660627a8a677c517bd12960d6f8cd1447240e118f`.

### Result of the label check, 2026-12-17

| Check | Needed | Found | Met |
|---|---|---|---|
| Camera sites and clips | 3 sites, 10 clips | 22 sites, 22 clips | Yes |
| Reference crossings | at least 200 | **187** | **No** |
| Unclear crossings | at most 5% | 0 | Yes |

By [step 2](#order-of-work), LoRFT does not qualify as the partner venue and no
video is downloaded. A separate recount, sharing no code with the first, also
gave 187.

- **Why so few:** each scene gives 50 seconds and, in most, one direction of
  travel. The 22 samples hold 622 labelled vehicles, and 187 of them cross the
  line.
- **The ramp change did not decide this.** The first lines, with a ramp setting
  the place in three scenes, give 161, which is also too few.
- **One fix after the labels arrived:** the clip description files give no frame
  rate, so the code now relies on the 25 stated in the README. It still stops if
  a file states another rate. Nothing had been counted at that point.
- **The sample is not widened now.** A longer sample would probably pass 200,
  but the size was fixed before the labels were read, and changing it after
  seeing a near miss is what the rule exists to prevent.
- SHA-256 of the count file:
  `1105e29831d22d284ad0958c826aaa466f1951b05a117af41cf8618c5b6373a0`.

This says nothing about the motion gate, and it is no criticism of the dataset,
which was made for a different task. The test was never run.

## What is unchanged

The pinned YOLOX-X file and settings, the cancel-reversals counter, the three
variants (gate on, gate off, aspect-free gate) and two byte-identical runs of
each, as in the [SVMOT test](SVMOT_GATE_TEST_PROTOCOL.md). Time windows are set
in seconds, as in the [junction template](JUNCTION_TEST_TEMPLATE.md). At 25
frames per second they are:

| Setting | Value here |
|---|---|
| Cancel-reversals window | 1.0 second, 25 frames |
| Matching, time | 0.2 seconds, 5 frames |
| Matching, distance | 3.9% of the frame width, 75 pixels |
| ID switches | TrackEval's CLEAR metric at IoU 0.5 |

Coarse labels can lower the box overlap for small, distant vehicles. That
affects ID switches in all three variants alike, and is reported as a limit.

## Decision rule

The [UA-DETRAC rule](UA_DETRAC_TEST_PROTOCOL.md#decision-rule), unchanged, with
each clip as one unit. A candidate is **supported** against gate on only if all
four hold:

1. pooled missed crossings fall;
2. pooled false crossings rise by no more than 2, or 10% of the gain in correct
   crossings, whichever is larger;
3. a one-sided sign test at 5%, across clips whose total errors differ, favours
   it;
4. pooled ID switches rise by no more than 10%.

Otherwise it is **not supported**. The preference rule between the two
candidates is the same too.

## What a result would allow

If LoRFT qualifies, its result fills the partner-venue row of the
[default-change proposal](DEFAULT_CHANGE_PROPOSAL.md), and that page's decision
table applies. The owner still decides. It would say nothing about turning
traffic: these are expressways, with merges at most.

Only code, counts and hashes would be published.
