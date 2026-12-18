"""Render every gesture (or the ones named) as its own short test video.

    uv run python story/test_gestures.py [gesture ...]

Each clip: 1 s neutral, the gesture, then neutral until >= 6 s. Writes
story/out/tests/<name>.mp4, a contact sheet <name>_sheet.png (8 frames across
the gesture) and prints metrics: max trunk tilt, end drift (position / heading),
head tracking error.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import imageio.v3 as iio
import numpy as np

import gestures as G
from engine import Event, VideoWriter, run
from sim import FPS, STORY_DIR, RobotFell, StorySim

OUT = os.path.join(STORY_DIR, "out", "tests")


def test(sim: StorySim, name: str):
    g = G.get(name)
    lead = 1.0
    dur = max(6.0, lead + g.duration + 1.5)
    path = os.path.join(OUT, f"{name}.mp4")
    w = VideoWriter(path, sim.renderer.width, sim.renderer.height)
    n_total = int(round(dur * FPS))
    sheet_idx = set(np.linspace(int(lead * FPS), int((lead + g.duration) * FPS), 8).astype(int).tolist())
    sheet, m = [], {"tilt": 0.0, "head_err": []}

    def on_frame(k, rgb):
        w.write(rgb)
        if k in sheet_idx:
            sheet.append(rgb[::2, ::2])

    def on_step(t, tl):
        m["tilt"] = max(m["tilt"], sim.tilt_deg())
        if tl.active_name() and sim.policy.current_policy == "walking":
            m["head_err"].append(np.abs(sim.head_joint_pos() - sim.policy.head_offset).max())

    p0 = yaw0 = None
    try:
        run(sim, [Event(lead, name)], dur, on_frame=on_frame,
            on_step=lambda t, tl: on_step(t, tl))
        status = "OK"
    except RobotFell as e:
        status = f"DUSTU: {e}"
    w.close()
    rows = [np.concatenate(sheet[i:i + 4], 1) for i in range(0, len(sheet) - len(sheet) % 4, 4)]
    if rows:
        iio.imwrite(os.path.join(OUT, f"{name}_sheet.png"), np.concatenate(rows, 0))
    pos = sim.trunk_pos()
    print(f"{name:14s} {status:6s} tilt_max={m['tilt']:5.1f}deg  end_xy=({pos[0]*100:+5.1f},{pos[1]*100:+5.1f})cm "
          f"end_yaw={math.degrees(sim.trunk_yaw()):+6.1f}deg  "
          f"head_err_med={np.median(m['head_err']) if m['head_err'] else 0:.2f}rad  frames={n_total}")


def main():
    os.makedirs(OUT, exist_ok=True)
    names = sys.argv[1:] or list(G.GESTURES)
    sim = StorySim()
    for n in names:
        test(sim, n)


if __name__ == "__main__":
    main()
