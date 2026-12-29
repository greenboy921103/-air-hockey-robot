"""Idealized LiDAR line-of-sight study. No geom labels enter the robot."""

import csv
import math

import mujoco as mj
import numpy as np
from compare_sensors import OUT, SWEEPS, model_for, start


def beams():
    angles = np.arange(1440) * np.pi / 720
    circle = np.column_stack((np.cos(angles), np.sin(angles), np.zeros_like(angles)))
    yield "wall2d", [0, -0.299, 0.009], circle
    yield "goal2d", [0.640, 0, 0.009], circle
    for w, h in [(80, 45), (160, 90)]:
        scale = 2 * math.tan(math.radians(24)) / h
        u, v = np.meshgrid(np.arange(w) - (w - 1) / 2, np.arange(h) - (h - 1) / 2)
        cone = np.column_stack((u.ravel() * scale, v.ravel() * scale, -np.ones(w * h)))
        yield (
            f"top3d_{w}",
            [0, 0, 0.82],
            cone / np.linalg.norm(cone, axis=1, keepdims=True),
        )


def ray_counts(m, d, pos, directions):
    ids = np.full(len(directions), -1, dtype=np.int32)
    dist = np.zeros(len(ids))
    mj.mj_multiRay(
        m,
        d,
        np.asarray(pos),
        directions.ravel(),
        None,
        True,
        -1,
        ids,
        dist,
        None,
        len(ids),
        3.0,
    )
    # Geometry ID is for evaluating the first visible surface only.
    return int(np.count_nonzero(ids == m.geom("disc").id)), int(
        np.count_nonzero(ids == m.geom("beam").id)
    )


def main():
    m = model_for(640)
    with (OUT / "top60-frames.csv").open() as file:
        frames = list(csv.DictReader(file))
    bycase = {k: [a for a in frames if a["case"] == k] for k in [*SWEEPS, "pass"]}
    assert [len(v) for v in list(bycase.values())[:3]] == [70, 55, 44]
    with (
        (OUT / "rays.csv").open("w", newline="") as f,
        (OUT / "ray-frames.csv").open("w", newline="") as log,
    ):
        summary = csv.writer(f)
        summary.writerow(
            "probe case frames rays_per_scan any_hit three_hits max_zero_frames min_hits max_hits".split()
        )
        record = csv.writer(log)
        record.writerow(
            "probe case frame time_s disc_first_hits beam_first_hits".split()
        )
        for name, origin, dirs in beams():
            for key, rows in bycase.items():
                hits = []
                burst = longest = 0
                for row in rows:
                    # Replay each recorded pose at 60 Hz; no dynamics are advanced here.
                    x, y, px, py = [
                        float(row[k]) / 1000
                        for k in ("true_x_mm", "true_y_mm", "pad_x_mm", "pad_y_mm")
                    ]
                    d = start(m, x, y, 0.0)
                    d.joint("robot_x").qpos[0] = px - 0.52
                    d.joint("robot_y").qpos[0] = py
                    mj.mj_forward(m, d)
                    n, b = ray_counts(m, d, origin, dirs)
                    hits.append(n)
                    record.writerow([name, key, row["frame"], row["time_s"], n, b])
                    burst = 0 if n else burst + 1
                    longest = max(longest, burst)
                out = [
                    name,
                    key,
                    len(rows),
                    len(dirs),
                    sum(h > 0 for h in hits),
                    sum(h >= 3 for h in hits),
                    longest,
                    min(hits),
                    max(hits),
                ]
                print(*out)
                summary.writerow(out)


if __name__ == "__main__":
    main()
