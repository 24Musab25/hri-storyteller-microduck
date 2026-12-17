"""Render one story video.

    uv run python story/story_render.py --story A --condition moving
    uv run python story/story_render.py --story A --condition static
    uv run python story/story_render.py --story A --condition moving --audio rec/A.wav --words rec/A_words.json

Video = 1 s silence + narration + 1 s silence, 1280x720 @ 30 fps, fixed camera.
moving: gestures from story_<X>_gestures.json, timed from the word timings.
static: identical length/scene/camera/light, the robot just stands (velstand
        balancing at zero command, head straight).
Outputs story/out/<X>_<condition>.mp4 and story/out/<X>_gestures.csv (video
timeline). Deterministic: no randomness anywhere in the pipeline, the same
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

from engine import FFMPEG, Event, VideoWriter, media_info, mux_audio, run  # noqa: E402
from plan import LEAD_IN_S, STORIES, plan_story, video_duration  # noqa: E402
from sim import FPS, STORY_DIR, RobotFell, StorySim  # noqa: E402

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


def write_csv(path: str, events):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["jest_adi", "baslangic_sn", "bitis_sn", "tetikleyici_kelime",
                    "tetikleyici_sn", "pencere_basi", "pencere_sonu"])
        for e in events:
            w.writerow([e.gesture, f"{e.start:.3f}", f"{e.end:.3f}", e.trigger,
                        f"{e.trigger_time:.3f}", f"{e.window[0]:.3f}", f"{e.window[1]:.3f}"])


def render(story: str, condition: str, audio: str | None = None, words: str | None = None,
           plan: str | None = None, strict: bool = False, out_dir: str = OUT) -> str:
    audio = audio or os.path.join(STORIES, f"story_{story}.mp3")
    os.makedirs(out_dir, exist_ok=True)
    a_dur = audio_duration(audio)
    n_frames = int(round(video_duration(a_dur) * FPS))
    duration = n_frames / FPS
    planned, _ = plan_story(story, words, plan, strict=strict)
    write_csv(os.path.join(out_dir, f"{story}_gestures.csv"), planned)
    events = [Event(p.start, p.gesture, p.trigger) for p in planned] if condition == "moving" else []
    print(f"[{story}/{condition}] audio {a_dur:.2f} s -> video {duration:.2f} s ({n_frames} frames), "
          f"{len(events)} gestures")

    sim = StorySim()
    tmp = os.path.join(out_dir, f"_{story}_{condition}_silent.mp4")
    w = VideoWriter(tmp, sim.renderer.width, sim.renderer.height)
    t0 = time.time()

    def on_frame(k, rgb):
        w.write(rgb)
        if k % (FPS * 20) == 0 and k:
            print(f"  {k / FPS:6.1f} / {duration:.1f} s  ({time.time() - t0:.0f} s elapsed)", flush=True)

    try:
        run(sim, events, duration, on_frame=on_frame)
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
    ap.add_argument("--plan", default=None, help="gesture plan JSON (default stories/story_<X>_gestures.json)")
    ap.add_argument("--strict", action="store_true", help="error (instead of skipping) on a >= 6 s gap violation")
    ap.add_argument("--out-dir", default=OUT)
    a = ap.parse_args()
    render(a.story, a.condition, a.audio, a.words, a.plan, a.strict, a.out_dir)


if __name__ == "__main__":
    main()
