"""Timeline engine: plays a list of timed gestures on a StorySim and streams
frames (30 fps, sim clock) to a callback. Shared by the gesture tests, the
story renderer and the extra clips."""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass

import imageio_ffmpeg
import numpy as np

import gestures as G
from sim import CONTROL_DT, FPS, RobotFell, StorySim

PREROLL_S = 2.0   # unrecorded settle so the video starts on a calm, standing robot


@dataclass
class Event:
    start: float          # seconds on the VIDEO timeline
    gesture: str
    trigger: str = ""

    @property
    def end(self) -> float:
        return self.start + G.get(self.gesture).duration


class Timeline:
    def __init__(self, sim: StorySim, events: list[Event]):
        self.sim = sim
        self.events = sorted(events, key=lambda e: e.start)
        self._active = None      # (Event, Gesture)
        self._done = set()

    def _neutral(self):
        p = self.sim.policy
        if p.sit_mode:                       # should not happen, but never stay seated
            p.toggle_sit()
        if p.current_policy == "sit":
            p.current_policy, p.ort_session = "walking", p.walking_session
        self.sim.set_command()

    def step(self, t: float):
        """Choose the command for video time t, then advance one control step."""
        sim, p = self.sim, self.sim.policy
        # start / finish gestures
        if self._active and t >= self._active[0].end:
            self._active = None
            self._neutral()
        if self._active is None:
            for i, ev in enumerate(self.events):
                if i not in self._done and ev.start <= t < ev.end:
                    g = G.get(ev.gesture)
                    g.start(sim)
                    self._active = (ev, g)
                    self._done.add(i)
                    break
        if self._active:
            ev, g = self._active
            cmd = g.command(t - ev.start, sim)
            if cmd.mode == "sit" and not p.sit_mode:
                p.toggle_sit()
            elif cmd.mode == "stand" and p.sit_mode:
                p.toggle_sit()
            elif cmd.mode == "ground_pick" and not g.state.get("picked"):
                p.trigger_ground_pick()          # one episode; it hands back to velstand itself
                g.state["picked"] = True
            if cmd.mode is None and p.current_policy == "sit" and not p.sit_mode:
                p.current_policy, p.ort_session = "walking", p.walking_session   # sitstand -> velstand
            if p.ground_pick_mode:
                sim.set_command()                # head/body slots zero; phase written below
            else:
                sim.set_command(cmd.twist, cmd.head, cmd.body)
            p.update_ground_pick_phase(CONTROL_DT)
        sim.control_step()
        if sim.fallen():
            where = f"'{self._active[0].gesture}' jesti sirasinda" if self._active else "notr durusta (jest yok)"
            raise RobotFell(f"Robot dustu: t={t:.2f} s, {where} "
                            f"(egim={sim.tilt_deg():.0f} derece, z={sim.trunk_pos()[2]*1000:.0f} mm)")

    def active_name(self):
        return self._active[0].gesture if self._active else None


def run(sim: StorySim, events: list[Event], duration: float, on_frame=None, on_step=None):
    """Simulate `duration` seconds of video. on_frame(k, rgb) per video frame,
    on_step(t, timeline) per control step. Returns the number of frames."""
    sim.reset()
    sim.set_command()
    for _ in range(int(PREROLL_S / CONTROL_DT)):
        sim.control_step()
    tl = Timeline(sim, events)
    n_frames = int(round(duration * FPS))
    step = 0
    for k in range(n_frames):
        t_frame = k / FPS
        while step * CONTROL_DT < t_frame - 1e-9:
            t = step * CONTROL_DT
            tl.step(t)
            if on_step:
                on_step(t, tl)
            step += 1
        if on_frame:
            on_frame(k, sim.render())
    return n_frames


class VideoWriter:
    """H.264 MP4 via the ffmpeg binary bundled with imageio-ffmpeg."""

    def __init__(self, path: str, width: int, height: int, fps: int = FPS):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.path = path
        self.gen = imageio_ffmpeg.write_frames(
            path, (width, height), fps=fps, codec="libx264", pix_fmt_out="yuv420p",
            quality=None, bitrate=None,
            output_params=["-crf", "18", "-preset", "medium"], macro_block_size=8)
        self.gen.send(None)
        self.count = 0

    def write(self, rgb: np.ndarray):
        self.gen.send(np.ascontiguousarray(rgb))
        self.count += 1

    def close(self):
        self.gen.close()


FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def mux_audio(video: str, audio: str | None, out: str, duration: float, lead_s: float = 1.0):
    """Add audio (delayed by lead_s, padded with silence) to a silent video; the
    output is cut to exactly `duration` so moving/static pairs stay identical.
    audio=None writes a silent AAC track (keeps every file the same format)."""
    if audio:
        ms = int(round(lead_s * 1000))
        cmd = [FFMPEG, "-y", "-loglevel", "error", "-i", video, "-i", audio,
               "-filter_complex", f"[1:a]aresample=44100,adelay={ms}|{ms},apad[a]",
               "-map", "0:v", "-map", "[a]"]
    else:
        cmd = [FFMPEG, "-y", "-loglevel", "error", "-i", video,
               "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-map", "0:v", "-map", "1:a"]
    cmd += ["-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-t", f"{duration:.3f}",
            "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)


def media_info(path: str) -> dict:
    """Frame count + duration of the video stream (decoded count, not header guess)."""
    r = imageio_ffmpeg.count_frames_and_secs(path)
    return {"frames": r[0], "seconds": r[1]}
