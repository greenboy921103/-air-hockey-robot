"""Sampled top-view range sensor."""

import math
import numpy as np
import mujoco as mj


class Scan:
    """Virtual overhead range scan, with known object labels. No puck pose read."""

    def __init__(self, model):
        self.eye = np.array([0.0, 0.0, 2.5])
        self.group = np.array([1, 0, 0, 0, 0, 0], np.uint8)
        self.disc = model.geom("disc").id
        self.coarse = np.stack(
            np.meshgrid(np.arange(-0.60, 0.601, 0.02), np.arange(-0.30, 0.301, 0.02)),
            axis=2,
        ).reshape(-1, 2)
        self.fine = np.stack(
            np.meshgrid(
                np.arange(-0.04, 0.0401, 0.002), np.arange(-0.04, 0.0401, 0.002)
            ),
            axis=2,
        ).reshape(-1, 2)
        self.enabled = True

    def hits(self, m, d, xy):
        n = len(xy)
        rays = np.empty((n, 3))
        rays[:, :2] = xy
        rays[:, 2] = 0.017 - self.eye[2]
        rays /= np.linalg.norm(rays, axis=1)[:, None]
        ids = np.empty(n, np.int32)
        dist = np.empty(n)
        mj.mj_multiRay(
            m, d, self.eye, rays.ravel(), self.group, False, -1, ids, dist, None, n, 4.0
        )
        return xy[ids == self.disc]

    def read(self, m, d):
        if not self.enabled:
            return None
        h = self.hits(m, d, self.coarse)
        if not len(h):
            return None
        h = self.hits(m, d, h.mean(axis=0) + self.fine)
        if len(h) < 70:
            return None
        return (h.min(axis=0) + h.max(axis=0)) * 0.5
