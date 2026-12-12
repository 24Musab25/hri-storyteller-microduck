import csv
import io
import math

import numpy as np
import pytest

from perception.core import (FaceTracker, gaze_from, head_angles, is_head_facing,
                             is_screen_facing, load_config, remove_blinks)
from perception.logger import COLUMNS, Recorder
from perception.validate import summarise

CONFIG = load_config()


def pose(yaw, pitch, scale=1.0):
    y, x = math.radians(yaw), math.radians(pitch)
    ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    rx = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    matrix = np.eye(4)
    matrix[:3, :3] = scale * ry @ rx
    return matrix


def face(yaw, pitch, gaze_x=0.0, gaze_y=0.0, eye_closure=0.2):
    return {"face_detected": 1, "head_yaw": yaw, "head_pitch": pitch, "smile_score": 0.0,
            "gaze_x": gaze_x, "gaze_y": gaze_y, "eye_closure": eye_closure}


def test_head_angles_recovers_yaw_and_pitch():
    assert head_angles(pose(30, -10, scale=1.3)) == pytest.approx((30, -10))


def test_gaze_signs_match_head_angles():
    names = [f"eyeLook{d}{side}" for d in ("In", "Out", "Up", "Down") for side in ("Left", "Right")]
    scores = dict.fromkeys(names, 0.0)
    scores.update(eyeLookOutLeft=0.8, eyeLookInRight=0.6, eyeLookDownLeft=0.4, eyeLookDownRight=0.4)
    assert gaze_from(scores) == pytest.approx((0.7, 0.4))


def test_recorder_uses_calibrated_baseline():
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=COLUMNS)
    writer.writeheader()
    recorder = Recorder(writer, CONFIG)
    recorder.event(0.0, {"event": "calibration_start"})
    recorder.frame(0.1, face(5.0, 25.0))
    recorder.event(0.2, {"event": "calibration_end"})
    recorder.frame(0.3, face(10.0, 30.0))
    recorder.frame(0.4, face(40.0, 25.0))
    recorder.frame(0.5, {"face_detected": 0})

    rows = list(csv.DictReader(io.StringIO(out.getvalue())))
    assert recorder.calibrated and recorder.baseline == (5.0, 25.0, 0.0, 0.0)
    assert [r["screen_facing"] for r in rows if not r["event"]][1:] == ["1", "0", "0"]


def test_calibration_without_face_is_not_accepted():
    recorder = Recorder(csv.DictWriter(io.StringIO(), fieldnames=COLUMNS), CONFIG)
    recorder.event(0.0, {"event": "calibration_start"})
    recorder.frame(0.1, {"face_detected": 0})
    recorder.event(0.2, {"event": "calibration_end"})
    assert not recorder.calibrated


def test_eyes_can_only_turn_facing_off():
    baseline = (0.0, 0.0, 0.0, 0.0)
    assert is_screen_facing(face(0, 0), baseline, CONFIG)
    for eyes in ({"gaze_x": 0.6}, {"gaze_x": -0.9}, {"gaze_y": 0.42}, {"eye_closure": 0.75}):
        assert is_head_facing(face(0, 0, **eyes), baseline, CONFIG)
        assert not is_screen_facing(face(0, 0, **eyes), baseline, CONFIG)
    # A turned head is not rescued by eyes pointing back at the screen.
    assert not is_screen_facing(face(30, 0, gaze_x=-0.4), baseline, CONFIG)


def test_pitch_threshold_is_tighter_downwards():
    baseline = (0.0, 0.0, 0.0, 0.0)
    assert is_head_facing(face(0, -12), baseline, CONFIG)
    assert not is_head_facing(face(0, 12), baseline, CONFIG)


def test_remove_blinks_keeps_long_and_head_misses():
    t = np.arange(40) * 0.1
    facing, head = np.ones(40, int), np.ones(40, int)
    facing[5:8] = 0                    # 0.3 s, eyes only: a blink
    facing[15:25] = 0                  # 1.0 s, eyes only: real
    facing[30:32] = head[30:32] = 0    # short, but the head turned
    result = remove_blinks(t, facing, head, CONFIG["blink_max_s"])
    assert result[5:8].all() and not result[15:25].any() and not result[30:32].any()


def test_summarise_scores_each_segment():
    result = summarise([("screen", 1, 1), ("left", 0, 1)])
    assert result == {"overall": 0.5, "screen": 1.0, "left": 0.0}


def test_model_runs_on_a_blank_frame():
    tracker = FaceTracker()
    assert tracker.measure(np.zeros((480, 640, 3), np.uint8), 0.0) == {"face_detected": 0}
    tracker.close()
