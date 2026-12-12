import numpy as np
import pandas as pd

from analysis import attention, fake_data


def test_count_lookaways_needs_minimum_duration():
    t = np.arange(0, 10, 0.5)
    facing = np.ones(len(t))
    facing[2:4] = 0   # 1.0 s: too short
    facing[8:11] = 0  # 1.5 s: counts
    facing[-4:] = 0   # still away at the end: 1.5 s, counts
    assert attention.count_lookaways(t, facing, 1.5) == 2


def test_window_ratio_uses_only_gesture_windows():
    frames = pd.DataFrame({"t": np.arange(20.0), "face_detected": 1, "smile_score": 0.0,
                           "screen_facing": [1] * 9 + [0] * 5 + [1] * 6})
    result = attention.measure(frames, [10])  # window 9..13 s
    assert result["window_ratio"] == 0
    assert result["screen_ratio"] == 0.75


def test_pipeline_on_fake_data(tmp_path):
    fake_data.main(tmp_path, participants=4)
    summary, _, _ = attention.load(tmp_path, tmp_path)
    assert len(summary) == 8
    summary.loc[0, "face_share"] = 0.5
    wide, excluded = attention.paired_table(summary)
    assert excluded == ["P01"] and len(wide) == 3
