# Third source screen, 2026-12-15

A desk screen from public pages, papers and release notes only. **No dataset
file was downloaded, no account was created and no form was filled in.** It
was run because the [4 December decision](DECISION_2026_12_04.md) found no
partner venue, and two of the three backup candidates look weak. The needs are
the six items of the [backup partner venue rule](PARTNER_VENUE_BACKUP_RULE.md),
which is unchanged. Sources judged in the
[evidence gate](REAL_TRAFFIC_EVIDENCE_GATE.md), the
[turning screen](TURNING_TRAFFIC_SCREEN.md) and the
[30 November screen](SOURCE_SCREEN_2026_11_30.md) keep their status there.

## Two leads

| Item (from the rule) | [I24-3D](https://github.com/I24-MOTION/I24-3D-dataset) (Nashville, USA) | [SVMOT](https://zenodo.org/records/19468203) training scenes |
|---|---|---|
| 1. Written terms | unknown: the I-24 MOTION data agreement allows free academic use, but its page does not name I24-3D | met: CC BY-NC 4.0 |
| 2. Fixed cameras, untouched footage | met: pole-mounted motorway cameras, never used here | met for 14 of 21 sequences; 7 were looked at earlier (corrected 2026-12-23: this said 16 and 5) |
| 3. Every vehicle labelled, by or checked by people | in part: every visible vehicle, by hand or checked by hand, but as 3D boxes that must be projected into the image | unknown: the release does not say how labels were made |
| 4. At least 10 clips, 3 sites, 200 crossings | unknown: about 50 camera clips of 60 to 90 seconds on 3 poles; crossings not counted | unknown: 16 clips from 4 scenes; crossings not counted |
| 5. Frame rate | met: 30 | met: 30 |
| 6. Laptop budget (10 hours) | not met whole: about 26 hours; a fixed sample of about 14 clips would fit | met: 18,650 frames in all 21 sequences, at most 7 hours (*corrected:* first written as 5) |
| **Qualifies today** | **no** | **no** |

Compute uses the pace planned for Urban1 (23,435 frames in about 6 hours).
*Corrected later on 2026-12-15:* the SVMOT figure now uses the pace measured on
its own test scenes, 1.3 seconds per frame, which is slower.

### I24-3D: the stronger lead

- 57 minutes of 4K video in three scenes (free-flowing, snowy and congested
  traffic), 720 vehicles and 877,000 boxes, with over 275 hours of hand
  labelling ([paper](https://arxiv.org/abs/2308.14833)). Each label is marked
  as clicked by hand, interpolated and then inspected, or sampled from a curve.
- **Weak point 1: projected boxes.** Labels are 3D boxes in road coordinates.
  The release includes each camera's projection, so image boxes can be
  computed, but they would be ours, not the annotators'. Any protocol must fix
  that step and check it on labels alone.
- **Weak point 2: clips are not independent.** The cameras cover one 2,000-foot
  stretch at the same moments, so the same vehicles appear in many clips. A
  sign test that treats each clip as separate would overstate the evidence. A
  protocol must deal with this, for example by using one camera per pole per
  scene, which leaves at most 9 clips, fewer than the rule's 10.
- **Access:** through a free account that the owner would have to request. It
  is not confirmed that the account includes I24-3D.
- This is a different release from the I24V video set, which the evidence gate
  holds because only 270 vehicle passes have corrected truth.

### SVMOT training scenes: useful, but not as the partner venue

Our [SVMOT test](SVMOT_GATE_TEST_PROTOCOL.md) used only the publisher's nine
test sequences (scenes 5 and 6). The 21 training sequences come from four other
scenes, and no tracker comparison has run on them. Five were looked at in
earlier checks and would be left out: `seq_01_evening`, `seq_04_morning`,
`seq_13_evening`, `seq_17_evening` and `seq_20_evening`.

**Recommendation: do not use them as the partner venue.** The backup rule was
fixed so that a replacement "cannot be picked after seeing which answers, or
which results, look favourable". SVMOT's test scenes already gave gate off its
largest gain, from 23 missed crossings to 4. Choosing the same dataset again,
knowing that, is what the rule was written to prevent, even though its wording
does not forbid it. The scenes also share a publisher, labelling process and
traffic type with the ones already used.

They are still worth running as **extra evidence**, under a frozen protocol
that says so: four new camera views, terms already clear, and enough clips to
see whether the SVMOT result was a property of two scenes. It could also show
harm. It would not move the default on its own.

## Screened and not usable

| Source | Why not |
|---|---|
| [BMD-45](https://arxiv.org/abs/2604.24419) (Bengaluru CCTV) | Detection labels on single images, no track identities |
| Intersection-Flow-5K | Detection labels on single images, no track identities |
| DriveInfra60 ([Zenodo](https://zenodo.org/records/20789554)) | Closed test track, not traffic; truth from satellite positioning |
| Dual-modal Roadside Traffic ([Zenodo](https://zenodo.org/records/21070857)) | Detection only |
| Int2sec (2024) | Roadside lidar, no camera video |

No new source of turning traffic at a junction was found.

## Next steps

1. **Ask the I24-3D authors** whether the data agreement covers it, how to get
   it, and whether projected boxes are suitable for an image-space test.
2. **Ask the SVMOT author** how the labels were made and checked.
3. **If the owner agrees, freeze a protocol for the SVMOT training scenes** as
   extra evidence. *Done 2026-12-15:*
   [frozen protocol](SVMOT_EXTRA_SCENES_PROTOCOL.md). The first download would be the label and mask files only,
   to count crossings, and needs the owner's approval with its size stated.
