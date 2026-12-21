# Plan while data replies are pending, December 2026

Written 2026-11-30. Window: **2026-12-01 to 2026-12-31.** It follows the
[two-week plan](PLAN_WHILE_UA_DETRAC_PENDING.md), whose items are all done,
and assumes replies take days or weeks. The [January plan](PLAN_JANUARY_2027.md),
written 2026-12-21, takes over on 2027-01-01.

## Where things stand

- **Four frozen traffic tests are done.** GRAM-RTM, SVMOT and Urban1 all
  supported switching the gate off; RoundaboutHD did not. The library default
  is unchanged and the opt-in traffic preset is published.
- **Urban1 is closed.** Its result was shared with the dataset authors on
  2026-11-30, as promised. Turning traffic is still untested.
- **Waiting on:** UA-DETRAC (terms, asked 2026-11-20; the partner venue for
  any default change), TUMTraf Intersection (terms, asked 2026-11-24) and
  Bath (RoundaboutHD).

## Track A: widen the data window (owner sends every request)

From the [second source screen](SOURCE_SCREEN_2026_11_30.md):

| Item | Ask | When | Done when |
|---|---|---|---|
| A1. LoRFT | Video access through its request form; the owner reads and decides whether to sign its data-use agreement | This week | Access granted, or terms judged unacceptable |
| A2. RPTU junctions | Email: is video included, were boxes checked by people, what terms apply | This week | Written answer |
| A3. TrafficMOT | Email: terms and file list | This week | Written answer |
| A4. UA-DETRAC reminder | One short reminder if still silent | 2026-12-01 | Sent |
| A5. Follow-ups | One polite follow-up to any request silent for 10 days | From 2026-12-10 | Sent or answered |

**Sent 2026-11-30 by the owner:**

- **A1 LoRFT:** the request form asks for a university email and an
  affiliation, and its data-use agreement could not be read without signing
  in, so the form was **not** filled in and nothing was signed. Instead the
  owner emailed the contact address in the LoRFT README with two questions:
  can an independent researcher apply, and is every vehicle labelled in the
  annotated clips? The public labels hold about 7 boxes per frame on average
  (2,694,888 boxes over 366,109 frames), described as selected
  observed/reference trajectory pairs. If only selected vehicles are
  labelled, unlabelled vehicles would count as false crossings, and LoRFT
  **cannot** be used for the crossing test, whatever the answer on access.
- **A2 RPTU:** emailed to the head of the division, since the dataset page
  names no contact. The page says the tracks were made from video, but lists
  only CSV files for download. **Answered the same day:** the video cannot be
  shared for privacy reasons, and the boxes and track IDs were made
  automatically by a tracker, not by people. Research use of the files is
  allowed if the website is cited. With no video and no human labels, RPTU
  **cannot** be used for a crossing test, so it is closed as a venue; the
  owner sends a short thank-you.
- **A3 TrafficMOT:** no author email is published on the repository, the
  author's site or the paper, and arXiv shows the submitter's address only to
  signed-in users. The owner asked through a public issue on the dataset's
  GitHub repository instead. An earlier issue there (March 2026) has no
  answer, so a reply may be slow. If it is still silent on 2026-12-10, the
  follow-up is an email through arXiv.

**Follow-ups sent 2026-12-15 by the owner (A5):** LoRFT, TUMTraf (turning
traffic only), and TrafficMOT by email to two of the paper's authors. One of
them replied automatically that they are on sabbatical. A
[third source screen](SOURCE_SCREEN_2026_12_15.md) the same day found two new
leads, I24-3D and SVMOT's unused training scenes; neither qualifies as the
partner venue yet.

**LoRFT replied on 2026-12-15:** a download link will follow within one or two
days. The reply does not say whether every vehicle is labelled or confirm the
terms, so nothing is downloaded until both are answered in writing and a
protocol is frozen. *2026-12-16:* a [draft protocol](LORFT_TEST_PROTOCOL_DRAFT.md)
is ready, written without opening any LoRFT file. The repository puts the
label and map files under the same controlled-access terms as the videos, so B1
below can no longer start from the label files before the terms are agreed.

**LoRFT's second reply, 2026-12-16:** every vehicle that can be visually
identified is labelled in each frame, and an independent researcher may apply.
The video link comes only after the request form and a signed agreement. Still
open: whether the agreement allows publishing aggregate counts, and the
download size. *Later that day* the owner signed the agreement, submitted the
form and asked both questions by email. Nothing is downloaded. The code for the
label-only checks is ready. The
[draft protocol](LORFT_TEST_PROTOCOL_DRAFT.md#the-authors-answers-2026-12-16)
has the details.

**LoRFT closed, 2026-12-17:** the authors allowed publishing aggregate counts.
With the owner's approval the maps and sampled labels were downloaded, and the
label check found 187 reference crossings against the 200 required. LoRFT
[does not qualify](LORFT_TEST_PROTOCOL_DRAFT.md#result-of-the-label-check-2026-12-17)
as the partner venue, and no video was downloaded.

**SVMOT's author replied, 2026-12-16:** people checked every frame of the
labels, so the extra-scenes result below
[stands](SVMOT_EXTRA_SCENES_PROTOCOL.md#authors-answer-on-the-labels-2026-12-16).

**Added 2026-12-15:** an [SVMOT extra-scenes
check](SVMOT_EXTRA_SCENES_PROTOCOL.md), frozen before any of its files are
opened. Extra evidence only. If LoRFT qualifies, LoRFT goes first.
**Done 2026-12-16:** gate off was supported again, missed crossings 82 → 19
of 457 ([result](SVMOT_EXTRA_SCENES_PROTOCOL.md#result-2026-12-16)). The default and the partner-venue rule
are unchanged.

**Added 2026-12-17:** an [SVMOT label-boxes check](SVMOT_LABEL_BOXES_PROTOCOL.md),
suggested by the dataset's author. It reruns the same comparison on the labelled
boxes, to see whether the gate still loses vehicles without detector errors. It
explains existing results and is not a new test. **Done 2026-12-17:** the loss
stays. With perfect boxes the gate-on tracker still missed 76 of 556 crossings
and gate off 5 ([result](SVMOT_LABEL_BOXES_PROTOCOL.md#result-2026-12-17)).

No download happens without the owner's approval, with the file, source and
size stated. Every source that is cleared gets a **frozen protocol before its
images are opened**, as Urban1 did.

## Track B: research that needs no new data (light, laptop-safe)

| Item | What | Done when |
|---|---|---|
| B1. Ready-made protocol for LoRFT | Write and freeze its test rules from the public label files alone, before any video: lines from the road maps, the same decision rule, the merge and diverge areas as the sub-group to watch. *On hold 2026-11-30* until the authors say whether every vehicle is labelled | Protocol merged before any video arrives |
| B2. Ready-made protocol for a junction | A template for a junction venue (RPTU was ruled out on 2026-11-30, see A2; TUMTraf or a new source remain), so turning traffic can be tested within days of access. *Written 2026-11-30:* the [junction test template](JUNCTION_TEST_TEMPLATE.md), with a label-only check that a venue has at least 30 turning crossings before any image or detector time | Template merged |
| B3. Why the aspect-free gate lags on Urban1 | Development-only replay of the saved Urban1 detections (minutes of compute): which refused vehicles cost the aspect-free gate its 31 extra misses. Extends the [miss explanation](GATE_MISS_EXPLANATION.md); used data, so it cannot count as evidence. *Done 2026-11-30:* [record](GATE_MISS_EXPLANATION.md#urban1-why-the-aspect-free-gate-trails-gate-off-added-2026-11-30); 23 of the 31 were refused mainly on left-right position, for small vehicles moving fast relative to their size | Short record merged |
| B4. Evidence summary | Keep the [traffic preset page](TRAFFIC_PRESET.md), [test plan](TRAFFIC_GATE_TEST_PLAN.md) and [proposal draft](DEFAULT_CHANGE_PROPOSAL.md) in step with every result. Urban1 is in all three as of 2026-11-30 | Pages agree |

## Track C: ready for a "no" from UA-DETRAC (added 2026-11-30)

| Item | What | Done when |
|---|---|---|
| C1. Backup partner venue rule | Fix, before any reply, what a replacement for UA-DETRAC must have and how it is chosen and tested. *Written 2026-11-30:* [backup rule](PARTNER_VENUE_BACKUP_RULE.md): written terms, every vehicle labelled by people, at least 10 clips from 3 sites and 200 crossings, the UA-DETRAC decision rule with clips as sign-test units | Rule merged |
| C2. Second detector (optional) | Rerun one finished venue with a second detector, to see whether gate off still helps when the detector changes, which no test covers. About 6 hours of laptop time; needs the owner's approval and a frozen note before it runs. *Done 2026-12-01 on GRAM-RTM with YOLOX nano (6 minutes, not 6 hours):* [result](GRAM_RTM_SECOND_DETECTOR_PROTOCOL.md#result-2026-12-01); both gate candidates do no harm, but gate off's gain shrank from six crossings to one | Owner decides |

**Planned for January 2027:** the
[vehicle motion-settings study](VEHICLE_MOTION_SETTINGS_STUDY_PLAN.md), which
asks whether settings scaled for vehicles can keep the gate's protection and
still recover the crossings it loses. It develops only on data already used and
confirms on held-out video after that venue's own gate test. It replaces the
item below as the way to look at the gate's settings.
*Update 2026-11-30:* with the owner's go-ahead its steps 1 to 4 are already
done: development picked the scaled ratio, and its confirmation protocol is
frozen. The next research direction, [counts with honest error
ranges](COUNT_RELIABILITY_STUDY_PLAN.md), is planned but not started.
*Update 2026-12-01:* that study's Part A and Part B stages 1 and 2 are done
([Part A](COUNT_RELIABILITY_PART_A_RESULT.md), [Part B](COUNT_RELIABILITY_PART_B_RESULT.md));
its stage 3 waits on the same partner venue as the gate test.

Not planned: a fix to the aspect-free gate for small vehicles, suggested by
[B3](GATE_MISS_EXPLANATION.md#urban1-why-the-aspect-free-gate-trails-gate-off-added-2026-11-30).
It would add new code to the tracker core, and gate off is already the
preferred candidate.

## Decision points

| Date | Question | What follows |
|---|---|---|
| **2026-12-04** | Has UA-DETRAC answered? | As in the [two-week plan](PLAN_WHILE_UA_DETRAC_PENDING.md#decision-point-2026-12-04-two-weeks-after-the-email): yes → download on approval and run; no or silent → plan as if no, keep the default, and prepare the [backup partner venue](PARTNER_VENUE_BACKUP_RULE.md). *Readings fixed in advance in the [decision note](DECISION_2026_12_04.md), prepared 2026-12-01.* **Answered 2026-12-15:** no reply, and no backup qualifies yet; the default stays |
| **2026-12-11** | Which Track A sources answered? | Pick the next venue; freeze its protocol (B1 or B2). **Answered 2026-12-15:** only RPTU has answered (ruled out 2026-11-30), so there is no venue to pick |
| **2026-12-18** | Is a turning-traffic venue in reach this year? | If not, record turning traffic as an open limit in the proposal and the write-up, and stop looking until new sources appear. *Reading fixed below, 2026-12-15.* **Answered 2026-12-19: not in reach.** TUMTraf did not reply by the end of 2026-12-18 |

**Reading for 2026-12-18, fixed 2026-12-15 before any reply.** Turning traffic
is **in reach** only if, by the end of that day, a source has confirmed in
writing all five things the [junction template](JUNCTION_TEST_TEMPLATE.md#what-a-venue-must-have)
asks for. A promise to answer, or a partial answer, counts as not in reach.
TUMTraf Intersection is the only candidate asked; it has been silent since
2026-11-24 and gets no further reminder. A "no" closes the search, not the
question: a later full answer reopens it under the same template, and the
[preset page](TRAFFIC_PRESET.md) and [proposal](DEFAULT_CHANGE_PROPOSAL.md)
keep saying that turning traffic is untested.

**Reading applied, 2026-12-19: not in reach.** By the end of 2026-12-18 no
source had confirmed any of the five junction-template items. The TUMTraf
thread still holds only our two messages, of 2026-11-24 and 2026-12-15, with
no reply or bounce. Turning traffic is now recorded as an open limit in the
[proposal](DEFAULT_CHANGE_PROPOSAL.md), the [preset page](TRAFFIC_PRESET.md)
and the [paper outline](GATE_PAPER_OUTLINE.md) and draft, and the search for a
junction venue stops until a new source appears or TUMTraf answers in full.
The website write-up covers the pedestrian study only and does not discuss
traffic, so it needs no change.

## Not in this window

- Changing the library default (waits for UA-DETRAC and the owner).
- The preprint (deferred by the owner). *2026-12-18:* the owner restarted it as the [gate paper](GATE_PAPER_OUTLINE.md), aimed at arXiv by the end of January 2027.
- New C++ features (maintenance only).
- Heavy compute beyond one approved detector run at a time, in 40-minute
  sessions.

## Owner steps

- Send the reminder to UA-DETRAC on 2026-12-01 if there is no reply.
- ~~Send the RPTU and TrafficMOT requests, and ask LoRFT before its form~~
  (done 2026-11-30). Sign the LoRFT agreement only if its answers allow use.
- Approve any download, and any detector run.
