"""Offline, timestamped MediaPipe Tasks inference for one consented subject."""
from pathlib import Path

from .metrics import report

MAX_SECONDS = 90
MAX_FRAMES = 11_000


class InputError(ValueError):
    pass


def analyze(path: Path, model: Path, profile, side, progress):
    import math

    import cv2
    from .pose import Tracker

    if not model.is_file():
        raise InputError('Pose model is missing. Run motion-analyzer model or see the setup guide.')
    cv2.setNumThreads(1)
    cap = cv2.VideoCapture(str(path))
    metadata_frames = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    fps = cap.get(cv2.CAP_PROP_FPS)
    w, h = [cap.get(v) for v in (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT)]
    samples = []
    try:
        if not cap.isOpened() or not math.isfinite(fps) or not 8 <= fps <= 120:
            raise InputError('Cannot read this video. Try an MP4 encoded with H.264 at 8–120 fps.')
        if (not (0 < w <= 4096 and 0 < h <= 4096) or w*h > 9_000_000
            or metadata_frames/fps > MAX_SECONDS+.1):
            raise InputError('Clip exceeds the limits: 90 seconds and up to 9 megapixels per frame.')
        detector = Tracker(model)
        try:
            previous = -1
            for i in range(MAX_FRAMES):
                if not cap.grab():
                    break
                pos = cap.get(cv2.CAP_PROP_POS_MSEC)
                ms = round(pos) if math.isfinite(pos) and pos > 0 else round(1000*i/fps)
                if ms > (MAX_SECONDS*1000+100) or i/fps > MAX_SECONDS+.1:
                    raise InputError('Clip exceeds the 90-second processing limit.')
                if ms-previous < 64 and previous >= 0:
                    continue
                ok, frame = cap.retrieve()
                if not ok:
                    continue
                previous = ms
                angle, points, _ = detector.take(frame,ms,profile,side)
                samples.append((ms/1000,angle,points))
                if len(samples) % 8 == 0:
                    progress(min(98,round((i+1)/max(metadata_frames,i+2)*100)) if metadata_frames > 0 else None)
            else:
                raise InputError('Frame budget exceeded.')
        finally:
            detector.close()
    finally:
        cap.release()
    if len(samples) < 5:
        raise InputError('Video contains too few readable frames.')
    result = report(profile, side, samples)
    result.update(aspect=w/h, capture_mode='clip')
    return result
