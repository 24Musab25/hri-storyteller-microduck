"""Extra videos: calibration clip and short attention-getter clips.

    uv run python story/make_extras.py                # all
    uv run python story/make_extras.py calibration
    uv run python story/make_extras.py attention

calibration.mp4  ~40 s, no story: the robot does a few gestures while a voice
                 repeats "Ses seviyesini ayarlayabilirsiniz" (stories/calibration_tts.mp3,
                 made with tts.py --text; falls back to a soft 440 Hz tone if missing).
attention_<name>.mp4  3.6 s clips, robot turns its face to the camera and
                 nods / tilts / bows / wiggles (silent audio track).
Same scene, camera and light as the story videos.
"""

from __future__ import annotations

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engine import FFMPEG, Event, VideoWriter, media_info, mux_audio, run  # noqa: E402
from plan import STORIES  # noqa: E402
from sim import FPS, STORY_DIR, StorySim  # noqa: E402

OUT = os.path.join(STORY_DIR, "out")
CALIB_EVENTS = [(2.0, "etrafa_bakma"), (9.5, "bas_sallama"), (16.0, "yukari_bakma"),
                (22.5, "kafa_egme"), (29.0, "egilme"), (35.0, "heyecan")]
CALIB_S = 40.0
ATTENTION = ["dikkat_sallama", "dikkat_merak", "dikkat_selam", "dikkat_heyecan"]
ATTENTION_S = 3.6


def _render(sim, events, duration, silent_path):
    w = VideoWriter(silent_path, sim.renderer.width, sim.renderer.height)
    n = run(sim, [Event(t, g) for t, g in events], duration, on_frame=lambda k, rgb: w.write(rgb))
    w.close()
    return n


def calibration(sim):
    tmp = os.path.join(OUT, "_calibration_silent.mp4")
    _render(sim, CALIB_EVENTS, CALIB_S, tmp)
    out = os.path.join(OUT, "calibration.mp4")
    tts = os.path.join(STORIES, "calibration_tts.mp3")
    if os.path.exists(tts):
        # voice + 3 s pause, looped over the whole clip
        pad = os.path.join(OUT, "_calibration_pad.wav")
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", tts, "-af", "apad=pad_dur=3",
                        "-ar", "44100", pad], check=True)
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", tmp, "-stream_loop", "-1", "-i", pad,
                        "-filter_complex", "[1:a]adelay=1000|1000[a]", "-map", "0:v", "-map", "[a]",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-t", f"{CALIB_S:.3f}",
                        "-movflags", "+faststart", out], check=True)
        os.remove(pad)
    else:
        print("calibration_tts.mp3 yok -> yumusak 440 Hz ton kullaniliyor")
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", tmp, "-f", "lavfi",
                        "-i", "sine=frequency=440:sample_rate=44100", "-filter_complex",
                        "[1:a]volume=0.15[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy",
                        "-c:a", "aac", "-t", f"{CALIB_S:.3f}", out], check=True)
    os.remove(tmp)
    print(out, media_info(out))


def attention(sim):
    for g in ATTENTION:
        tmp = os.path.join(OUT, f"_{g}_silent.mp4")
        _render(sim, [(0.2, g)], ATTENTION_S, tmp)
        out = os.path.join(OUT, f"attention_{g.replace('dikkat_', '')}.mp4")
        mux_audio(tmp, None, out, ATTENTION_S)
        os.remove(tmp)
        print(out, media_info(out))


def main():
    os.makedirs(OUT, exist_ok=True)
    which = sys.argv[1:] or ["calibration", "attention"]
    sim = StorySim()
    if "calibration" in which:
        calibration(sim)
    if "attention" in which:
        attention(sim)


if __name__ == "__main__":
    main()
