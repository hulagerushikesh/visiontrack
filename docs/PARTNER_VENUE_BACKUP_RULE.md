# Backup partner venue — the rule, fixed in advance

**Fixed 2026-11-30, before UA-DETRAC or any of the newer sources has
answered.** It decides which dataset would replace UA-DETRAC as the partner
venue for the [proposal to switch the gate off](DEFAULT_CHANGE_PROPOSAL.md) if
UA-DETRAC cannot be used. Fixing it now means the replacement cannot be picked
after seeing which answers, or which results, look favourable. Any change must
be a dated note written before the first reply from a candidate below.

## Why a partner venue matters

The three finished venues that supported gate off (GRAM-RTM, SVMOT and Urban1)
are supporting evidence. The proposal goes to the owner only after one larger,
confirmatory test, frozen in advance, with enough separate clips for a sign
test. UA-DETRAC was chosen for that role. Its
[decision table](DEFAULT_CHANGE_PROPOSAL.md#decision-table) says that if the
test is stopped, "the plan needs another partner venue". This page is that
plan.

## When the rule applies

- UA-DETRAC refuses in writing, or its terms forbid this use, or its
  [format check](UA_DETRAC_TEST_PROTOCOL.md) fails: the backup becomes the
  partner venue.
- **No reply by 2026-12-04:** as the
  [two-week plan](PLAN_WHILE_UA_DETRAC_PENDING.md) says, the plan proceeds as if
  the answer is no, and the backup is prepared.
- **A late yes from UA-DETRAC:** if it arrives before the backup's first
  tracker run, UA-DETRAC stays the partner venue and the backup becomes extra
  evidence. If it arrives after, the backup stays the partner venue and
  UA-DETRAC runs as extra evidence under its own frozen protocol. Both results
  are published either way.

## What a backup must have (all of these)

1. **Written terms** from the authors or a published licence that allow local,
   non-commercial research use and publishing aggregate counts.
2. **Fixed cameras**, on footage no VisionTrack comparison has touched.
3. **Every vehicle labelled** with image boxes and track identities, made or
   checked by people, confirmed in writing or in the dataset's own description.
   Sets that label only selected vehicles do not qualify.
4. **Size:** at least **10 separate clips from at least 3 camera sites**, and
   at least **200 reference crossings** in total, counted from the labels alone
   with the venue's line rule before any image is opened. Ten clips is the
   fewest that lets a one-sided sign test at the 5% level pass with one clip
   going the wrong way (9 of 10).
5. **A stated frame rate**, or one confirmed by the authors.
6. **Laptop budget:** either supplied detections, or the pinned YOLOX-X
   detector within about **10 hours**, in sessions of at most 40 minutes with
   5-minute rests. A larger set needs the owner's decision before it is chosen,
   or a sample of clips fixed by a rule written before any image is opened.

## If more than one qualifies

In this order: the venue with **more camera sites**; then **more reference
crossings**; then the one whose written permission arrived **first**. A
junction venue that qualifies is also judged by the
[junction template](JUNCTION_TEST_TEMPLATE.md)'s turning rules in the same run.

## How the backup is tested

A venue protocol is written and merged before any of its images is opened. It
uses the [UA-DETRAC decision rule](UA_DETRAC_TEST_PROTOCOL.md#decision-rule)
unchanged, with each clip as one unit of the sign test:

- pooled missed crossings fall;
- pooled false crossings rise by no more than 2, or 10% of the gain in correct
  crossings, whichever is larger;
- a one-sided sign test at 5% across clips whose total errors differ;
- pooled ID switches rise by no more than 10%.

Gate off and the aspect-free gate are both judged against gate on, with the
same preference rule. Counting lines follow the venue type: for straight roads,
one line across the road at half its length in the image, set from a map,
region file or the first frame only; for junctions, the template's one line per
arm. Timing windows are set in seconds as in the template. The proposal's
decision table then applies unchanged, with the backup's result in the
UA-DETRAC row.

## Candidates as of 2026-11-30

Not ranked: none has answered, and each is judged against the list above
when it does.

| Source | Likely weak points against the list | Asked |
|---|---|---|
| LoRFT | Item 3 (labels may cover only selected vehicles); access form wants a university affiliation | 2026-11-30 |
| RPTU junctions | **Ruled out 2026-11-30.** The authors answered the same day: no video can be shared (privacy), and the boxes and track IDs were made automatically by a tracker, so it fails items 2 and 3. Research use of the trajectory files is allowed, with a citation of the website | 2026-11-30 |
| TrafficMOT | Item 1 (no licence stated) | 2026-11-30 |
| TUMTraf Intersection | Item 4 (few clips and one junction); labels mainly 3D; terms forbid sharing derived labels | 2026-11-24 |
| Bath (RoundaboutHD) | Already used in earlier tests, so it fails item 2 | earlier |

*Checked 2026-12-15:* no candidate has replied and none qualifies yet. The
item-by-item reading is in the [decision note](DECISION_2026_12_04.md). The
rule itself is unchanged.

*Checked 2026-12-16:* **LoRFT has answered; it does not qualify yet.** Its
authors say every visually identifiable vehicle is labelled and an independent
researcher may apply, which answers both weak points in the table. Items 1
(publishing counts) and 4 (reference crossings) are still open, and item 6
depends on the fixed sample in its
[draft protocol](LORFT_TEST_PROTOCOL_DRAFT.md#the-authors-answers-2026-12-16).
The rule itself is unchanged.

*Checked 2026-12-17:* **LoRFT is ruled out on item 4.** Its authors allowed
publishing aggregate counts, so items 1 to 3 are met, but its fixed sample holds
187 reference crossings against the 200 required
([result](LORFT_TEST_PROTOCOL_DRAFT.md#result-of-the-label-check-2026-12-17)).
No candidate qualifies today. The rule itself is unchanged.

## If none qualifies by 2026-12-31

The default stays as it is and the proposal is paused, not rejected. The
opt-in [traffic preset](TRAFFIC_PRESET.md) remains the way to switch the gate
off. The pause and its reason are recorded in the proposal draft and the
write-up, and the search starts again only when a new source appears.
