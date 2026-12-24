# Traffic preset — opt-in, not a default change

**Added 2026-11-22, at the owner's request.** `preset("traffic")` is ByteTrack
with the Mahalanobis motion gate switched off (`use_mahalanobis_gating=False`).
Every other setting is the library default. The default itself does not change:
`TrackerConfig()` still has the gate on.

```python
from visiontrack import ByteTracker, preset

tracker = ByteTracker(preset("traffic"))
tracker = ByteTracker(preset("traffic", max_age=60))  # tweaks still compose
```

The C++ package needs no change: it already accepts the same switch, and the
preset only sets it.

## Why

The default gate is tuned for slow pedestrians. On fixed-camera vehicle video
it stopped tracks from confirming on fast vehicles near the camera, so they
were missed at the counting line. Four frozen tests on video that no earlier
comparison had touched have judged switching it off. **Three supported it and
one did not.** The three that did:

| Frozen test | Reference crossings | Missed: gate on → off | False: gate on → off | ID switches: on → off |
|---|---|---|---|---|
| [GRAM-RTM](GRAM_RTM_TEST_PROTOCOL.md), 2 sequences | 502 | 30 → 24 | 2 → 1 | not measured |
| [SVMOT](SVMOT_GATE_TEST_PROTOCOL.md), 9 sequences | 99 | 23 → 4 | 2 → 2 | 583 → 244 |
| [GRAM-RTM Urban1](GRAM_RTM_URBAN1_TEST_PROTOCOL.md#result-recorded-2026-11-30), two-way street (added 2026-11-30) | 272 | 169 → 112 | 8 → 13 | 2,694 → 2,212 |
| **Together** | **873** | **222 → 140** | **12 → 16** | |

**The one that did not** (*added to this page 2026-12-15; it was missing
here, though the [release notes](RELEASE_NOTES_0.6.0.md) and the
[test plan](TRAFFIC_GATE_TEST_PLAN.md) list it*): on
[RoundaboutHD](REAL_TRAFFIC_EVIDENCE_GATE.md), three near-camera roundabout
views with 245 crossings, missed crossings fell from 69 to 22 and false ones
rose from 3 to 6. But its rule, fixed in advance, said no camera may get worse,
and one did, by a single error (5 to 6). The verdict was **not supported**. It
is left out of the total above because it used its own rule and supplied
detections.

**A repeat inside SVMOT** (*added 2026-12-16*): on 16 more sequences from four
other SVMOT scenes, with 457 crossings, missed crossings fell from 82 to 19,
false ones from 5 to 2 and ID switches from 2,220 to 570
([result](SVMOT_EXTRA_SCENES_PROTOCOL.md#result-2026-12-16)). It is left out of the total above
because it repeats a dataset already known to favour the preset, so it is not a
fifth independent test.

On pedestrians, MOT17 val-half moved from 47.78 to 47.97 HOTA with the gate
off, and ID switches from 190 to 185, so the preset is not known to hurt
people tracking either.

## What it does not show

- **Not a default change.** The [traffic gate test plan](TRAFFIC_GATE_TEST_PLAN.md)
  needs a partner venue first. UA-DETRAC was the choice, but its authors have not
  answered, so since 2026-12-15 that counts as a no and no
  [backup venue](PARTNER_VENUE_BACKUP_RULE.md) qualifies yet
  ([decision note](DECISION_2026_12_04.md)). The
  [draft proposal](DEFAULT_CHANGE_PROPOSAL.md) waits for one.
- **Straight roads only.** The three supporting venues are elevated views of mostly
  straight roads; Urban1 was meant as a junction but has no turning crossings. Turning traffic at busy junctions, which the gate was designed for, is
  untested. *2026-12-19:* recorded as an open limit; no junction venue was in
  reach, and the search has stopped until a new source appears.
- **One detector per venue.** GRAM-RTM (including Urban1) and SVMOT used the pinned YOLOX-X.
  *2026-12-01:* a [second-detector check](GRAM_RTM_SECOND_DETECTOR_PROTOCOL.md#result-2026-12-01)
  reran GRAM-RTM's motorway sequences with YOLOX nano. Gate off was again supported and did no
  harm, but its gain shrank from six crossings to one. The size of the benefit depends on the detector.
  *2026-12-24:* on [SVMOT and Urban1](HARD_SCENES_SECOND_DETECTOR_PROTOCOL.md#result-2026-12-24) the same small
  detector recovered 108 crossings of 828 with the gate off, against 139 with YOLOX-X.

## What stayed the same

The lineage presets (`PRESET_NAMES`), the tracker zoo and benchmark runs, all
frozen protocols and every published result are unchanged. The traffic preset
lives in a separate list, `USE_CASE_PRESET_NAMES`.
