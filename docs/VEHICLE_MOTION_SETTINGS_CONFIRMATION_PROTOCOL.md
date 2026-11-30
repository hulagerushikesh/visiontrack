# Vehicle motion settings: Phase 2 confirmation — frozen protocol

**Frozen 2026-11-30, before any held-out venue's file is downloaded, opened or
inspected.** This is step 4 of the
[study plan](VEHICLE_MOTION_SETTINGS_STUDY_PLAN.md). It fixes the one
candidate, its number, the prediction and the decision rule before the
confirmation data exists on the laptop. Any later change must be a dated
amendment written before the venue's first tracker run. After that run, no
rule may change. It changes no rule, verdict, default or published number,
and it cannot change the venue's own gate test.

## What is being confirmed

The [development record](VEHICLE_MOTION_SETTINGS_DEVELOPMENT.md) carried one
candidate forward: the **scaled ratio**, with **reference ratio 0.3**. The gate
stays on, but the allowed change in a box's width-to-height ratio is scaled to
the box's own ratio instead of a fixed pedestrian-sized 0.1. Nothing else
changes; every other tracker setting is the library default.

The candidate is the code in `experiments/vehicle_motion_settings.py` as
merged on 2026-11-30 (SHA-256 `64ac4c00…681c81`). The runner checks this hash
and stops if the file has changed. The number 0.3 is the end of the frozen
development list; it is not extended or re-tuned here.

## The prediction, written before the data

On held-out fixed-camera traffic video, measured against gate on (the
default), the scaled ratio:

1. **recovers at least half** of the extra correct crossings that gate off
   gains over gate on;
2. adds **no more false crossings than 2, or 10% of gate off's gain**,
   whichever is larger;
3. keeps pooled **ID switches no more than 10% above** gate on.

All three must hold for the prediction to be **confirmed**. Otherwise it is
**not confirmed**. In development it recovered 87% of gate off's gain, with one
extra false crossing and half of gate on's ID switches. We also expect,
as in development, that gate off will have fewer total errors but more false
crossings than the scaled ratio. That second expectation is recorded but
decides nothing.

**Too little to recover.** If gate off gains fewer than **10** correct
crossings over gate on, pooled, there is nothing meaningful to recover, and
the prediction is reported as **inconclusive**. If the venue's own test stops
or is inconclusive (format check fails, too few crossings), this study stops
with it.

## Venue

The **partner venue** of the gate test, chosen by the
[backup rule](PARTNER_VENUE_BACKUP_RULE.md): UA-DETRAC if its terms clear, or
the backup venue that rule selects. Whichever it is, this study borrows
everything from that venue's own frozen protocol, unchanged: the sequences or
clips, the supplied or pinned detections, the counting lines, the counter and
its reversal window, the matching limits, the ignored regions, and the
ID-switch method. The scaled ratio replays **the same saved detections** as
the gate test.

Order: the venue's gate test runs first, under its own protocol, and its
result is saved before this study's run starts. This study's runner replays
gate on and gate off again and **stops unless their outputs are
byte-identical** to the gate test's saved outputs, which proves both runs used
the same inputs and code. Both may run in the same session, as the study plan
allows, because both protocols are frozen before any of the venue's files is
opened.

For UA-DETRAC that means the half-height line decides, the 40% and 60% lines
and the plain counter are reported as sensitivity only, and the counting unit
for the sign test is the sequence. For a backup venue, its own protocol names
the same things, and a short runner note adds this study's adapter before its
images are opened.

## Decision rule

**Step 1, the prediction:** the three conditions above, on the main line with
the venue's main counter.

**Step 2, the venue rule:** the scaled ratio is also judged against gate on by
the venue's own four conditions, exactly as the gate test judges gate off
(missed crossings fall; false crossings within 2 or 10% of its own gain; a
one-sided sign test at 5% across units whose total errors differ; ID switches
within 10%). That gives **supported** or **not supported**.

**Step 3, against gate off,** using the existing preference rule. If both the
scaled ratio and gate off are supported, the scaled ratio is preferred unless
gate off has at least 10% fewer pooled total errors **and** no more pooled
false crossings. If only one is supported, that one is preferred. If neither
is, gate on stays.

Every outcome is published in full: pooled and per-unit counts, ID switches,
output hashes and the sensitivity tables.

## What a result allows

- **Prediction confirmed and the scaled ratio preferred over gate off:** the
  study's answer is that the gate's pedestrian ratio setting, not the gate
  itself, was the problem for vehicles. A second option may be added to the
  default-change proposal, for the owner to weigh against switching the gate
  off. It already passed the pedestrian guard in development (MOT17 HOTA 47.74
  against 47.78), and the guard is repeated on any release candidate.
- **Prediction confirmed but gate off preferred:** the scaled ratio is a real
  partial fix, but switching the gate off remains the better answer on
  vehicles. Reported as such.
- **Prediction not confirmed:** no principled pedestrian-to-vehicle fix was
  shown to keep half of what gate off gains. Gate off stands, and the
  default-change proposal is stronger for it.
- **Inconclusive:** reported with the reason; nothing changes.

None of these outcomes changes the partner venue's own verdict on gate off or
the aspect-free gate.

## Supporting check (decides nothing)

The study plan kept GRAM-RTM and Urban1 out of development because their
authors allowed test use only. Now that the number is fixed, the scaled ratio
may also be replayed on their saved detections, under each venue's own frozen
counting rules, and reported beside the confirmation as supporting evidence.
Those venues have been used for gate tests before, so this check cannot
confirm or refute the prediction. It may run any time after this protocol is
merged, with the owner's go-ahead.

## Runner and compute

`experiments/vehicle_motion_settings_confirm.py`. It holds the prediction and
decision rule, the candidate-file hash check, and the UA-DETRAC adapter,
tested on small made-up files only. Tracking replays of saved detections only:
no detector runs and no downloads beyond what the venue's own protocol has
approved. One job at a time, sessions of at most 40 minutes. The venue's files
stay owner-local; only code, counts and hashes are published.
