"""Camera dropout ablation on the unchanged dual-camera model. See docs/experiments.md."""
import csv
import sys
from collections import deque

import cv2
import mujoco as mj
import numpy as np

import check_gantry as g
from compare_sensors import ROOT, read_camera, start

# All cases start at x = 0.15 m, vx = 0.50 m/s. Values are y (m), vy (m/s).
PATHS = {"straight": (.12, 0.), "diagonal": (.12, -.25), "bounce": (.20, .35)}
RULES = ("normal", "home", "brake", "hold", "aux0", "aux-40", "aux+40")


def simulate(m, renderer, path, rule, margin):
    y, vy = PATHS[path]
    d = start(m, .15, y, .50)
    d.joint("puck_y").qvel[0] = vy
    tracker, queue = g.Tracker(), deque()
    frame = 0
    previous = np.zeros(2)
    target = g.HOME
    saved_y, last = None, -1.0
    pair = {m.geom("disc").id, m.geom("mallet").id}
    dt = m.opt.timestep
    record = dict(path=path, rule=rule, upper_margin_mm=margin,
                  contact_s="", lateral_gap_mm="", cross_s="", violation_s="",
                  violation_y_mm="", peak_abs_y_mm=0, outcome="no_cross")
    for step in range(round(1.5 / dt) + 1):
        mj.mj_forward(m, d)
        now = step * dt
        puck = d.body("puck").xpos[:2].copy()
        pad = d.body("robot_paddle").xpos[:2].copy()
        record["peak_abs_y_mm"] = max(record["peak_abs_y_mm"], round(abs(pad[1])*1000, 4))
        # Log the first violation and stop that case, even if the puck is now crossing.
        if np.any(pad < g.LOW - 1e-8) or np.any(pad > g.HIGH + 1e-8):
            record.update(outcome="limit_stop", violation_s=round(now, 3),
                          violation_y_mm=round(pad[1]*1000, 4))
            break
        assert abs(d.body("gantry").xpos[0] - pad[0]) < 1e-8
        assert abs(d.body("carriage").xpos[1] - pad[1]) < 1e-8
        if record["contact_s"] == "" and any({c.geom1, c.geom2} == pair for c in d.contact):
            record.update(contact_s=round(now, 3), lateral_gap_mm=round(abs(puck[1]-pad[1])*1000, 2))
        if record["contact_s"] != "" and puck[0] < 0:
            record.update(outcome="cross", cross_s=round(now, 3))
            break
        while queue and queue[0][0] <= step:
            _, stamp, measurement = queue.popleft()
            mode, xy, vel = tracker.update(now, stamp, measurement)
            encoder = g.HOME + np.round(d.sensordata[:2], 4)
            target = g.choose_target(mode, xy, vel, encoder)
            if mode == "track":
                saved_y, last = target[1], stamp
            if mode == "defend" and saved_y is not None and now-last <= .250001:
                if rule == "hold":
                    target = np.array([.520, saved_y])
                elif rule == "brake":
                    target = np.array([.520, encoder[1]])
        if step == round(frame / (60 * dt)):
            missing = rule != "normal" and .2 <= now < .4
            value = None
            if not missing:
                for camera in ("top", "end"):
                    value, _, _ = read_camera(renderer, d, camera, True)
                    if value is not None:
                        break
            elif rule.startswith("aux") and frame % 2 == 0:
                # Idealized 30 Hz source only during dropout. NOT a real UWB experiment.
                value = np.round(puck/.005)*.005 + np.array([0., float(rule[3:])/1000])
            queue.append((round((frame/60 + 1/60)/dt), now, value))
            frame += 1
        # Original comparison changed only the positive x/y command bounds.
        previous, acc = g.drive(d, np.minimum(target, g.HIGH-margin/1000), previous, dt)
        assert np.linalg.norm(previous) <= 1.000001 and acc <= 3.000001
        mj.mj_step(m, d)
    return record


def main():
    print(sys.version.split()[0], mj.__version__, np.__version__, cv2.__version__)
    m = mj.MjModel.from_xml_path(str(ROOT/"models/air_hockey_v2_dual.xml"))
    cases = [(p, r, 10) for p in PATHS for r in RULES]
    cases.extend(("bounce", "normal", x) for x in (15, 20, 25, 30))
    out = ROOT/"results"/"recovery.csv"
    out.parent.mkdir(exist_ok=True)
    with mj.Renderer(m, 360, 640) as renderer, out.open("w", newline="") as f:
        for i, case in enumerate(cases):
            row = simulate(m, renderer, *case)
            if i == 0:
                writer = csv.DictWriter(f, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
            print(*case, row["outcome"], flush=True)
    print(out)


if __name__ == "__main__":
    main()
