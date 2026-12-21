# Setup and operations

## Install

Use Python 3.11 or 3.12. On Linux/macOS: `python3 -m venv .venv` then `source .venv/bin/activate`. On Windows PowerShell: `py -3.11 -m venv .venv` then `.\.venv\Scripts\Activate.ps1`. If activation is blocked, use `.\.venv\Scripts\python.exe` with `-m pip` and `-m motion_analyzer.app` instead of changing policy. Open a shell inside the repository root before running the workspace.

- Demo: `python -m pip install .`, then `motion-analyzer`.
- Camera/clip: `python -m pip install ".[pose]"`, then `motion-analyzer model` and `motion-analyzer`.
- If download fails, use the official [Pose Landmarker Lite model](https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task) and place the `.task` file at `.motion/pose_landmarker_lite.task`. Do not obtain model files from untrusted mirrors. Supported host architectures depend on MediaPipe's available wheels.
- Use Chromium or Chrome at `http://127.0.0.1:8765` and grant camera permission. Camera requires localhost, a working OS camera driver, and access to the device. Close other applications using the camera.
- After installation of dependencies and weights, inference can run without a network connection. The local service sends no recordings or reports to the internet. Camera JPEGs pass from the browser to the loopback server in memory.

## Local library and migration

Copy the existing `uploads/` folder beside `pyproject.toml`. The studio lists supported video extensions from the top level, up to 60 files; it ignores old JSON lookups, MP3, symlinks and subdirectories. Existing data does not migrate automatically. Re-analyze reference clips using the new pipeline, then assign the resulting report as a reference. Do not copy old `users.db`, `exercises.db`, `.git`, API credentials or default accounts.

## Operations

One camera or clip job at a time. Camera sessions are up to 90 seconds and expire after roughly 21 seconds without a submitted frame; abandoning an active browser session discards unsaved landmarks. Clip limit: 96 MiB, 90 seconds, no more than 4,096 pixels on either axis and no more than nine megapixels, 8–120 FPS reported by the decoder. Prefer H.264 MP4, constant frame rate and 720p or 1080p. Codec support varies across platform wheels. Unplugged cameras and opaque device failures may require a browser restart.

`.motion/reports/` stores potentially sensitive pose traces and session names. Restrict OS access, avoid cloud-synced folders, and delete both local reports and exported files according to your policy. The app does not encrypt the workspace itself. Set `MOTION_DATA` or `MOTION_UPLOADS` to point to a different local directory. To isolate a pilot, use a fresh `MOTION_DATA` folder. Run only one server per data directory. Never expose the server using a public bind, port-forward, tunnel or proxy. A public deployment would require a different architecture and privacy review.
