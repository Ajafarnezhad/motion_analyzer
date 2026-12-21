# Gym pilot: test before coaching use

Mount the laptop or webcam on a stable support. Stand sideways with the selected shoulder, hip, ankle and moving joint visible; use even lighting and avoid backlight. Keep lifters and spotters outside the camera frame. Ask participants for consent before operating a camera and avoid naming reports after gym members unless the policy allows it. Never let a rep counter replace a coach or spotter.

## Compare against human review

1. Record a small, consented pilot across different athletes, outfits, speeds and loads. Mark complete and incomplete repetitions independently from the software and retain only the data permitted by your policy.
2. Repeat with controlled challenges: mirror reflections, someone passing behind, cropped joints, a dark corner, front view instead of side view, and equipment blocking a joint.
3. Analyze each exercise and condition separately: count absolute error per set, false counts on incomplete cycles, missing/paused time, and latency from the rep returning to the starting angle to the UI update. Use an independent angle reference if angular accuracy matters; count agreement alone is not enough.
4. Choose acceptance criteria before running a deployment pilot. A useful first target, not a measured result, is at most one rep of error per set in the supported side-view setup and no added rep during deliberately interrupted cycles. Reject sessions with persistent quality warnings; do not adjust the threshold based solely on a successful demo.

Future work: diverse annotated recordings, device latency profiling, exercise-specific calibration and camera placement feedback. Multi-athlete identity handling and public deployment are intentionally out of scope.
