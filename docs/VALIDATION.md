# Validation

- Core suite: `python -m pip install ".[test]" && python -m pytest -q`. Covers geometry, hysteresis, dropped observations, reference guards, local host/header checks, file library, exports, deletion and worker cleanup.
- JavaScript syntax: `node --check motion_analyzer/static/app.js`.
- Release smoke in Chromium: verify demo, playback, mobile layout, camera permission, frame inference, save and release of camera streams. The release used Chromium's fake camera input backed by a fixture; this is a reproducible software test, not a live movement accuracy benchmark.
- Native inference smoke: install `.[pose]`, install the model, test with one consented side-view clip and then an invalid clip, keeping original data outside the repository. Verify visible landmarks, inspect coverage, check that a motionless sample does not result in any reps, and inspect `processing/` for cleanup. The release exercised inference on Linux using MediaPipe 0.10.32 and OpenCV 4.10.0 available in the test environment; the packaged dependency range is 4.12–4.13. Windows and the packaged OpenCV range should be verified on the intended gym computer.
- Visual captures show the running frontend. Dashboard and mobile screenshots use generated pose/angle data. Camera setup has no person or camera image in the screenshot.
