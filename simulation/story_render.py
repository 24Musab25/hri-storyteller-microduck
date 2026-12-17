"""Render one story video.

    uv run python story/story_render.py --story A --condition moving
    uv run python story/story_render.py --story A --condition static
    uv run python story/story_render.py --story A --condition moving --audio rec/A.wav --words rec/A_words.json

Video = 1 s silence + narration + 1 s silence, 1280x720 @ 30 fps. Two-robot
world (Pıtır + friend) in three sets; scene cuts (fade), sky, object fall, the
friend's reactions are identical in BOTH conditions (story_<X>_plan.json):
moving: + Pıtır's gestures, timed from the word timings (entrance walk etc.).
static: Pıtır stands on its spot the whole time (velstand balancing at zero
        command, head straight); everything else identical.
Outputs story/out/<X>_<condition>.mp4 and story/out/<X>_gestures.csv (video
timeline, every robot + world event). Deterministic: no randomness anywhere in the pipeline, the same
inputs give the same frames. Exits with an error naming the gesture if the
robot falls.
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engine import FFMPEG, VideoWriter, media_info, mux_audio  # noqa: E402
from engine_world import REvent, StoryRun, WEvent  # noqa: E402
from plan import LEAD_IN_S, STORIES, plan_story, set_at, video_duration  # noqa: E402
from world import FPS, STORY_DIR, RobotFell, World  # noqa: E402

OUT = os.path.join(STORY_DIR, "out")


def audio_duration(path: str) -> float:
    """Exact decoded duration (ffmpeg null decode; container headers can be off for mp3)."""
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", path, "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    times = re.findall(r"time=(\d+):(\d+):(\d+\.\d+)", r.stderr)
    if not times:
        raise RuntimeError(f"could not read audio duration of {path}:\n{r.stderr[-500:]}")
    h, m, s = times[-1]
    return int(h) * 3600 + int(m) * 60 + float(s)


def write_csv(path: str, events, world, plan):
    """One row per event on the video timeline. robot: pitir | friend | dunya.
    Pıtır rows: only in the moving video. friend/dunya rows: in BOTH videos."""
    rows = [(e.start, e.robot, e.gesture, e.end, e.trigger, e.trigger_time, *e.window,
             set_at(plan, world, e.start)) for e in events]
    rows += [(w.start, "dunya", f"sahne_gecisi_{w.arg}" if w.kind == "cut" else f"nesne_{w.arg}", w.end,
              w.trigger, w.start, w.start, w.end, w.arg if w.kind == "cut" else set_at(plan, world, w.start))
             for w in world]
    with open(path, "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["jest_adi", "robot", "sahne", "baslangic_sn", "bitis_sn", "tetikleyici_kelime",
                     "tetikleyici_sn", "pencere_basi", "pencere_sonu"])
        for st, robot, name, en, trig, tt, w0, w1, sahne in sorted(rows, key=lambda r: r[0]):
            wr.writerow([name, robot, sahne, f"{st:.3f}", f"{en:.3f}", trig, f"{tt:.3f}",
                         f"{w0:.3f}" if robot == "pitir" else "", f"{w1:.3f}" if robot == "pitir" else ""])


def render(story: str, condition: str, audio: str | None = None, words: str | None = None,
           plan: str | None = None, strict: bool = False, out_dir: str = OUT) -> str:
    audio = audio or os.path.join(STORIES, f"story_{story}.mp3")
    os.makedirs(out_dir, exist_ok=True)
    a_dur = audio_duration(audio)
    n_frames = int(round(video_duration(a_dur) * FPS))
    duration = n_frames / FPS
    planned, world_ev, plan, _ = plan_story(story, words, plan, strict=strict)
    write_csv(os.path.join(out_dir, f"{story}_gestures.csv"), planned, world_ev, plan)
    rev = [REvent(p.start, p.gesture, p.robot, p.trigger) for p in planned
           if condition == "moving" or p.robot != "pitir"]
    wev = [WEvent(x.start, x.kind, x.arg, entrance=x.entrance and condition == "moving") for x in world_ev]
    first_pitir = next((e for e in rev if e.robot == "pitir"), None)
    entrance = bool(first_pitir and first_pitir.gesture == "giris" and first_pitir.start < 0.05)
    print(f"[{story}/{condition}] audio {a_dur:.2f} s -> video {duration:.2f} s ({n_frames} frames), "
          f"{sum(e.robot == 'pitir' for e in rev)} Pitir + {sum(e.robot != 'pitir' for e in rev)} friend "
          f"gestures, {len(wev)} world events")

    world = World(story_object=plan.get("story_object", "bell"))
    tmp = os.path.join(out_dir, f"_{story}_{condition}_silent.mp4")
    w = VideoWriter(tmp, world.width, world.height)
    t0 = time.time()

    def on_frame(k, rgb):
        w.write(rgb)
        if k % (FPS * 20) == 0 and k:
            print(f"  {k / FPS:6.1f} / {duration:.1f} s  ({time.time() - t0:.0f} s elapsed)", flush=True)

    try:
        StoryRun(world, plan.get("first_set", "S1"), rev, wev, pitir_entrance=entrance).run(
            duration, on_frame=on_frame)
    except RobotFell as e:
        w.close()
        raise SystemExit(f"HATA [{story}/{condition}]: {e}")
    w.close()
    out = os.path.join(out_dir, f"{story}_{condition}.mp4")
    mux_audio(tmp, audio, out, duration, lead_s=LEAD_IN_S)
    os.remove(tmp)
    info = media_info(out)
    print(f"[{story}/{condition}] -> {out}: {info['frames']} frames, {info['seconds']:.2f} s "
          f"(render {time.time() - t0:.0f} s)")
    if info["frames"] != n_frames:
        raise SystemExit(f"HATA: beklenen {n_frames} kare, dosyada {info['frames']}")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--story", required=True, help="A or B")
    ap.add_argument("--condition", required=True, choices=["moving", "static"])
    ap.add_argument("--audio", default=None, help="narration (default stories/story_<X>.mp3)")
    ap.add_argument("--words", default=None, help="word timings JSON (default stories/story_<X>_words.json)")
    ap.add_argument("--plan", default=None, help="plan JSON (default stories/story_<X>_plan.json)")
    ap.add_argument("--strict", action="store_true", help="error (instead of skipping) on a >= 6 s gap violation")
    ap.add_argument("--out-dir", default=OUT)
    a = ap.parse_args()
    render(a.story, a.condition, a.audio, a.words, a.plan, a.strict, a.out_dir)


if __name__ == "__main__":
    main()
