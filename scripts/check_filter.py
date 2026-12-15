"""Paired detection ablation using the same physical sweep and same pixels."""

import csv
import cv2
import numpy as np
import mujoco as mj
from compare_sensors import model_for, OUT, SWEEPS, estimate, start, g


def main():
    with (OUT / "fill-test.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["width", "case", "frame", "original_error_mm", "fill40_error_mm"]
        )
        for width in [320, 640, 960]:
            m = model_for(width)
            with mj.Renderer(m, width * 9 // 16, width) as r:
                for name, (x, y, v, duration) in SWEEPS.items():
                    d = start(m, x, y, v)
                    prev = np.zeros(2)
                    frame = 0
                    for step in range(round(duration / 0.002) + 1):
                        mj.mj_forward(m, d)
                        if step == round(frame / (60 * 0.002)):
                            r.update_scene(d, camera="top")
                            img = r.render()
                            mask = cv2.inRange(
                                cv2.cvtColor(img, cv2.COLOR_RGB2HSV),
                                (0, 0, 10),
                                (179, 94, 98),
                            )
                            errors = []
                            for fill in [0, 0.4]:
                                p = estimate(mask, "top", 0.017, 0.02, fill)
                                errors.append(
                                    ""
                                    if p is None
                                    else round(
                                        float(
                                            np.linalg.norm(p - d.body("puck").xpos[:2])
                                            * 1000
                                        ),
                                        4,
                                    )
                                )
                            if width == 960 and name == "blind" and frame == 26:
                                g.save("high-false", img)
                                _, _, stats, centers = cv2.connectedComponentsWithStats(
                                    mask
                                )
                                print(
                                    [
                                        (list(map(int, s)), list(map(float, c)))
                                        for s, c in zip(stats, centers)
                                        if 460 < s[-1] < 1050
                                    ]
                                )
                            writer.writerow([width, name, frame, *errors])
                            frame += 1
                        prev, _ = g.drive(d, np.array([0.245, 0.15]), prev, 0.002)
                        mj.mj_step(m, d)


if __name__ == "__main__":
    main()
