"""Named gestures for the storytelling Microduck.

A gesture produces the 13D policy command [twist(3), head(4), body(6)] as a
function of time since its start (and, for closed-loop ones, of the sim state).
Almost everything runs inside ONE policy (velstand: walk + head pose + body
pose), so transitions are smooth; `oturma` and `yerden_alma` hand over to the
sitstand / ground-pick policies and back.

Sign conventions, MEASURED in sim (story/_signs.py, velstand.onnx):
  head = [neck_pitch, head_pitch, head_yaw, head_roll]   (delta from HOME, rad)
    head_pitch +  -> look DOWN      head_pitch -  -> look UP
    neck_pitch    -> tracked well only in the - direction (policy uses it to balance)
    head_yaw   +  -> turn head to the robot's LEFT
    head_roll  +  -> tilt head (cap 0.31 rad)
  body = [x, y, z, roll, pitch, yaw]; roll/pitch ~ +-0.17 rad gives ~8.5 deg trunk tilt.
    body z and body yaw are not usefully tracked by velstand -> unused.
  twist = [vx, vy, wz]; velstand walks forward (vx >= ~0.2) and turns in place
    (wz); backward/lateral commands are ignored at this scale -> unused.

Beak: the beak (soft_mouth_top) is a fixed visual mesh, there is NO mouth
joint in the model, so "gaga acma" is not possible.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

ZERO_TWIST = (0.0, 0.0, 0.0)
ZERO_HEAD = (0.0, 0.0, 0.0, 0.0)
ZERO_BODY = (0.0,) * 6


def smoothstep(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def envelope(t: float, T: float, ramp_in: float, ramp_out: float) -> float:
    """0 -> 1 (smooth, ramp_in) -> hold -> 0 (smooth, ramp_out) over [0, T]."""
    if t <= 0 or t >= T:
        return 0.0
    return min(smoothstep(t / ramp_in), smoothstep((T - t) / ramp_out))


def keyframes(t: float, keys: list[tuple[float, float]]) -> float:
    """Piecewise smoothstep interpolation through (time, value) keys."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * smoothstep((t - t0) / (t1 - t0))
    return keys[-1][1]


def wrap(a: float) -> float:
    return (a + math.pi) % (2 * math.pi) - math.pi


@dataclass
class Command:
    twist: tuple = ZERO_TWIST
    head: tuple = ZERO_HEAD
    body: tuple = ZERO_BODY
    # optional policy-mode request handled by the renderer: None | "sit" | "stand" | "ground_pick"
    mode: str | None = None


@dataclass
class Gesture:
    name: str
    duration: float
    description: str
    fn: callable = field(repr=False)
    # gesture needs to see the sim (closed-loop heading etc.)
    closed_loop: bool = False

    def start(self, sim):
        # heading reference = the story's HOME heading (reset yaw 0), not the
        # heading at gesture start, so small residuals never accumulate.
        self.state = {"yaw0": 0.0, "pos0": sim.trunk_pos()}

    def command(self, t: float, sim) -> Command:
        return self.fn(t, sim, self.state) if self.closed_loop else self.fn(t)


# ---------------------------------------------------------------- head/body only
def _bas_sallama(t):            # nod "yes": 3 head-pitch cycles
    T = 2.2
    a = 0.38 * envelope(t, T, 0.25, 0.35) * math.sin(2 * math.pi * 1.5 * t)
    return Command(head=(0.0, 0.15 * envelope(t, T, 0.3, 0.4) + a, 0.0, 0.0))


def _etrafa_bakma(t):           # look left, then right, back to centre
    yaw = keyframes(t, [(0.0, 0.0), (0.7, 0.9), (1.4, 0.9), (2.3, -0.9), (3.0, -0.9), (3.6, 0.0)])
    return Command(head=(0.0, 0.0, yaw, 0.0))


def _yere_bakma(t):             # look down at the ground, hold, back
    e = keyframes(t, [(0.0, 0.0), (0.7, 1.0), (2.2, 1.0), (3.0, 0.0)])
    return Command(head=(0.0, 1.0 * e, 0.0, 0.0), body=(0, 0, 0, 0, 0.10 * e, 0))


def _yukari_bakma(t):           # look up at the sky, hold, back
    e = keyframes(t, [(0.0, 0.0), (0.8, 1.0), (2.2, 1.0), (3.0, 0.0)])
    return Command(head=(-0.8 * e, -0.8 * e, 0.0, 0.0))


def _egilme(t):                 # bow / greet: trunk + head forward
    e = keyframes(t, [(0.0, 0.0), (0.8, 1.0), (1.6, 1.0), (2.5, 0.0)])
    return Command(head=(0.0, 0.7 * e, 0.0, 0.0), body=(0, 0, 0, 0, 0.17 * e, 0))


def _kafa_egme(t):              # curious head tilt
    e = keyframes(t, [(0.0, 0.0), (0.5, 1.0), (1.5, 1.0), (2.2, 0.0)])
    return Command(head=(0.0, -0.15 * e, 0.25 * e, 0.31 * e))


def _heyecan(t):                # excited: quick head wiggle while looking up
    T = 2.4
    e = envelope(t, T, 0.3, 0.4)
    wig = 0.45 * e * math.sin(2 * math.pi * 2.5 * t)
    return Command(head=(-0.3 * e, -0.3 * e, wig, 0.0),
                   body=(0, 0, 0, 0.08 * e * math.sin(2 * math.pi * 1.25 * t), 0, 0))


def _sasirma(t):                # surprise: head jerks back/up, short hold
    e = keyframes(t, [(0.0, 0.0), (0.25, 1.0), (1.2, 1.0), (2.0, 0.0)])
    return Command(head=(-0.6 * e, -0.5 * e, 0.0, 0.0), body=(0, 0, 0, 0, -0.12 * e, 0))


def _uzgun(t):                  # sad: head droops, slow
    e = keyframes(t, [(0.0, 0.0), (1.0, 1.0), (2.2, 1.0), (3.2, 0.0)])
    return Command(head=(0.0, 0.8 * e, 0.0, -0.2 * e), body=(0, 0, 0, 0, 0.06 * e, 0))


def _bas_hayir(t):              # shake head "no"
    T = 2.2
    a = 0.55 * envelope(t, T, 0.25, 0.35) * math.sin(2 * math.pi * 1.4 * t)
    return Command(head=(0.0, 0.0, a, 0.0))


# ------------------------------------------------- attention getters (look at the camera)
# story_cam sits ~20 deg to the robot's right (robot faces +x, camera at y<0):
# head_yaw -0.35 points the face into the lens.
CAM_YAW = -0.35


def _to_cam(t, T, ramp=0.4):
    return keyframes(t, [(0.0, 0.0), (ramp, 1.0), (T - 0.5, 1.0), (T, 0.0)])


def _dikkat_sallama(t):         # turn to the camera and nod
    T = 3.2
    c = _to_cam(t, T)
    nod = 0.35 * envelope(t - 0.6, 1.9, 0.2, 0.3) * math.sin(2 * math.pi * 1.6 * (t - 0.6))
    return Command(head=(0.0, -0.1 * c + nod, CAM_YAW * c, 0.0))


def _dikkat_merak(t):           # look at the camera with a curious tilt
    T = 3.2
    c = _to_cam(t, T)
    tilt = keyframes(t, [(0.0, 0.0), (0.6, 0.0), (1.0, 1.0), (2.4, 1.0), (2.8, 0.0)])
    return Command(head=(0.0, -0.2 * c, CAM_YAW * c, -0.31 * tilt))


def _dikkat_selam(t):           # look at the camera and bow
    T = 3.2
    c = _to_cam(t, T)
    bow = keyframes(t, [(0.0, 0.0), (0.6, 0.0), (1.3, 1.0), (2.0, 1.0), (2.8, 0.0)])
    return Command(head=(0.0, 0.6 * bow - 0.1 * c, CAM_YAW * c, 0.0), body=(0, 0, 0, 0, 0.17 * bow, 0))


def _dikkat_heyecan(t):         # look at the camera, excited wiggle
    T = 3.2
    c = _to_cam(t, T)
    e = envelope(t - 0.5, 2.2, 0.3, 0.4)
    wig = 0.4 * e * math.sin(2 * math.pi * 2.5 * (t - 0.5))
    return Command(head=(-0.3 * c, -0.25 * c, CAM_YAW * c + wig, 0.0))


# ------------------------------------------------------------- locomotion (closed loop)
WZ_MAX = 1.5
WZ_MIN = 1.0        # velstand barely turns (creeps) below ~1 rad/s when standing
HOME_TOL = math.radians(4.0)
# Measured: when velstand stops after a slow in-place turn, its stopping step
# rotates the trunk ~5 deg AGAINST the turn direction. Corrections therefore aim
# this far past the target.
STOP_KICK = math.radians(5.0)
REST_S = 0.8        # zero command after a correction: velstand's stopping step itself
                    # rotates the trunk a few degrees, so measure only after it settles


def _p_turn(err: float, k: float = 2.0, wmax: float = 1.2) -> float:
    """Yaw-rate command to remove heading error err (standing, turn in place)."""
    return float(-math.copysign(min(max(k * abs(err), WZ_MIN), wmax), err))


def _walk_heading(err: float, k: float = 2.0) -> float:
    """Smooth proportional heading hold while walking (no minimum, no bang-bang)."""
    return float(np.clip(-k * err, -0.8, 0.8))


def _home_heading(t, sim, st, target=0.0, key="home"):
    """Turn in place to `target`, rest, re-measure, retry (max 4). Returns a Command;
    sets st[key+'_done'] once the heading is within HOME_TOL after resting."""
    h = st.setdefault(key, {"phase": "turn", "t0": t, "tries": 0, "aim": None})
    err = wrap(sim.trunk_yaw() - target)
    if h["phase"] == "done":
        return Command()
    if h["phase"] == "turn":
        if h["aim"] is None:
            if abs(err) < HOME_TOL:                  # already home: just rest/verify
                h.update(phase="rest", t0=t)
                return Command()
            h["aim"] = target - math.copysign(STOP_KICK, err)
            h["sign"] = math.copysign(1.0, wrap(sim.trunk_yaw() - h["aim"]))
        err_aim = wrap(sim.trunk_yaw() - h["aim"])
        if math.copysign(1.0, err_aim) != h["sign"] or abs(err_aim) < 0.02 or t - h["t0"] > 4.0:
            h.update(phase="rest", t0=t, aim=None)
            return Command()
        return Command(twist=(0.0, 0.0, _p_turn(err_aim)))
    # rest
    if t - h["t0"] >= REST_S:
        h["tries"] += 1
        if abs(err) < HOME_TOL or h["tries"] >= 4:
            h["phase"] = "done"
            st[key + "_done"] = True
        else:
            h.update(phase="turn", t0=t)
    return Command()


def _donme(t, sim, st):
    """Full turn in place (360 deg), then home on the story heading."""
    yaw = sim.trunk_yaw()
    st["turned"] = st.get("turned", 0.0) + wrap(yaw - st.get("last_yaw", yaw))
    st["last_yaw"] = yaw
    if not st.get("spun"):
        if st["turned"] < 2 * math.pi - 0.5 and t < 5.0:
            return Command(twist=(0.0, 0.0, WZ_MAX))
        st["spun"] = True
    return _home_heading(t, sim, st, st["yaw0"])


def _yurume_ileri(t, sim, st):
    """A few steps forward, turn around, walk back to the start spot, turn to face
    the camera again (closed loop on position and heading)."""
    phase = st.setdefault("phase", "out")
    yaw0, p0 = st["yaw0"], st["pos0"]
    yaw, p = sim.trunk_yaw(), sim.trunk_pos()
    fwd = np.array([math.cos(yaw0), math.sin(yaw0)])
    s = float(np.dot(p[:2] - p0[:2], fwd))          # progress along the home heading
    if phase == "out":
        if s > 0.09:
            st["phase"] = "turn1"
        return Command(twist=(0.3, 0.0, _walk_heading(wrap(yaw - yaw0))))
    if phase == "turn1":
        err = wrap(yaw - (yaw0 + math.pi))
        if abs(err) < 0.15:
            st["phase"] = "back"
        return Command(twist=(0.0, 0.0, _p_turn(err, 2.0, WZ_MAX)))
    if phase == "back":
        if s < 0.02:
            st["phase"] = "home"
            st.pop("home", None)
        return Command(twist=(0.3, 0.0, _walk_heading(wrap(yaw - (yaw0 + math.pi)))))
    return _home_heading(t, sim, st, yaw0)


# ------------------------------------------------------------- policy hand-offs
def _oturma(t, sim, st):
    """Sit down (sitstand policy), stay seated, stand back up, then velstand
    turns back to the story heading (sitting rotates the robot ~15 deg)."""
    if t < 3.0:
        return Command(mode="sit")
    if t < 5.5:
        return Command(mode="stand")
    return _home_heading(t, sim, st, st["yaw0"])


def _yerden_alma(t):
    """Ground pick: bends down and touches the ground with the beak (episodic policy)."""
    return Command(mode="ground_pick")


GESTURES: dict[str, Gesture] = {g.name: g for g in [
    Gesture("bas_sallama", 2.2, "Basini evet der gibi sallar", _bas_sallama),
    Gesture("bas_hayir", 2.2, "Basini hayir der gibi saga sola sallar", _bas_hayir),
    Gesture("etrafa_bakma", 3.6, "Once sola sonra saga bakar", _etrafa_bakma),
    Gesture("yere_bakma", 3.0, "Yere bakar, bekler, doner", _yere_bakma),
    Gesture("yukari_bakma", 3.0, "Gokyuzune bakar", _yukari_bakma),
    Gesture("egilme", 2.5, "One egilip selam verir", _egilme),
    Gesture("kafa_egme", 2.2, "Merakla basini yana yatirir", _kafa_egme),
    Gesture("heyecan", 2.4, "Heyecanla basini kipirdatir", _heyecan),
    Gesture("sasirma", 2.0, "Sasirip basini geri ceker", _sasirma),
    Gesture("uzgun", 3.2, "Uzgun, basini one egik tutar", _uzgun),
    Gesture("dikkat_sallama", 3.2, "Kameraya doner ve basini sallar", _dikkat_sallama),
    Gesture("dikkat_merak", 3.2, "Kameraya bakip merakla basini yatirir", _dikkat_merak),
    Gesture("dikkat_selam", 3.2, "Kameraya bakip egilerek selam verir", _dikkat_selam),
    Gesture("dikkat_heyecan", 3.2, "Kameraya bakip heyecanla kipirdar", _dikkat_heyecan),
    Gesture("donme", 6.5, "Yerinde tam bir tur doner", _donme, closed_loop=True),
    Gesture("yurume_ileri", 9.5, "Birkac adim ileri gider ve geri doner", _yurume_ileri, closed_loop=True),
    Gesture("oturma", 8.5, "Oturur ve kalkar (sitstand)", _oturma, closed_loop=True),
    Gesture("yerden_alma", 3.6, "Egilip gagasiyla yere dokunur (ground pick)", _yerden_alma),
]}


def get(name: str) -> Gesture:
    if name not in GESTURES:
        raise KeyError(f"unknown gesture '{name}'. Known: {', '.join(GESTURES)}")
    return GESTURES[name]
