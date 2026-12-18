"""Check that world.Robot reproduces PolicyInference (scripts/infer_policy.py):
same initial state -> same 61D observation and (nearly) the same trajectory.

    uv run python story/test_world.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, mujoco
from sim import StorySim                      # v1: PolicyInference on the single-robot scene
from world import World

old = StorySim(render=False)
new = World(render=False, robots=("pitir",))
r = new.robots["pitir"]
print("contact excludes: old", old.model.nexclude, "new", new.model.nexclude)
# identical start: v1 reset pose
old.reset()
a = r.qadr
new.data.qpos[a:a + 3] = old.data.qpos[old.qadr:old.qadr + 3]
new.data.qpos[a + 3:a + 7] = old.data.qpos[old.qadr + 3:old.qadr + 7]
mujoco.mj_forward(new.model, new.data)
cmds = [((0, 0, 0), (0, 0, 0, 0))] * 100 + [((0, 0, 0), (0, 0.6, 0.8, 0.2))] * 100 + [((0.3, 0, 0), (0, 0, 0, 0))] * 100
worst_obs, worst_pos = 0.0, 0.0
for k, (tw, hd) in enumerate(cmds):
    old.set_command(twist=tw, head=hd); r.set_command(twist=tw, head=hd)
    o1, o2 = old.policy.get_observations(), r.observation()
    if k == 0:
        print("step0 obs max|diff| =", float(np.abs(o1 - o2).max()))
    worst_obs = max(worst_obs, float(np.abs(o1 - o2).max()))
    old.control_step(); new.control_step()
    worst_pos = max(worst_pos, float(np.abs(old.trunk_pos() - r.pos()).max()))
print(f"300 steps: max obs diff {worst_obs:.2e}, max trunk pos diff {worst_pos*1000:.3f} mm")
