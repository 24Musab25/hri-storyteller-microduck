"""Headless Microduck simulation core for the storytelling videos.

Reuses scripts/infer_policy.py unchanged: the BAM actuator loader (the actuator
every policy is trained against) and PolicyInference (61D obs, 13D command).
Everything runs on CPU, deterministic, fixed-step: 50 Hz control, 4 x 5 ms
physics substeps, frames rendered at 30 fps off the simulation clock (no
wall-clock timing anywhere, so the same command produces the same video).
"""

from __future__ import annotations

import math
import os
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))

# infer_policy prints arrows etc.; the Windows console codepage (cp1254) can't.
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import mujoco  # noqa: E402
import infer_policy as ip  # noqa: E402  (scripts/infer_policy.py, Windows-patched)

STORY_DIR = os.path.join(REPO, "story")
SCENE_XML = os.path.join(STORY_DIR, "scene_story.xml")
POLICY_DIR = os.path.join(REPO, "policies")
VELSTAND = os.path.join(POLICY_DIR, "velstand.onnx")
SITSTAND = os.path.join(POLICY_DIR, "alpha_sitstand.onnx")
GROUND_PICK = os.path.join(POLICY_DIR, "alpha_ground_pick.onnx")

CONTROL_DT = 0.02          # 50 Hz policy
SIM_DT = 0.005             # physics step
DECIMATION = 4
FPS = 30
WIDTH, HEIGHT = 1280, 720

# Velstand command caps (training final ranges, see microduck_velocity_env_cfg):
#   neck_pitch / head_pitch +-1.10, head_yaw +-1.40, head_roll +-0.31 [rad]
#   body roll/pitch about +-10 deg trained on velstand v7+.
HEAD_CAP = np.array([1.10, 1.10, 1.40, 0.31], dtype=np.float32)

FALL_TILT_DEG = 45.0       # trunk tilt that counts as "fell"
FALL_Z = 0.045             # trunk height below which the robot is down (seated is ~0.066)


class RobotFell(RuntimeError):
    pass


class StorySim:
    """One velstand-driven Microduck in the story scene."""

    def __init__(self, scene_xml: str = SCENE_XML, policy_path: str = VELSTAND,
                 width: int = WIDTH, height: int = HEIGHT, camera: str | None = "story_cam",
                 render: bool = True, sitstand_path: str | None = SITSTAND,
                 ground_pick_path: str | None = GROUND_PICK):
        # Fixed BAM operating point = training's nominal (DR collapsed).
        bam_model = ip.load_bam_model(ip.BAM_KP_FW, 7.4, 0.0)
        self.model, self.data, self.bam_ctrl, _ = ip.load_mujoco_with_bam(
            scene_xml, bam_model, SIM_DT, 0.1, ip.BAM_VIN_MIN)
        # BAM rewrites these model fields every step; keep the load-time values so
        # reset() can restore them (mj_resetData only resets MjData).
        self._dof_frictionloss0 = self.model.dof_frictionloss.copy()
        self._dof_damping0 = self.model.dof_damping.copy()
        self.model.vis.global_.offwidth = max(width, self.model.vis.global_.offwidth)
        self.model.vis.global_.offheight = max(height, self.model.vis.global_.offheight)

        _stdout = sys.stdout
        sys.stdout = open(os.devnull, "w")  # PolicyInference is chatty
        try:
            self.policy = ip.PolicyInference(
                self.model, self.data, walking_onnx_path=policy_path,
                bam_ctrl=self.bam_ctrl, use_projected_gravity=True, new_cmd_obs=True,
                sitstand_onnx_path=sitstand_path, ground_pick_onnx_path=ground_pick_path,
                ground_pick_period=4.0)
        finally:
            sys.stdout.close()
            sys.stdout = _stdout

        jid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, "trunk_base_freejoint")
        self.qadr = int(self.model.jnt_qposadr[jid])
        self.vadr = int(self.model.jnt_dofadr[jid])
        self.camera = camera
        self.renderer = mujoco.Renderer(self.model, height, width) if render else None
        self.t = 0.0
        self.reset()

    # ------------------------------------------------------------------ state
    def reset(self, x: float = 0.0, y: float = 0.0, yaw: float = 0.0):
        mujoco.mj_resetData(self.model, self.data)
        self.model.dof_frictionloss[:] = self._dof_frictionloss0
        self.model.dof_damping[:] = self._dof_damping0
        a = self.qadr
        self.data.qpos[a:a + 3] = [x, y, 0.125]
        self.data.qpos[a + 3:a + 7] = [math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)]
        for i, q in enumerate(self.policy.joint_qpos_indices):
            self.data.qpos[q] = self.policy.default_pose[i]
        self.bam_ctrl.reset(self.data.qpos)
        # bam's reset() leaves last_ts at the previous episode's end time -> the
        # first dt after a reset would be negative and runs would differ.
        self.bam_ctrl.last_ts = self.data.time
        p = self.policy
        p.last_action[:] = 0.0
        p.sit_mode = p.ground_pick_mode = False
        p.current_policy, p.ort_session = "walking", p.walking_session
        self.policy.set_position_targets(self.policy.default_pose)
        mujoco.mj_forward(self.model, self.data)
        self.t = 0.0
        self.set_command()

    def set_command(self, twist=(0.0, 0.0, 0.0), head=(0.0, 0.0, 0.0, 0.0), body=(0.0,) * 6):
        """twist=[vx, vy, wz]; head=[neck_pitch, head_pitch, head_yaw, head_roll]
        (deltas from HOME, rad); body=[x, y, z, roll, pitch, yaw] (m, rad)."""
        p = self.policy
        p.vel_cmd = np.asarray(twist, dtype=np.float32)
        p.head_offset = np.clip(np.asarray(head, dtype=np.float32), -HEAD_CAP, HEAD_CAP)
        p.body_cmd = np.asarray(body, dtype=np.float32)
        p._update_command()

    def control_step(self):
        action = self.policy.infer()
        self.policy.apply_action(action)
        for _ in range(DECIMATION):
            self.bam_ctrl.update()
            mujoco.mj_step(self.model, self.data)
        self.t += CONTROL_DT
        if not np.all(np.isfinite(self.data.qpos)):
            raise RobotFell("simulation produced NaN")

    # --------------------------------------------------------------- queries
    def trunk_pos(self):
        return self.data.qpos[self.qadr:self.qadr + 3].copy()

    def trunk_yaw(self):
        qw, qx, qy, qz = self.data.qpos[self.qadr + 3:self.qadr + 7]
        return math.atan2(2 * (qw * qz + qx * qy), 1 - 2 * (qy * qy + qz * qz))

    # same names as world.Robot, so gestures.py drives both
    def pos(self):
        return self.trunk_pos()

    def yaw(self):
        return self.trunk_yaw()

    def tilt_deg(self):
        g = self.policy.get_projected_gravity()
        return math.degrees(math.acos(float(np.clip(-g[2], -1.0, 1.0))))

    def fallen(self):
        return self.tilt_deg() > FALL_TILT_DEG or self.trunk_pos()[2] < FALL_Z

    def head_joint_pos(self):
        return self.policy.get_joint_pos_relative()[5:9]

    def render(self):
        self.renderer.update_scene(self.data, camera=self.camera)
        return self.renderer.render()
