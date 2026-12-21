"""Shared signal-quality rules for clips and camera sessions."""
from .metrics import PROFILES, joint_angle
from .video import InputError


class Tracker:
    def __init__(self, model):
        if not model.is_file():
            raise InputError('Pose model not installed. Run motion-analyzer model first.')
        import cv2
        import mediapipe as mp
        self.cv, self.mp = cv2, mp
        cv2.setNumThreads(1)
        opts = mp.tasks.vision.PoseLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(model)),
            running_mode=mp.tasks.vision.RunningMode.VIDEO, num_poses=2,
            min_pose_detection_confidence=.55, min_pose_presence_confidence=.55,
            min_tracking_confidence=.55)
        self.detector = mp.tasks.vision.PoseLandmarker.create_from_options(opts)

    def close(self):
        self.detector.close()

    def take(self, frame, ms, profile, side):
        cv2, mp = self.cv, self.mp
        h,w = frame.shape[:2]
        scale = min(1, 768/max(h,w))
        if scale < 1:
            frame = cv2.resize(frame,(round(w*scale),round(h*scale)),interpolation=cv2.INTER_AREA)
        pose = self.detector.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,
                  data=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)),ms)
        if len(pose.pose_landmarks) != 1:
            return None, None, 'multiple_people' if pose.pose_landmarks else 'no_pose'
        pixel = pose.pose_landmarks[0]
        world = pose.pose_world_landmarks[0]
        _, _, left, right, *_ = PROFILES[profile]
        indices = left if side == 'left' else right
        mask = [min(p.visibility or 0,p.presence or 0) >= .68 for p in pixel]
        points = [[round(p.x,4),round(p.y,4)] if v and .015 <= p.x <= .985 and .015 <= p.y <= .985 else None
                  for p,v in zip(pixel,mask)]
        offset = side == 'right'
        required = set(indices) | {11+offset,23+offset,27+offset}
        if not all(points[j] is not None for j in required):
            return None, points, 'occluded'
        a, b = points[11+offset], points[23+offset]
        if (abs(a[1]-b[1])*h)**2 + (abs(a[0]-b[0])*w)**2 < (.085*min(w,h))**2:
            return None, points, 'too_far'
        angle = joint_angle(*[(world[j].x,world[j].y,world[j].z) for j in indices])
        return angle, points, 'ready' if angle is not None else 'occluded'
