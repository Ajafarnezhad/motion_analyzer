# Motion Analyzer / Movement Lab

**A local camera workspace for single-athlete movement review.** Review complete repetitions, joint-angle traces, and landmark coverage without sending session video to a cloud service.

[Setup](docs/SETUP.md) · [راهنمای فارسی](docs/README.fa.md) · [Pipeline & tree](docs/ARCHITECTURE.md) · [Gym pilot](docs/GYM-PILOT.md)

![Motion Analyzer dashboard showing the synthetic squat demo and joint-angle trace](docs/screenshots/01-dashboard.png)

| Camera configuration | Mobile dashboard |
| --- | --- |
| [Desktop setup screenshot](docs/screenshots/02-camera-setup.png) | [Responsive demo screenshot](docs/screenshots/03-mobile.png) |

## Run it

With Python 3.11 or 3.12, create and activate a virtual environment, then run:

```bash
python -m pip install .
motion-analyzer
```

Open **http://127.0.0.1:8765**. The demo uses synthetic data and requires neither a camera nor a model. To enable camera and video review, stop the server and run:

```bash
python -m pip install ".[pose]"
motion-analyzer model
motion-analyzer
```

## What the workspace does

- **Live camera:** review one athlete from a fixed side angle; receive framing prompts and a live count. Tracking must stabilize in the starting position before counting begins or resumes.
- **Recorded review:** upload a short clip or select a video from the local `uploads/` folder. The app never modifies that source folder.
- **Signal and comparison:** replay pose landmarks, inspect joint angles and completed cycles, or compare against a previously analyzed session using the same exercise and side.
- **Reports:** save or delete a local session, or export CSV and JSON. Camera images are not retained. Uploaded clips are copied temporarily for processing and the processing copy is removed.

## Scope

Supported presets: squat, biceps curl, and push-up. A complete cycle means the selected joint crossed both preset thresholds with enough usable observations. It does **not** mean the exercise was performed safely or correctly. Pose estimation may fail with occlusion, poor lighting, multiple people, equipment, unusual viewpoints, or a slow machine. No field-validation, clinical accuracy or production-hosting claim is made. The app is designed for one laptop and one operator, not for the public internet or shared multi-user hosting.

Tests and validation: `python -m pip install ".[test]"` then `python -m pytest -q`. GitHub Actions runs core tests/build on Ubuntu and Windows. The native pose path is tested separately as described in [the smoke-test guide](docs/VALIDATION.md).

## Publishing

This package excludes the original Git history, local databases, accounts, footage, model weights, and any secrets. Third-party font notices are included. No project-level license has been selected for this rebuild: confirm your rights and choose a license before publishing or granting reuse rights. Start with a private repository if licensing or participant consent is unresolved.
