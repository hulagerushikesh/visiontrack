# Proposal: switch the motion gate off by default

**Draft, 2026-11-22. Not approved, not in force.** This proposal is written
ahead of the UA-DETRAC result so that it only needs filling in once that
result exists. Nothing here changes a frozen rule, the library default or any
published number. It may go to the owner for a decision only after the
UA-DETRAC section below is complete.

## The change

Change one default: `TrackerConfig.use_mahalanobis_gating` from `True` to
`False`. Every other setting stays as it is.

The candidate is **gate off**, not the aspect-free gate. Gate off was the
preferred variant in every finished venue in the table below, and it is a switch that already
exists, while the aspect-free gate would add new code to the core. If
UA-DETRAC prefers the aspect-free gate instead, see the decision table below.

Without the Mahalanobis gate, association uses only the IoU test, as the
original ByteTrack does. The change therefore also brings the default closer
to the method the library is named after.

## Evidence so far

All on video that no earlier comparison had touched, under frozen protocols,
with each variant run twice and giving byte-identical output.

| Venue | Status | Missed: on → off | False: on → off | ID switches: on → off | Verdict for gate off |
|---|---|---|---|---|---|
| [GRAM-RTM](GRAM_RTM_TEST_PROTOCOL.md), 2 sequences, 502 crossings | Done 2026-11-21 | 30 → 24 | 2 → 1 | not measured | Supported, preferred |
| [SVMOT](SVMOT_GATE_TEST_PROTOCOL.md), 9 sequences, 99 crossings | Done 2026-11-22 | 23 → 4 | 2 → 2 | 583 → 244 | Supported, preferred |
| [GRAM-RTM Urban1](GRAM_RTM_URBAN1_TEST_PROTOCOL.md#result-recorded-2026-11-30), 1 two-way street camera, 272 crossings | Done 2026-11-30 | 169 → 112 | 8 → 13 | 2,694 → 2,212 | Supported, preferred |
| [UA-DETRAC](UA_DETRAC_TEST_PROTOCOL.md), 40 sequences | **Waiting on the authors' terms** | — | — | — | — |

**One frozen test did not support gate off** (*added here 2026-12-15; this
section had left it out*). On [RoundaboutHD](REAL_TRAFFIC_EVIDENCE_GATE.md),
2026-11-20, 3 cameras and 245 crossings, missed crossings went 69 → 22 and
false ones 3 → 6, but one camera got worse by one error (5 → 6), which its rule
did not allow. It ran before this proposal's plan, on supplied detections, and
did not test the aspect-free gate. It is not one of the two venues the decision
table counts, so that table is unchanged, but the owner should weigh it: the
record is **three supported, one not**.

*Urban1 added 2026-11-30.* It was planned as a turning-traffic test, but the
camera has no turning crossings, so it adds a dense two-way street venue, not
a junction. It is extra evidence only: the decision table below was fixed
before it and is not changed, and UA-DETRAC is still the partner venue. On
Urban1 the aspect-free gate was "no harm", as on GRAM-RTM.

*SVMOT extra scenes added 2026-12-16.* Sixteen more sequences from the same
dataset, in four other scenes with 457 crossings: missed 82 → 19, false
5 → 2, ID switches 2,220 → 570, verdict supported and preferred
([result](SVMOT_EXTRA_SCENES_PROTOCOL.md#result-2026-12-16)). It is extra evidence only and not a
new venue: SVMOT was chosen again knowing its first result, so the record above
still counts three supported and one not. The author confirmed on 2026-12-16
that a detector and tracker made the first labels and people then checked and
corrected every frame, so it stands
([answer and its limit](SVMOT_EXTRA_SCENES_PROTOCOL.md#authors-answer-on-the-labels-2026-12-16)).

**Pedestrians (guard).** MOT17 val-half, development run: HOTA 47.78 → 47.97,
ID switches 190 → 185 ([record](ASPECT_GATE_DEVELOPMENT.md)). The guard allows
a drop of at most 0.5 HOTA. It must be repeated on the release candidate.

## UA-DETRAC result — to be filled in

*Empty until the frozen run is complete. Copy the verdicts and pooled numbers
from the protocol's result section without rewording them.*

- Gate off versus gate on: ___ (missed ___ → ___, false ___ → ___, ID switches ___ → ___, sign test p = ___)
- Aspect-free gate versus gate on: ___
- Preferred by the protocol's rule: ___

## Decision table

Fixed now, before the UA-DETRAC result exists.

| UA-DETRAC outcome | What this proposal does |
|---|---|
| Gate off supported and preferred | **Go ahead** with gate off as the default, subject to the release checks below. |
| Gate off supported, aspect-free gate preferred | **Go ahead with gate off.** It is supported on all three venues, and the aspect-free gate was only "no harm" on GRAM-RTM. Record the preference in the release notes. |
| Only the aspect-free gate supported | **Stop.** The two venues agree on no candidate. The default stays; a new frozen test would be needed. |
| Neither supported | **Stop.** The default stays, and every number is published. |
| Test stopped (terms refused, format check fails) | **Stop.** The plan needs another partner venue before this proposal can go forward. *Added 2026-11-30:* the replacement is chosen and tested by the [backup partner venue rule](PARTNER_VENUE_BACKUP_RULE.md), fixed before any reply; this table then applies with its result. |

## Release checks, if it goes ahead

1. **Pedestrian guard** on the release candidate: MOT17 val-half HOTA must not
   fall by more than 0.5 against the current default. DanceTrack is reported
   alongside it for information only and does not decide anything.
2. **Old behaviour stays one line away.** Add a named preset that restores the
   gate (for example `pedestrian_gate`), and keep `traffic` working as an
   alias of the new default so existing code does not break.
3. **Published numbers stay true.** Every earlier result names the
   configuration it ran with. Results computed with the gate on are labelled
   as such, not silently rerun or replaced.
4. **Pinned files.** The C++ parity fixture and the three web demo traces
   record the gate as on. Each is either pinned to the old setting explicitly
   or regenerated, and each choice is recorded. Earlier result files that
   record the gate as on are left as they are, since they describe what ran.
5. **Release notes** state the change in plain words at the top, with the
   one-line way to get the old behaviour back.
6. **Python release first** (a minor version, since the default output
   changes), then a separate C++ synchronisation milestone. The C++ default
   is also gate on today. Until that milestone, the two packages' defaults
   differ, and the release notes say so.

## Dry run: what moves if the default flips (measured 2026-11-23)

On a local throwaway branch that is never pushed or merged, the one line
`use_mahalanobis_gating: bool = True` was changed to `False`, and nothing else.
Both test suites were then run against it. This measures the work a "go"
decision would create. It is not a result about tracking accuracy.

**Python suite: 45 tests fail, in 11 files.** Everything else passes.

| Group | Tests | What they are | Work if the change goes ahead |
|---|---|---|---|
| Experiments that refuse a changed default | 31 | The continuity-warning scene and the MOT17 case intake check that the default is exactly what they were frozen with, and stop otherwise (28 stop with that message, and 3 more fail because they expected a later error). | Working as designed. Pin each experiment's frozen settings explicitly, with the gate on, so it keeps reproducing what it ran. |
| Tests that assume the gate is on by default | 9 | Aspect-gate development, the frame-rate noise probe, Lab association explanations and the MOT17 case trace. They build `TrackerConfig()` and expect a gate distance, a 9.4877 threshold or a gate rejection. | Name the gate explicitly in each, since they test the gate itself. |
| Pinned Lab output hashes | 4 | The Lab initiation conformance fixture and three preprocessing-version content IDs. Their recorded configuration changes, so the hashes change. | Regenerate them and record the new hashes as a new producer version. Older reports stay valid. |
| Preset guard | 1 | The test that says `preset("traffic")` leaves the default unchanged. | Rewrite it for the new meaning: `traffic` matches the default, and a new gate-on preset restores the old behaviour. |

**C++ suite against the flipped Python: 5 tests fail, 293 pass.** All five
compare C++ defaults with Python defaults on real MOT17 sequences (two full
trajectories, the gate-residual check and two parity-report tests). They fail
because C++ still has the gate on, which is the expected split named in check
6. Either the C++ default flips in the synchronisation milestone, or these
tests name the gate explicitly on both sides until then.

**Parity fixtures: no change.** Both cross-runtime fixtures name the gate
explicitly (one on, one off), so neither moves.

**The three web demo traces: no test fails, but a choice is needed.** They are
fixed files checked by their bytes, and all three record the gate as on. The
match-failure lesson exists to show a motion-gate rejection, so it must stay
pinned with the gate on and say "gate on" rather than "default". The other two
can stay as they are, labelled with the setting they ran with.

**Saved experiment results: no change.** Five result files record the gate as
on. They describe what ran and stay as they are.

**Words to update.** These say or imply that the gate is on by default:
`docs/TRAFFIC_PRESET.md`, `docs/API.md` (the preset line), the presets
docstring, the readiness checklist line "the default still has the motion gate
on", and five website pages that mention the gate (benchmark, crossing
diagnosis, two Lab views and the write-up). Protocols and earlier records stay
as written, because they describe the default at the time.

**Not measured here:** the pedestrian guard (MOT17 val-half HOTA) on a real
release candidate, and DanceTrack. They need full benchmark runs and belong to
check 1.

**Estimate:** about one day of edits for a "go", plus the benchmark runs for
check 1 and a separate C++ milestone.

## What this proposal does not cover

- **Turning traffic at busy junctions.** All four venues in the table are elevated views of
  mostly straight roads. The gate was designed for crossing paths, so this is
  the most likely place for the change to hurt, and it is untested. Urban1
  (2026-11-30) did not close this gap: its camera has no turning crossings.
  *2026-12-19:* recorded as an open limit. No junction venue was in reach by
  the [fixed 2026-12-18 reading](PLAN_DECEMBER_2026.md#decision-points), so
  the search has stopped until a new source appears.
- **Other detectors.** GRAM-RTM (including Urban1) and SVMOT used the pinned
  YOLOX-X; UA-DETRAC
  uses its own supplied detections. *2026-12-01:* a
  [second-detector check](GRAM_RTM_SECOND_DETECTOR_PROTOCOL.md#result-2026-12-01)
  reran GRAM-RTM's motorway sequences with YOLOX nano. Gate off was again
  supported, but its gain shrank from six crossings to one, and the
  aspect-free gate edged ahead. Neither did harm. The size of the benefit
  depends on the detector. *2026-12-24:* the same small detector on SVMOT and
  Urban1 [supported gate off on all three sets](HARD_SCENES_SECOND_DETECTOR_PROTOCOL.md#result-2026-12-24),
  with 108 crossings recovered of 828, against 139 with YOLOX-X.
- **Moving cameras.** Not tested by any venue.

## Owner decisions needed when the time comes

- Approve or reject the change after the UA-DETRAC section is filled in.
- The version number for the Python release.
- The name of the preset that restores the gate.
