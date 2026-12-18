"""Headless dry run of a story timeline (no rendering): checks that no robot falls,
reports the max tilt per robot and gesture, pose errors at each cut and the end,
and whether the story object was picked up (moving).

  uv run python story/dry_run.py --story A --condition moving
"""
import argparse
import math
import os
import sys
import time
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine_world import REvent, StoryRun, WEvent  # noqa: E402
from plan import plan_story, video_duration  # noqa: E402
from story_render import audio_duration  # noqa: E402
from world import FPS, SETS, World, wrap_angle  # noqa: E402
from plan import STORIES  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--story", required=True)
    ap.add_argument("--condition", default="moving", choices=["moving", "static"])
    a = ap.parse_args()
    planned, world_ev, plan, _ = plan_story(a.story)
    dur = round(video_duration(audio_duration(os.path.join(STORIES, f"story_{a.story}.mp3"))) * FPS) / FPS
    rev = [REvent(p.start, p.gesture, p.robot, p.trigger) for p in planned
           if a.condition == "moving" or p.robot != "pitir"]
    wev = [WEvent(x.start, x.kind, x.arg, entrance=x.entrance and a.condition == "moving") for x in world_ev]
    fp = next((e for e in rev if e.robot == "pitir"), None)
    w = World(story_object=plan.get("story_object", "bell"), render=False)
    run = StoryRun(w, plan.get("first_set", "S1"), rev, wev,
                   pitir_entrance=bool(fp and fp.gesture == "giris" and fp.start < 0.05))
    tilt = defaultdict(float)
    marks = sorted([x.start - 0.05 for x in world_ev if x.kind == "cut"] + [dur - 0.05])
    obj_states = []

    def on_step(t, r):
        for n, rb in w.robots.items():
            if SETS[w.set_name].get(n) is not None:
                key = (n, r.tls[n].active_name() or "-")
                tilt[key] = max(tilt[key], rb.tilt_deg())
        if not obj_states or obj_states[-1][1] != w.obj_state:
            obj_states.append((round(t, 2), w.obj_state))
        if marks and t >= marks[0]:
            marks.pop(0)
            for n, rb in w.robots.items():
                home = SETS[w.set_name].get(n)
                if home:
                    p = rb.pos()
                    print(f"  t={t:6.1f} {w.set_name} {n:6s} pos err {math.hypot(p[0]-home[0], p[1]-home[1])*100:4.1f} cm, "
                          f"yaw err {math.degrees(wrap_angle(rb.yaw()-home[2])):+5.1f} deg")

    t0 = time.time()
    run.run(dur, on_step=on_step, render=False)
    print(f"[{a.story}/{a.condition}] OK, no falls ({dur:.1f} s video, {time.time()-t0:.0f} s)")
    for (n, g), v in sorted(tilt.items()):
        print(f"  max tilt {n:6s} {g:14s} {v:5.1f} deg")
    print("  object:", obj_states)


if __name__ == "__main__":
    main()
