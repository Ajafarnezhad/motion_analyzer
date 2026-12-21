# Architecture

```mermaid
flowchart LR
    A[Browser camera] --> B[Bounded JPEG / loopback]
    C[File or local uploads] --> D[OpenCV video decoder / timestamp sampling]
    B --> E[MediaPipe Tasks / Pose Landmarker]
    D --> E
    E --> F{Pose quality gate}
    F -->|No pose, overlap or occlusion| I[Missing sample / reset]
    F -->|One visible subject| G[3D joint angle]
    G --> H[Median filter + hysteresis]
    I --> H
    H --> J[Rep segments / coverage / tempo]
    J --> K[Optional phase alignment + banded DTW]
    J --> L[Local report + replay]
    K --> L
    L --> M[CSV / JSON]
```

## Algorithm notes

1. MediaPipe Tasks in video mode estimates world and normalized image landmarks. A second detected pose, low presence/visibility, a cropped selected joint, or a small torso invalidates the measurement. Detection is not identity tracking; a second athlete can still be missed by the model.
2. Angles use the dot product of limb vectors in estimated 3D. Camera processing uses a causal three-sample median and requires 550 ms in the starting position before the first rep or after signal loss. Clip review uses a local centered median, preserving missing samples. Camera and clip modes are not identical estimators.
3. A rep is a shallow → deep → shallow cycle on the selected joint. Hysteresis thresholds are exercise presets; minimum duration is 0.45 s and maximum duration is 10 s. Missing observations and timestamp gaps above 250 ms interrupt the sequence rather than being interpolated. Range is a percentile span; tempo is the median duration between the segmentation boundaries, not necessarily the athlete's entire elapsed set.
4. Reference comparison requires matching profiles and sides, sufficiently complete poses (at least 75% usable observations), and at least one complete rep on each side. The median reference curve is formed from normalized repetitions; constrained dynamic time warping aligns candidate curves. Output is average absolute angular deviation along the alignment path, aggregated across candidate reps. It is neither a safety score nor a proof of comparable form.
5. The browser never stores photos for replay; saved reports contain time, landmarks and estimated angles. Original videos selected from the local library are unchanged.

## Repository tree

```text
Motion-Analyzer/
├── .github/
│   ├── dependabot.yml
│   └── workflows/ci.yml
├── motion_analyzer/
│   ├── app.py              # Flask API, CLI and model setup
│   ├── workspace.py        # Session lifecycle, reports, one worker
│   ├── pose.py             # MediaPipe wrapper and pose-quality gates
│   ├── video.py            # Clip decoding and sampling
│   ├── metrics.py          # Angles, segmentation and alignment
│   ├── demo.py             # Explicitly synthetic sample data
│   ├── static/             # Local font, styles, charts, camera controls
│   └── templates/          # Responsive dashboard
├── tests/                  # Core API and algorithm checks
├── docs/
│   ├── screenshots/        # Images captured from Chromium
│   ├── ARCHITECTURE.md      # This file
│   ├── GYM-PILOT.md         # Field evaluation protocol
│   ├── README.fa.md         # Persian quick-start
│   ├── SETUP.md            # Installation and operations
│   └── VALIDATION.md       # Verified paths and reproducibility notes
├── pyproject.toml
├── README.md
└── SECURITY.md

Runtime only (ignored by Git):
  uploads/                  optional prior videos supplied by the operator
  .motion/reports/          local JSON reports
  .motion/processing/       temporary video copies during inference
  .motion/*.task            downloaded model
```
