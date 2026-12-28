# Vehicle gate settings: what published work has tested

**Checked 2026-11-30.** This is step 1 of the
[vehicle motion-settings study plan](VEHICLE_MOTION_SETTINGS_STUDY_PLAN.md):
before claiming that no one has tested the gate's pedestrian settings on
vehicles, look harder. It changes no rule, verdict, default or number.

## How the check was done

About 32 web searches, 13 searches of the issue trackers of nine tracker
code bases (about 15 threads read), and about 22 page reads, plus a close
reading of the BoT-SORT and ARC-SORT papers and the official ByteTrack and
BoT-SORT code. Some publishers blocked automated reading (MDPI full texts, the
CVF paper PDFs, ResearchGate), so two vehicle results below rest on search
snippets only and are marked **unverified**. A small vehicle test in those
venues, in IEEE transport journals or in Chinese-language venues could still
have been missed.

## What the official reference code does

The official ByteTrack and BoT-SORT code match boxes by overlap only. They
never call the motion gate, even though the gate's code is present. A
BoT-SORT user reported that changing the gate threshold made no difference,
which fits. So VisionTrack's default (gate on) is a deviation from the
reference trackers, inherited from DeepSORT. This should be said whenever the
gate results are presented.

## Findings, by question

| Question | Vehicle evidence found | Verdict |
|---|---|---|
| Gate on versus off | None on image boxes. The only on/off comparison is ARC-SORT (sports video, preprint): a hard gate lowered the score at every threshold, 71.3 at the standard threshold against 77.0 with no gate (verified) | **No vehicle test found** |
| Ratio-and-height box versus width-and-height box | One UA-DETRAC paper (2024) changes the box description together with a noise change and reports them only together (unverified). BoT-SORT's own test, on pedestrians, also changes both at once: +0.24 score (verified) | **No separate vehicle test found** |
| Size of the allowed ratio change | Nothing on any dataset. One study (UncertaintyTrack, 2024, road scenes) replaced the fixed noise with the detector's own uncertainty and found it about neutral (verified) | **Nothing found** |
| Allowance for small, fast objects | Allowances that adapt to detection confidence or speed help on drone and road video (GIAOTracker, verified; a 2025 KITTI preprint, verified but mixed with other changes). No one compares a fixed pixel floor with height-scaled allowance | **Related support, no direct test** |
| A widened gate | The 2020 AI City counting winner (Liu et al.) widened the DeepSORT gate for vehicles at junctions; snippets suggest ID switches fell from 492 to 439 (unverified). A 2021 follow-up gives the same reason: vehicle speed changes sharply at junctions. Tracker maintainers advise raising the gate for fast objects | **Thin support, closest precedent** |

## What this means for the study

- **The gap is real, with one caveat.** No published image-box vehicle test
  separates gate on, gate off and the box description. The plan's claim can
  stand as "we found no such test", with the searches above, not as "none
  exists".
- **The pixel floor has a precedent.** Widening the gate by adding a fixed
  amount to the allowance, as the 2020 AI City winner did, is close to the
  plan's pixel-floor candidate. The study should cite it and say what differs:
  a floor in pixels rather than a fixed addition, chosen on development data,
  and confirmed on held-out video.
- **The width-and-height box mixes two changes.** BoT-SORT changes the box
  description and the size of the allowance together. The study plan now
  records which of the two its candidate includes, so its result is not
  over-read.
- **Gate off is the reference trackers' own choice.** If gate off wins, the
  finding is partly "the reference trackers were already right for vehicles",
  and it should be reported that way.

## Sources

- Liu et al., *Robust Movement-Specific Vehicle Counting at Crowded
  Intersections*, CVPR workshops (AI City) 2020. Table unverified.
- Lu et al., *Robust and Online Vehicle Counting at Crowded Intersections*,
  CVPR workshops 2021. No numbers seen.
- *Multi-Object Vehicle Detection and Tracking Algorithm Based on Improved
  YOLOv8 and ByteTrack*, Electronics 13(15):3033, 2024. Unverified.
- Du et al., GIAOTracker, arXiv:2202.11983.
- Lee and Waslander, UncertaintyTrack, ICRA 2024, arXiv:2402.12303.
- *Stable at Any Speed* (SG-LKF), arXiv:2508.00358.
- Aharon et al., BoT-SORT, arXiv:2206.14651, and its official code.
- ARC-SORT, arXiv:2610.22306 (preprint, one author, no code).
- Zhang et al., ByteTrack, and its official code.

## Update, 2026-12-28

**Lu et al. (AI City 2021) was read in full**, from the publisher's PDF. It is the
follow-up to Liu et al., from an overlapping team.

- It keeps the DeepSORT gate and adds the identity matrix to the denominator of the
  distance. It states no limit.
- It says a fixed limit is hard to set, because vehicle speed changes sharply at
  junctions. **The worry is that the distance becomes too small**, so the gate would
  let too much through. Ours is that it refuses too much.
- Its comparison table covers two area rules only. It tests neither the gate nor the
  added term.
- The verdict does not change: still no test on image boxes that switches the gate off
  for vehicles.

## Update, 2026-12-25

- **One comparison was missed above.** FairMOT (IJCV 2021, Table 7) adds the Kalman
  filter to appearance matching on pedestrians. ID switches fell from 435 to 342 and
  IDF1 rose from 70.3 to 71.8. That step adds the gate and a small motion cost
  together, so ARC-SORT is still the only test found of the gate by itself.
- **The gate is still in use.** The official DeepSORT, JDE, FairMOT and StrongSORT
  code applies it by default, at 9.4877, in the appearance stage.
- **Kornfeld et al. (FUSION 2024)** had already said that SORT's fixed aspect ratio
  was made for pedestrians and may not suit vehicles.
- The verdict for vehicles does not change: no test on image boxes was found that
  switches the gate off with all else fixed.

## Update, 2026-12-20

The Liu et al. (AI City 2020) paper PDF was read in full. It raises the
DeepSORT gate limit from 9.4877 to 50 and adds a fixed term (alpha = 50 times
the identity) to the covariance, giving sharp speed changes at intersections
as the reason. It reports no comparison with the gate off, and the ID-switch
numbers seen earlier in search snippets were not checked against its tables,
so they are still not quoted.
