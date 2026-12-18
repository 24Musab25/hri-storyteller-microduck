"""Check the rendered videos.

    uv run python story/check_outputs.py

- prints frame count / duration of every MP4 in story/out
- moving/static pairs: identical frame count and duration (error otherwise)
- audio stream length matches the video
- saves PNG frames to story/out/check/: for every event of every story (Pıtır
  and friend gestures, scene cuts, object events), the moving frame at
  mid-event next to the static frame at the same time, plus first/last frames.
- static vs moving outside Pıtır's gestures: frames sampled where NO Pıtır
  gesture is active must show the same set (mean abs. difference reported).
"""

from __future__ import annotations

import csv
import glob
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import imageio.v3 as iio
import imageio_ffmpeg
import numpy as np

from engine import FFMPEG, media_info
from world import STORY_DIR

OUT = os.path.join(STORY_DIR, "out")
CHECK = os.path.join(OUT, "check")


def frame_at(path: str, sec: float) -> np.ndarray:
    r = subprocess.run([FFMPEG, "-loglevel", "error", "-ss", f"{sec:.3f}", "-i", path, "-frames:v", "1",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(720, 1280, 3)


def audio_seconds(path: str) -> float:
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", path, "-map", "0:a", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    h, m, s = re.findall(r"time=(\d+):(\d+):(\d+\.\d+)", r.stderr)[-1]
    return int(h) * 3600 + int(m) * 60 + float(s)


def main():
    os.makedirs(CHECK, exist_ok=True)
    ok = True
    infos = {}
    print(f"{'dosya':28s} {'kare':>6s} {'video sn':>9s} {'ses sn':>8s}")
    for p in sorted(glob.glob(os.path.join(OUT, "*.mp4"))):
        i = media_info(p)
        i["audio"] = audio_seconds(p)
        infos[os.path.basename(p)] = i
        flag = "" if abs(i["audio"] - i["seconds"]) < 0.1 else "  <-- ses/video uzunlugu farkli"
        ok &= not flag
        print(f"{os.path.basename(p):28s} {i['frames']:6d} {i['seconds']:9.2f} {i['audio']:8.2f}{flag}")
    for story in "AB":
        m, s = infos.get(f"{story}_moving.mp4"), infos.get(f"{story}_static.mp4")
        if not (m and s):
            print(f"{story}: cift eksik")
            ok = False
            continue
        same = m["frames"] == s["frames"]
        ok &= same
        print(f"{story}: moving {m['frames']} kare / static {s['frames']} kare -> "
              f"{'AYNI' if same else 'FARKLI!'}")
        mv, st = (os.path.join(OUT, f"{story}_{c}.mp4") for c in ("moving", "static"))
        with open(os.path.join(OUT, f"{story}_gestures.csv"), encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        for r in rows:
            t = (float(r["baslangic_sn"]) + float(r["bitis_sn"])) / 2
            if r["jest_adi"].startswith("sahne_gecisi"):
                t = float(r["bitis_sn"]) + 0.5            # just after the cut
            pair = np.concatenate([frame_at(mv, t)[::2, ::2], frame_at(st, t)[::2, ::2]], 1)
            iio.imwrite(os.path.join(CHECK, f"{story}_{t:06.1f}s_{r.get('robot', 'pitir')}_{r['jest_adi']}.png"), pair)
        # same set/camera/sky outside Pıtır's gestures (difference = Pıtır's small pose
        # offsets only; a wrong set would give a large difference)
        busy = [(float(r["baslangic_sn"]) - 0.5, float(r["bitis_sn"]) + 0.5) for r in rows
                if r.get("robot", "pitir") == "pitir"]
        diffs = []
        for t in np.arange(2.0, m["seconds"] - 1, 10.0):
            if any(a <= t <= b for a, b in busy):
                continue
            diffs.append(float(np.abs(frame_at(mv, t).astype(int) - frame_at(st, t).astype(int)).mean()))
        dmax = max(diffs) if diffs else 0.0
        same_scene = dmax < 12.0
        ok &= same_scene
        print(f"{story}: jest disi anlarda moving/static fark (ort. piksel, max) {dmax:.1f} "
              f"over {len(diffs)} kare -> {'AYNI SAHNE' if same_scene else 'SAHNE FARKLI!'}")
        last = m["seconds"] - 0.05
        iio.imwrite(os.path.join(CHECK, f"{story}_first_last.png"), np.concatenate(
            [np.concatenate([frame_at(mv, 0)[::2, ::2], frame_at(st, 0)[::2, ::2]], 1),
             np.concatenate([frame_at(mv, last)[::2, ::2], frame_at(st, last)[::2, ::2]], 1)], 0))
    print(f"kareler: {CHECK}  (her PNG: sol = moving, sag = static)")
    print("TUM KONTROLLER GECTI" if ok else "SORUN VAR (yukariya bakin)")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
