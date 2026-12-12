"""Writes FAKE participant logs and timelines, only to test the analysis.

    python -m analysis.fake_data
"""
import csv
import json
from pathlib import Path

import numpy as np

from perception.logger import COLUMNS

OUT = Path(__file__).resolve().parent.parent / "data" / "fake"
GROUPS = [  # (story, condition) per session, G1..G4
    [("A", "static"), ("B", "gesture")], [("A", "gesture"), ("B", "static")],
    [("B", "static"), ("A", "gesture")], [("B", "gesture"), ("A", "static")]]
ONSETS = {"A": [12, 31, 47, 68, 90, 104], "B": [9, 25, 52, 71, 86, 108]}
STORY_S, FPS = 120, 10


def main(out=OUT, participants=24, seed=1):
    rng = np.random.default_rng(seed)
    out.mkdir(parents=True, exist_ok=True)
    (out / "FAKE").write_text("Simulated data, not real participants.\n")
    for story, onsets in ONSETS.items():
        timeline = [{"timestamp_sec": t, "narration": "", "duck_action": "nod", "quiz_tag": ""}
                    for t in onsets]
        (out / f"timeline_{story}.json").write_text(json.dumps(timeline))

    for i in range(participants):
        with (out / f"P{i + 1:02d}_00000000_000000.csv").open("w", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=COLUMNS)
            writer.writeheader()
            t = 0.0
            writer.writerow({"timestamp": t, "event": "calibration_start"})
            writer.writerow({"timestamp": t + 1, "event": "calibration_end",
                             "head_yaw": 0, "head_pitch": 0})
            for session, (story, condition) in enumerate(GROUPS[i % 4], 1):
                t += 30
                meta = {"session": session, "story": story, "condition": condition}
                writer.writerow({"timestamp": t, "event": "playback_start", **meta})
                away_until = -1.0
                for k in range(STORY_S * FPS):
                    s = k / FPS
                    rate = 0.02 + 0.03 * s / STORY_S  # look-aways per second
                    if condition == "gesture":
                        rate *= 0.6
                    if s > away_until and rng.random() < rate / FPS:
                        away_until = s + rng.exponential(2.5)
                    facing = int(s > away_until)
                    writer.writerow({"timestamp": round(t + s, 4), "face_detected": 1,
                                     "screen_facing": facing, "smile_score": round(rng.random() / 5, 3)})
                t += STORY_S
                writer.writerow({"timestamp": t, "event": "playback_end", **meta})
    print(f"Sahte veri: {out}")


if __name__ == "__main__":
    main()
