"""Holdout poses, a moving player paddle and camera calibration cross-check."""

import csv
import math

import mujoco as mj
import numpy as np
from compare_sensors import OUT, ROOT, g, model_for, read_camera, start
from range_control import beams, scan


def main():
    m = mj.MjModel.from_xml_path(str(ROOT / "models/air_hockey_v2_dual.xml"))
    ref = model_for(640)
    assert m.ncam == 2
    for cam in ("top", "end"):
        for field in ("pos", "quat", "fovy"):
            np.testing.assert_allclose(
                getattr(m.cam(cam), field), getattr(ref.cam(cam), field)
            )
    for key in (
        "body_pos",
        "body_mass",
        "jnt_range",
        "actuator_ctrlrange",
        "geom_size",
    ):
        np.testing.assert_allclose(getattr(m, key), getattr(ref, key))
    probes = [scan(p) for p in beams() if p[0] in ("wall2d", "top3d_160")]

    def error(xy, real):
        return "" if xy is None else round(float(np.linalg.norm(real - xy) * 1000), 3)

    with (
        mj.Renderer(m, 360, 640) as r,
        (OUT / "holdout.csv").open("w", newline="") as f,
    ):
        log = csv.writer(f)
        log.writerow(
            "case frame x_mm y_mm robot_x_mm robot_y_mm player_x_mm player_y_mm top_err end_original_err end_tuned_err dual_err player_err wall2d_err top3d_160_err".split()
        )

        def capture(case, i, d):
            mj.mj_forward(m, d)
            puck = d.body("puck").xpos[:2]
            player = d.body("player_paddle").xpos[:2]
            paddle = d.body("robot_paddle").xpos[:2]
            assert np.linalg.norm(puck - paddle) > 0.055
            top, blue, _ = read_camera(r, d, "top", True)
            raw = read_camera(r, d, "end", False)[0]
            alt = read_camera(r, d, "end", True)[0]
            dual = top if top is not None else alt
            log.writerow(
                [
                    case,
                    i,
                    *g.mm(puck),
                    *g.mm(paddle),
                    *g.mm(player),
                    *[error(x, puck) for x in (top, raw, alt, dual)],
                    error(blue, player),
                    *[error(p(m, d, None, None)[0], puck) for p in probes],
                ]
            )

        # Discrete fixtures, independent of the three camera sweeps.
        i = 0
        for gx in (0.190, 0.330, 0.485):
            for y in (-0.225, -0.085, 0.085, 0.225):
                for offset in (-0.055, -0.025, 0, 0.025, 0.055):
                    d = start(m, gx + offset, y, 0)
                    d.joint("robot_x").qpos[0] = gx - 0.52
                    capture("grid", i, d)
                    i += 1
        # Align the side sensor, the robot paddle and the puck on a single ray.
        for i, x in enumerate((0.12, 0.25, 0.4)):
            d = start(m, x, 0.16, 0)
            d.joint("robot_x").qpos[0] = x * 0.65 - 0.52
            d.joint("robot_y").qpos[0] = -0.299 + 0.65 * 0.459
            capture("side_block", i, d)
        # Dynamic scene with an external force on the player's slide joint.
        d = start(m, 0.11, -0.16, 0.40)
        prev = np.zeros(2)
        i = 0
        for step in range(501):
            mj.mj_forward(m, d)
            if step == round(i / (60 * 0.002)):
                capture("moving_player", i, d)
                i += 1
            d.qfrc_applied[m.joint("player_y").dofadr[0]] = 0.24 * math.cos(
                2 * math.pi * d.time
            )
            prev, _ = g.drive(d, np.array([0.28, 0.13]), prev, 0.002)
            mj.mj_step(m, d)
        assert i == 61
    print("MuJoCo", mj.__version__, "holdout measurements", 60 + 3 + i)


if __name__ == "__main__":
    main()
