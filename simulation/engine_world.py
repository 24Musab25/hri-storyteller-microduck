"""Timeline engine for the multi-robot story world (v2).

Robot events  : timed gestures, each for one robot ("pitir" | "friend").
World events  : identical in BOTH conditions (moving / static):
    cut    -> fade to black (FADE_OUT), teleport to the new set while black
              (BLACK), fade in (FADE_IN). Sky, light, camera change with the set.
    obj    -> story object: "fall" (drops from the branch) | "hang" | "hidden".
The static condition simply has no Pıtır gestures (the friend's reactions and
all world events stay identical), so frame count, audio, camera, sets and
timing are the same in both.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

import gestures as G
from world import CONTROL_DT, FPS, SETS, RobotFell, World

PREROLL_S = 2.0
FADE_OUT, BLACK, FADE_IN = 0.5, 0.4, 0.5
CUT_LEN = FADE_OUT + BLACK + FADE_IN


@dataclass
class REvent:
    start: float
    gesture: str
    robot: str = "pitir"
    trigger: str = ""

    @property
    def end(self) -> float:
        return self.start + G.get(self.gesture).duration


@dataclass
class WEvent:
    start: float
    kind: str              # "cut" | "obj"
    arg: str               # set name | obj state
    entrance: bool = False  # cut: Pıtır appears at its entrance pose (moving + giris follows)

    @property
    def end(self) -> float:
        return self.start + (CUT_LEN if self.kind == "cut" else 0.0)


def entrance_pose(set_name: str, back: float):
    x, y, yaw = SETS[set_name]["pitir"]
    return (x - back * np.cos(yaw), y - back * np.sin(yaw), yaw)


class RobotTimeline:
    def __init__(self, world: World, name: str, events: list[REvent]):
        self.w, self.name = world, name
        self.r = world.robots[name]
        self.events = sorted([e for e in events if e.robot == name], key=lambda e: e.start)
        self.active = None
        self.done = set()

    def _neutral(self):
        if self.r.mode == "sit":                 # never stay in sitstand after a gesture
            self.r.request("walk")
        self.r.set_command()

    def step(self, t: float):
        r = self.r
        if self.active and t >= self.active[0].end:
            self.active = None
            self._neutral()
        if self.active is None:
            for i, ev in enumerate(self.events):
                if i not in self.done and ev.start <= t < ev.end:
                    g = G.get(ev.gesture)
                    others = {n: o for n, o in self.w.robots.items() if n != self.name}
                    g.start(r, home=SETS[self.w.set_name][self.name], others=others)
                    self.active = (ev, g)
                    self.done.add(i)
                    break
        if not self.active:
            return
        ev, g = self.active
        cmd = g.command(t - ev.start, r)
        if cmd.mode == "sit":
            r.request("sit")
        elif cmd.mode == "stand":
            r.request("stand")
        elif cmd.mode == "ground_pick" and not g.state.get("picked"):
            r.request("ground_pick")
            g.state["picked"] = True
        if cmd.mode is None and r.mode == "sit" and r.sit_flag == 0.0:
            r.request("walk")                    # stood up: sitstand -> velstand
        r.set_command(cmd.twist, cmd.head, cmd.body)
        if cmd.world == "obj_beak" and self.name == "pitir" and self.w.obj_state == "ground":
            if np.linalg.norm(r.mouth_pos()[:2] - np.asarray(self.w.obj_ground_pos()[:2])) < 0.07:
                self.w.object_event("beak")

    def active_name(self):
        return self.active[0].gesture if self.active else None


class StoryRun:
    """Drives a World through robot + world events on the video clock."""

    def __init__(self, world: World, first_set: str, revents: list[REvent], wevents: list[WEvent],
                 pitir_entrance: bool = False):
        self.w = world
        self.first_set = first_set
        self.revents = revents
        self.wevents = sorted(wevents, key=lambda e: e.start)
        self.pitir_entrance = pitir_entrance
        self._wdone = set()
        self.tls = {}

    def fade_at(self, t: float) -> float:
        for e in self.wevents:
            if e.kind != "cut":
                continue
            if e.start <= t < e.start + FADE_OUT:
                return (t - e.start) / FADE_OUT
            if e.start + FADE_OUT <= t < e.start + FADE_OUT + BLACK:
                return 1.0
            if e.start + FADE_OUT + BLACK <= t < e.end:
                return 1.0 - (t - e.start - FADE_OUT - BLACK) / FADE_IN
        return 0.0

    def _world_events(self, t: float):
        for i, e in enumerate(self.wevents):
            if i in self._wdone:
                continue
            if e.kind == "cut" and t >= e.start + FADE_OUT:
                pose = entrance_pose(e.arg, G.GIRIS_BACK) if e.entrance else None
                self.w.goto_set(e.arg, pitir_pose=pose)
                if self.w.obj_state == "beak":
                    self.w.object_event("hidden")
                for tl in self.tls.values():     # a gesture never spans a cut (validated in plan)
                    tl.active = None
                self._wdone.add(i)
            elif e.kind == "obj" and t >= e.start:
                self.w.object_event(e.arg)
                self._wdone.add(i)

    def run(self, duration: float, on_frame=None, on_step=None, render=True) -> int:
        w = self.w
        pose = entrance_pose(self.first_set, G.GIRIS_BACK) if self.pitir_entrance else None
        w.reset(self.first_set, pitir_pose=pose)
        for r in w.robots.values():
            r.set_command()
        for _ in range(int(PREROLL_S / CONTROL_DT)):
            w.control_step()
        w.t_video0 = w.t
        self.tls = {n: RobotTimeline(w, n, self.revents) for n in w.robots}
        n_frames = int(round(duration * FPS))
        step = 0
        for k in range(n_frames):
            tf = k / FPS
            while step * CONTROL_DT < tf - 1e-9:
                t = step * CONTROL_DT
                self._world_events(t)
                for tl in self.tls.values():
                    tl.step(t)
                w.control_step()
                for n, r in w.robots.items():
                    if r.fallen():
                        tl = self.tls[n]
                        where = f"'{tl.active_name()}' jesti sirasinda" if tl.active else "notr durusta (jest yok)"
                        raise RobotFell(f"{n} dustu: t={t:.2f} s, {where} (egim={r.tilt_deg():.0f} derece, "
                                        f"z={r.pos()[2]*1000:.0f} mm, set={w.set_name})")
                if on_step:
                    on_step(t, self)
                step += 1
            w.fade = self.fade_at(tf)
            if on_frame:
                on_frame(k, w.render() if render else None)
        return n_frames
