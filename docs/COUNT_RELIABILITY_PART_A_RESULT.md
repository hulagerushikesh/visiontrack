# Count reliability, Part A: result

**Run 2026-11-30 to 2026-12-01 under the
[frozen Part A protocol](COUNT_RELIABILITY_PART_A_PROTOCOL.md), unchanged.**
This is step 3 of the [count-reliability study plan](COUNT_RELIABILITY_STUDY_PLAN.md).
It changes no rule, verdict, default or published number. The full per-unit
table (counts, scores and output hashes for all 90 unit-setting pairs) is in
[`experiments/count_reliability_part_a_v1_result.json`](https://github.com/hulagerushikesh/visiontrack/blob/main/experiments/count_reliability_part_a_v1_result.json).

## Verdicts

| Score | Units with an agreement | Agreement ≥ 0.7 | Agreement ≤ 0.3 | Median agreement | Verdict |
|---|---|---|---|---|---|
| HOTA | 9 | 2 | 5 | 0.25 | **not a stand-in** |
| IDF1 | 9 | 3 | 4 | 0.58 | **mixed** |
| MOTA | 9 | 2 | 6 | −0.07 | **not a stand-in** |

On these nine cameras and ten settings, a better HOTA or MOTA did not
reliably mean fewer counting errors, and IDF1 was only partly better. A
counter should be judged on its counts, not on its tracking score.

## Checks

- **All 90 pairs present**, every replay run twice with byte-identical output.
- **Earlier records reproduced exactly:** RoundaboutHD and SVMOT pooled
  crossings for the seven development settings, SVMOT and GRAM-RTM saved
  output hashes and counts for gate on, gate off and the aspect-free gate,
  and Urban1's recorded counts.

## Agreement per unit

| Unit | HOTA | IDF1 | MOTA |
|---|---|---|---|
| RoundaboutHD c001 | 0.81 | 0.89 | −0.07 |
| RoundaboutHD c002 | 0.25 | 0.29 | 0.08 |
| RoundaboutHD c003 | 0.40 | 0.58 | −0.14 |
| RoundaboutHD c004 | 0.90 | 0.92 | 0.90 |
| SVMOT scene 05 | 0.31 | 0.80 | 0.58 |
| SVMOT scene 06 | −0.13 | 0.64 | 0.77 |
| GRAM-RTM M-30 | −0.50 | −0.54 | −0.65 |
| GRAM-RTM M-30-HD | −0.44 | −0.44 | −0.70 |
| Urban1 | −0.04 | 0.08 | −0.34 |

On both GRAM-RTM sequences every score ran the wrong way: settings that
tracked better counted worse.

## Counting errors (false plus missed) per unit and setting

| Unit | gate on | gate off | aspect-free | W/H box | ratio 0.3 | ratio 0.4 | ratio 0.5 | SORT | ByteTrack GIoU | OC-SORT |
|---|---|---|---|---|---|---|---|---|---|---|
| RHD c001 | 33 | 7 | 7 | 4 | 11 | 14 | 17 | 33 | 33 | 34 |
| RHD c002 | 68 | 9 | 23 | 12 | 22 | 24 | 26 | 68 | 67 | 68 |
| RHD c003 | 5 | 6 | 4 | 4 | 4 | 4 | 4 | 5 | 5 | 5 |
| RHD c004 | 34 | 15 | 16 | 11 | 13 | 15 | 17 | 34 | 34 | 34 |
| SVMOT 05 | 6 | 3 | 5 | 6 | 4 | 4 | 4 | 5 | 6 | 5 |
| SVMOT 06 | 19 | 3 | 3 | 3 | 3 | 3 | 4 | 19 | 19 | 19 |
| M-30 | 20 | 13 | 19 | 17 | 18 | 17 | 17 | 20 | 19 | 19 |
| M-30-HD | 12 | 12 | 12 | 13 | 12 | 12 | 12 | 12 | 13 | 12 |
| Urban1 | 177 | 125 | 156 | 146 | 147 | 147 | 150 | 182 | 179 | 184 |

## Pick check (reported only, decides nothing)

Picking each camera's setting by its best score, instead of by its fewest
errors, would have cost **77 extra counting errors with HOTA, 73 with IDF1
and 157 with MOTA**, summed over the nine units. On Urban1 all three scores
favoured a library preset that made 57–59 more errors than gate off; that is
most of the HOTA and IDF1 cost. MOTA lost another 88 errors on RoundaboutHD
c001 and c002, where it favoured SORT and OC-SORT.

## Limits

Nine units from four venues, four of them from one roundabout, and ten
settings that are mostly variations of one tracker. This describes these
cameras and settings; it is not a general law. Agreement on one unit is a
rank correlation over only ten settings, several of which tie on errors.
Part B, and the held-out partner venue, are where claims about new cameras
are tested.

## Compute

Replays of saved detections only, no detector runs and no downloads. Eight
sessions of at most 33 minutes with 5-minute rests, one job at a time,
peak memory about 530 MB.
