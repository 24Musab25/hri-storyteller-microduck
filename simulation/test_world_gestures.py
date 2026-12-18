"""Test the v2 (two-robot world) gestures: stability, end-pose error, beak
reach. Writes small test videos + contact sheets to out/tests/world_*.

  uv run python story/test_world_gestures.py [name ...]
"""

import math
import os
import sys

import imageio.v3 as iio
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gestures as G  # noqa: E402
from engine import VideoWriter  # noqa: E402
from engine_world import REvent, StoryRun, WEvent  # noqa: E402
from world import SETS, World, wrap_angle  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "tests")
W, H = 640, 360

# name -> (first set, robot events, world events, entrance, duration)
CASES = {
    "giris": ("S1", [REvent(0.0, "giris")], [], True, 9.0),
    "selam_arkadas": ("S2", [REvent(0.5, "selam_arkadas"), REvent(2.0, "bak_ve_salla", "friend")], [], False, 6.0),
    "yemek": ("S3", [REvent(0.5, "yemek"), REvent(3.0, "bak_ve_salla", "friend")], [], False, 12.5),
    "yerden_alma": ("S2", [REvent(1.5, "yerden_alma")], [WEvent(0.2, "obj", "fall")], False, 6.0),
    "donme": ("S2", [REvent(0.5, "donme")], [], False, 7.5),
    "kesme": ("S1", [REvent(0.0, "giris"), REvent(9.5, "etrafa_bakma")],
              [WEvent(7.8, "cut", "S2")], True, 14.0),
}


def run_case(name, world):
    first, rev, wev, entrance, dur = CASES[name]
    run = StoryRun(world, first, rev, wev, pitir_entrance=entrance)
    log = {"tilt": {n: 0.0 for n in world.robots}, "mouth_min": 9.0, "mouth_at_min": None,
           "peck": []}
    vw = VideoWriter(os.path.join(OUT, f"world_{name}.mp4"), W, H)
    frames = []

    def on_step(t, r):
        for n, rb in world.robots.items():
            if world.set_name and SETS[world.set_name].get(n) is not None:
                log["tilt"][n] = max(log["tilt"][n], rb.tilt_deg())
        p = world.robots["pitir"]
        m = p.mouth_pos()
        if m[2] < log["mouth_min"]:
            log["mouth_min"], log["mouth_at_min"] = m[2], m.copy()
        tl = r.tls["pitir"]
        if tl.active_name() == "yemek":
            tt = t - tl.active[0].start
            if any(abs(tt - pk) < 0.011 for pk in G.PECKS):
                log["peck"].append(m.round(3).tolist())

    def on_frame(k, img):
        vw.write(img)
        if k % 30 == 0:
            frames.append(img[::2, ::2])

    run.run(dur, on_frame=on_frame, on_step=on_step)
    vw.close()
    rows = [np.concatenate(frames[i:i + 6] + [np.zeros_like(frames[0])] * (6 - len(frames[i:i + 6])), 1)
            for i in range(0, len(frames), 6)]
    iio.imwrite(os.path.join(OUT, f"world_{name}.png"), np.concatenate(rows, 0))
    p = world.robots["pitir"]
    hx, hy, hyaw = SETS[world.set_name]["pitir"]
    pp = p.pos()
    return (f"{name:14s} maxtilt {', '.join(f'{n}={v:.0f}' for n, v in log['tilt'].items())} deg | "
            f"end err pos {math.hypot(pp[0]-hx, pp[1]-hy)*100:.1f} cm yaw {math.degrees(wrap_angle(p.yaw()-hyaw)):+.1f} deg | "
            f"mouth min z {log['mouth_min']*1000:.0f} mm at {np.round(log['mouth_at_min'], 3).tolist()} | "
            f"pecks {log['peck']} | obj {world.obj_state}")


def main():
    names = sys.argv[1:] or list(CASES)
    os.makedirs(OUT, exist_ok=True)
    out = []
    for n in names:
        world = World(story_object="bell", width=W, height=H)
        line = run_case(n, world)
        print(line, flush=True)
        out.append(line)
    with open(os.path.join(OUT, "world_metrics.txt"), "a", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
