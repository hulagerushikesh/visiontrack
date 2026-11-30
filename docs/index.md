# VisionTrack documentation

<div class="docs-hero" markdown>

## Build, understand, and verify reliable tracking

VisionTrack is a from-scratch multi-object tracker and a controlled research
platform for understanding *when* tracking techniques help—and where they fail.

[Try the live tracker :material-play:](https://visiontrack.hulage.in/live){ .md-button .md-button--primary }
[Back to the product :material-arrow-left:](https://visiontrack.hulage.in/){ .md-button }

</div>

## Choose a starting point

Trying the Reliability Lab for the first time? Follow the
[5–10 minute beginner walkthrough](LAB_WALKTHROUGH.md), with an optional synthetic-report exercise.

<div class="grid cards" markdown>

-   :material-rocket-launch: **I want to use it**

    Install the package, understand the public contract, and track your own video.

    [:octicons-arrow-right-24: Start with the API](API.md)

-   :material-flask: **I want the research**

    Read the four questions, controlled experiments, and honest negative results.

    [:octicons-arrow-right-24: Read the study](PROJECT_v2.md)

-   :material-chart-box: **I want the evidence**

    Explore benchmarks, metrics, significance tests, and failure categories.

    [:octicons-arrow-right-24: Inspect results](BENCHMARKS.md)

</div>

## The project in one minute

**A from-scratch multi-object tracker, used as a controlled study of *when* the field's standard tricks actually help.**

The tracker — an 8-state **Kalman filter**, an O(n³) **Hungarian** solver, and **ByteTrack** two-stage
association — is implemented from first principles on NumPy, with no ML framework in the core. On top of it
sits a reproducible experiment harness that measures, on **real MOT17** with seed variance and paired
significance tests, whether appearance and uncertainty-aware association actually improve tracking.
Several of the answers are honest negatives — which is the point.

[Benchmark :material-open-in-new:](https://visiontrack.hulage.in/benchmark){ .md-button }

```bash
pip install visiontrack-mot
```

---

## Abstract

Most tracking repositories are a thin wrapper over a detector plus a vendored tracker; every reported number
is a single run on one configuration. VisionTrack inverts that: the estimation and association math *is* the
deliverable (independently tested against SciPy and `trackeval`), and it is used to run a **falsifiable
study**. We reproduce a from-scratch ByteTrack baseline on MOT17 public detections (HOTA/IDF1 verified against
`trackeval` to within `1.4e-3`), then ablate common enhancements under seed variance and Wilcoxon
significance.

## Research questions

| | Question | Answer |
|---|---|---|
| **RQ1** | Does an appearance (re-ID) association cost improve tracking? | **Helps or is neutral, never hurts; significance depends on the detector.** Deep re-ID cuts ID switches significantly on MOT17 with the three public detectors pooled and on DanceTrack with oracle-perturbed detections (p<0.05). With **real YOLOX-nano detections** on DanceTrack the effect is small and **not significant**. The predicted "appearance hurts on near-identical dancers" sign-flip does **not** occur. |
| **RQ2** | Does a learned motion residual on top of constant-velocity help? | **Helps prediction only where motion is non-linear** (DanceTrack next-centre error −12.5%) — but that gain **hurts tracking** (train-on-GT / infer-on-noisy skew). An honest negative. |
| **RQ3** | Does folding *calibrated* Kalman uncertainty into the cost reduce switches under noise? | **No** — null as a soft cost; *calibrating* the filter is actively harmful under detector noise. The filter's apparent under-confidence is a robustness feature. |
| **RQ4** | Does global motion compensation help? | **Yes, iff the camera moves** — translation-only GMC recovers switches on moving-camera sequences, neutral otherwise. |

The value is the same whichever way each result falls: a controlled study that shows a trick *doesn't* help
is a contribution, not a failure.

---

## Where to go next

<div class="grid cards" markdown>

-   :material-flask: **The study**

    ---

    The four research questions, phase by phase — appearance, learned motion, uncertainty, GMC.

    [:octicons-arrow-right-24: RQ1 — Appearance](PHASE3.md)

-   :material-chart-box: **Results**

    ---

    Every leaderboard and error-taxonomy table the harness emits, checked into the repo.

    [:octicons-arrow-right-24: Benchmarks](BENCHMARKS.md)

-   :material-api: **Public API**

    ---

    The stable surface: `Tracker`, `TrackerConfig`, presets, metrics.

    [:octicons-arrow-right-24: API reference](API.md)

-   :material-run-fast: **Reproduce**

    ---

    Run it on your own video, or reproduce every table from scratch.

    [:octicons-arrow-right-24: Run on video](VIDEO.md)

</div>
