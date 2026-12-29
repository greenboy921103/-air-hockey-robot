"""Ideal, synchronized range-only puck estimation. This is not a device benchmark."""

import csv

import cv2
import mujoco as mj
import numpy as np
from check_range import beams
from compare_sensors import CONFIG, HEADER, OUT, SHOTS, SWEEPS, TRACE, model_for, one


def fit_disc(points):
    # Use a simulated side-wall window. Remove fixed walls and segment by range gaps.
    groups = np.split(
        points,
        np.flatnonzero(np.linalg.norm(np.diff(points, axis=0), axis=1) > 0.016) + 1,
    )
    candidates = []
    for g in groups:
        if len(g) < 5:
            continue
        center = g.mean(axis=0)
        q = g - center
        c = np.linalg.lstsq(2 * q, np.sum(q * q, axis=1), rcond=None)[0]
        radii = np.linalg.norm(q - c, axis=1)
        if abs(np.mean(radii) - 0.020) < 0.003 and np.std(radii) < 0.0015:
            candidates.append(c + center)
    return candidates[0] if len(candidates) == 1 else None


def scan(probe):
    name, pos, dirs = probe
    dists = np.empty(len(dirs))
    # mj_multiRay requires an ID buffer. This estimator never reads the buffer.
    unused = np.empty(len(dirs), dtype=np.int32)
    origin = np.array(pos, dtype=float)

    def observe(model, d, cam, tuned):
        mj.mj_multiRay(
            model,
            d,
            origin,
            dirs.ravel(),
            None,
            True,
            -1,
            unused,
            dists,
            None,
            len(dirs),
            3.0,
        )
        pts = origin + dirs * dists[:, None]
        if name == "wall2d":
            inside = (
                (dists > 0)
                & (np.abs(pts[:, 0]) < 0.5999)
                & (np.abs(pts[:, 1]) < 0.2999)
            )
            center = fit_disc(pts[inside, :2])
        else:
            width = int(name.split("_")[-1])
            plausible = (
                (dists > 0)
                & (np.abs(pts[:, 2] - 0.017) < 0.001)
                & (np.abs(pts[:, 0]) < 0.599)
                & (np.abs(pts[:, 1]) < 0.299)
            )
            count, labels = cv2.connectedComponents(
                plausible.reshape(-1, width).astype(np.uint8)
            )
            choices = []
            for i in range(1, count):
                top = pts[labels.ravel() == i, :2]
                if len(top) >= 3 and np.max(np.ptp(top, axis=0)) <= 0.041:
                    choices.append(top.mean(axis=0))
            center = choices[0] if len(choices) == 1 else None
        return center, None, None

    return observe


def main():
    m = model_for(640)
    with (
        (OUT / "range-control.csv").open("w", newline="") as stream,
        (OUT / "range-control-frames.csv").open("w", newline="") as f,
    ):
        summary = csv.writer(stream)
        summary.writerow(HEADER)
        trace = csv.writer(f)
        trace.writerow(TRACE)
        for probe in beams():
            name = probe[0]
            if name == "goal2d":
                continue
            CONFIG[name] = (0, 60, (name,))
            reader = scan(probe)
            for case, params in {**SWEEPS, **SHOTS}.items():
                row = one(m, m, name, case, params, trace, reader)
                row[4] = 0  # None of these runs uses an RGB camera.
                summary.writerow(row)
                print(*row, flush=True)


if __name__ == "__main__":
    main()
