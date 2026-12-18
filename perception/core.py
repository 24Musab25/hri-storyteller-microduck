"""Frame -> numeric features. No image ever leaves this module or touches disk."""
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
MODEL_PATH = HERE / "models" / "face_landmarker.task"
CONFIG_PATH = HERE / "config.json"

FEATURES = ["face_detected", "head_yaw", "head_pitch", "screen_facing", "screen_facing_head",
            "smile_score", "eye_closure", "gaze_x", "gaze_y"]


def load_config():
    return json.loads(CONFIG_PATH.read_text())


def head_angles(matrix):
    """(yaw, pitch) in degrees from MediaPipe's 4x4 facial transformation matrix."""
    u, _, vt = np.linalg.svd(np.asarray(matrix, dtype=float)[:3, :3])  # drop scale
    r = u @ vt
    yaw = math.degrees(math.atan2(r[0, 2], r[2, 2]))
    pitch = math.degrees(math.asin(float(np.clip(-r[1, 2], -1.0, 1.0))))
    return yaw, pitch


def gaze_from(scores):
    """Eye direction relative to the head, roughly -1..1. Signs match the head
    angles: x > 0 is the person's left (like yaw), y > 0 is down (like pitch)."""
    def mean(a, b):
        return (scores[a] + scores[b]) / 2

    x = mean("eyeLookOutLeft", "eyeLookInRight") - mean("eyeLookInLeft", "eyeLookOutRight")
    y = mean("eyeLookDownLeft", "eyeLookDownRight") - mean("eyeLookUpLeft", "eyeLookUpRight")
    return x, y


# Calibrated per participant; positive pitch / gaze_y is downwards.
BASELINE = ["head_yaw", "head_pitch", "gaze_x", "gaze_y"]


def is_head_facing(features, baseline, config):
    yaw = features["head_yaw"] - baseline[0]
    pitch = features["head_pitch"] - baseline[1]
    return (abs(yaw) <= config["yaw_threshold_deg"]
            and -config["pitch_up_threshold_deg"] <= pitch <= config["pitch_down_threshold_deg"])


def is_screen_facing(features, baseline, config):
    """Head towards the screen AND eyes open and not turned away. A turned head
    with the eyes still on the screen is deliberately not compensated."""
    return (is_head_facing(features, baseline, config)
            and abs(features["gaze_x"] - baseline[2]) <= config["gaze_x_threshold"]
            and abs(features["gaze_y"] - baseline[3]) <= config["gaze_y_threshold"]
            and features["eye_closure"] <= config["eye_closure_threshold"])


def remove_blinks(t, facing, head_facing, max_s):
    """A blink is a short eye-only miss: the head stays on the screen but the
    frame is marked away. Runs shorter than max_s are counted as facing."""
    facing = np.array(facing, dtype=int)
    eye_only = (facing == 0) & (np.asarray(head_facing) == 1)
    start = None
    for i, miss in enumerate([*eye_only, False]):
        if miss and start is None:
            start = i
        elif not miss and start is not None:
            if t[min(i, len(t) - 1)] - t[start] < max_s:
                facing[start:i] = 1
            start = None
    return facing


def baseline_from(samples):
    """Median of each BASELINE value over the calibration frames; None if empty."""
    if not samples:
        return None
    return tuple(float(v) for v in np.median(np.asarray(samples), axis=0))


class FaceTracker:
    def __init__(self):
        import mediapipe as mp
        from mediapipe.tasks.python import BaseOptions, vision

        self._mp = mp
        self._landmarker = vision.FaceLandmarker.create_from_options(
            vision.FaceLandmarkerOptions(
                # Read in Python: MediaPipe cannot open non-ASCII paths on Windows.
                base_options=BaseOptions(model_asset_buffer=MODEL_PATH.read_bytes()),
                running_mode=vision.RunningMode.VIDEO,
                num_faces=1,
                output_face_blendshapes=True,
                output_facial_transformation_matrixes=True))
        self._last_ms = -1

    def measure(self, frame_bgr, t):
        """Features of one frame; t is a monotonic time in seconds."""
        rgb = np.ascontiguousarray(frame_bgr[:, :, ::-1])
        image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=rgb)
        self._last_ms = max(int(t * 1000), self._last_ms + 1)  # must increase
        result = self._landmarker.detect_for_video(image, self._last_ms)
        if not result.facial_transformation_matrixes:
            return {"face_detected": 0}
        yaw, pitch = head_angles(result.facial_transformation_matrixes[0])
        scores = {c.category_name: c.score for c in result.face_blendshapes[0]}
        gaze_x, gaze_y = gaze_from(scores)
        return {
            "gaze_x": gaze_x,
            "gaze_y": gaze_y,
            "face_detected": 1,
            "head_yaw": yaw,
            "head_pitch": pitch,
            "smile_score": (scores["mouthSmileLeft"] + scores["mouthSmileRight"]) / 2,
            "eye_closure": (scores["eyeBlinkLeft"] + scores["eyeBlinkRight"]) / 2,
        }

    def close(self):
        self._landmarker.close()


def open_camera(source):
    import cv2

    camera = cv2.VideoCapture(int(source) if str(source).isdigit() else source)
    if not camera.isOpened():
        raise SystemExit(f"Kamera acilamadi: {source} (baska deneyin: --camera 1)")
    return camera
