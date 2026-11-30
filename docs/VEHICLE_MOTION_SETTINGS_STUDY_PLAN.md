# Study plan: why pedestrian motion settings fail on vehicles

**Plan written 2026-11-30. Not started, not frozen.** This is Direction 1 of the
2026-11-30 research landscape review, planned for January 2027. It changes no
rule, verdict, default or published number. The confirmatory part becomes a
frozen protocol only when the step below says so, before any held-out data is
opened.

## The question

The tracker's motion settings come from pedestrian tracking: the box is
described by its height and its width-to-height ratio, the allowed change in
that ratio is a fixed 0.1, and the allowed change in position grows with box
height. Our traffic tests found that switching the motion gate off helps on
vehicles, and the [gate-miss explanation](GATE_MISS_EXPLANATION.md) found why:
large vehicles are refused mainly for changing shape, and small, fast ones for
moving sideways further than their size allows.

So the question is: **is gate off the right answer, or are the gate's
pedestrian settings simply wrong for vehicles?** If settings scaled for vehicles
keep the gate's protection and recover the crossings it loses, that is a
general, reusable finding. If every principled fix still loses to gate off,
that is a clean negative result, and it backs the default-change proposal.

## Why it is worth doing

- The only published comparison of the two box descriptions (BoT-SORT, 2022)
  was on pedestrians, with a gain its authors could not fully explain.
- A deeper [literature check](VEHICLE_GATE_LITERATURE_CHECK.md) (2026-11-30)
  found no image-box vehicle test that separates gate on, gate off or the box
  description. The closest precedent is the 2020 AI City counting winner,
  which widened the gate for vehicles. It also found that the official
  ByteTrack and BoT-SORT code never call the gate, so gate on is
  VisionTrack's own deviation from the reference trackers.
- A recent preprint (ARC-SORT, October 2026, not peer reviewed) found a hard
  gate hurts on sports video and that widening the tolerance helps.

## Candidates

At most **four** candidates, fixed before development starts, each built as an
experiment-only tracker like the aspect-free gate. The library default and its
code do not change.

| Candidate | What changes | Why |
|---|---|---|
| W/H box | The filter tracks width and height instead of ratio and height, with BoT-SORT's allowances scaled by width and height, and the gate kept on | Removes the pedestrian-sized ratio allowance at its root. It changes two things at once, as BoT-SORT did, so a result says which pair helped, not which half |
| Scaled ratio | The allowed ratio change is scaled to the vehicle's own ratio instead of a fixed 0.1 | The fixed 0.1 is about a quarter of a pedestrian's ratio but a twentieth of a car's |
| Pixel floor | The allowed position change never falls below a fixed number of pixels | Small, fast vehicles get too narrow an allowance today. Close to the 2020 AI City winner's widened gate, which the write-up must cite |
| Scaled ratio + pixel floor | Both of the above | The two causes found in the miss explanation together |

Gate on (default), gate off and the aspect-free gate are run alongside as
references.

## Two phases, kept apart

**Phase 1: development (January), on data already used.**

- **Venues:** RoundaboutHD (4 cameras) and SVMOT (9 sequences), whose cached
  detections are already on the laptop. RoundaboutHD's authors confirmed on
  2026-11-20 that the MIT licence covers all its assets
  ([record](REAL_TRAFFIC_EVIDENCE_GATE.md#roundabouthd-publisher-answers-2026-11-20)).
- **Not used for development:** GRAM-RTM and Urban1. Their authors allowed
  test use, not tuning, so they are reported only after the settings are fixed.
- **What is set here:** each candidate's one number (for example the pixel
  floor), chosen on development crossings only, from a short list fixed before
  the first run.
- **Pedestrian guard:** MOT17 val-half HOTA (a standard tracking score) must
  not fall by more than 0.5 against the default. DanceTrack is reported for
  information.
- **Output:** a dated development record and the one candidate carried forward.
  Development results are hypotheses, not evidence.

**Phase 2: confirmation, on video no comparison has touched.**

- **Freezing:** the carried-forward candidate, its number, and a written
  prediction are frozen in a protocol **before** the held-out venue's data is
  opened.
- **Venue:** UA-DETRAC if it clears, or the
  [backup partner venue](PARTNER_VENUE_BACKUP_RULE.md), always after its own
  gate test has run under its frozen protocol, so this study cannot affect
  that test. The two protocols may run in the same session only if both were
  frozen before any of the venue's files were opened.
- **Prediction to be frozen (draft):** the candidate recovers at least half of
  the extra correct crossings that gate off gains over gate on, with false
  crossings within the usual allowance and ID switches no more than 10% above
  gate on. It is then compared with gate off under the existing preference
  rule.
- **Either outcome is reported.** If the candidate fails, gate off stands and
  the default-change proposal is stronger for it.

## Compute and data handling

- Tracking replays of cached detections only: no detector runs and no
  downloads in Phase 1. Each replay takes minutes on the laptop, well under 1
  GB of memory; one job at a time.
- Datasets stay owner-local; only code, counts and hashes are published. Every
  run is repeated and must give byte-identical output.

## Where it could be published

If the confirmatory result is clear either way, a short paper for **TMLR**,
which judges whether claims are backed by evidence rather than novelty, or the
**AI City workshop at CVPR** if it is framed around counting. The decision to
write it up is the owner's.

## Order of work

1. Check the claim that no vehicle ablation exists (a deeper literature
   search). *Done 2026-11-30:* [record](VEHICLE_GATE_LITERATURE_CHECK.md);
   none found, with two unverified vehicle tables noted. *Corrected
   2026-11-30:* RoundaboutHD's licence was already
   confirmed by its authors, so it needs no new request.
2. Write the four candidates as experiment-only trackers, with tests on made-up
   data. *Done 2026-11-30:* `experiments/vehicle_motion_settings.py`. On a
   made-up turning car and a made-up small, fast car, each candidate keeps one
   identity exactly where it was designed to (W/H box and the combination on
   both; scaled ratio on the turn only; pixel floor on the small car only),
   while the default gate breaks both. With its settings switched off the
   filter matches the library filter to 12 digits. The proposed lists for each
   candidate's one number (pixel floor 1.5, 2, 3 or 4 px; reference ratio
   0.3, 0.4 or 0.5) are frozen in the development record before the first
   run. No real data has been touched.
3. Phase 1 development runs and the development record. *Done 2026-11-30,
   early, with the owner's go-ahead:* [record](VEHICLE_MOTION_SETTINGS_DEVELOPMENT.md).
   The scaled ratio (reference 0.3) is carried forward; the W/H box failed the
   pedestrian guard and the pixel floor changed nothing.
4. Freeze the Phase 2 protocol before any held-out data is opened. *Done
   2026-11-30, with the owner's go-ahead:*
   [protocol](VEHICLE_MOTION_SETTINGS_CONFIRMATION_PROTOCOL.md). It runs on
   the partner venue, after that venue's own gate test, on the same saved
   detections. No held-out file has been opened.
5. Run Phase 2 when a held-out venue is cleared and its gate test is done.

## Owner decisions

- Approve starting Phase 1 in January.
- Approve the held-out venue and its download when the time comes.
- Decide whether to write up the result.
