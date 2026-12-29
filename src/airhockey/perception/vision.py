"""Two view RGB sensor for controlled experiments. No object IDs in detector."""

from math import tan, radians, dist
import time
import numpy as np
import mujoco as mj
import pygame as pg


class Fusion:
    def __init__(self, m, d, w=320, h=180):
        self.w, self.h = w, h
        self.views = ("top", "end")
        self.option = mj.MjvOption()
        self.option.geomgroup[:] = 1
        self.cam = mj.Renderer(m, height=h, width=w)
        self.bg = {}
        self.enabled = True
        self.out = []
        # Static calibration in a separate empty-puck scene before tracking.
        clean = mj.MjData(m)
        j = m.joint("puck_free").qposadr[0]
        clean.qpos[j : j + 3] = [0, 0, -1]
        mj.mj_forward(m, clean)
        for name in self.views:
            self.bg[name] = self.image(clean, name).astype("int16").sum(axis=2)

    def image(self, d, name):
        self.cam.update_scene(d, camera=name, scene_option=self.option)
        return self.cam.render()

    def close(self):
        self.cam.close()

    def detect(self, m, d, name, rgb):
        cid = m.camera(name).id
        ink = (rgb.max(axis=2) < 99) & (
            self.bg[name] - rgb.sum(axis=2, dtype=np.int16) > 100
        )
        # Reject large moving shadows and long narrow structural edges.
        mask = pg.mask.Mask((self.w, self.h))
        for y, x in zip(*np.where(ink)):
            mask.set_at((int(x), int(y)))
        candidates = []
        f = self.h * 0.5 / tan(radians(m.cam_fovy[cid] * 0.5))
        eye = d.cam_xpos[cid]
        for c in mask.connected_components(7):
            r = c.get_bounding_rects()[0]
            if (
                max(r.size) > self.w * 0.066
                or min(r.size) < 2
                or c.count() < r.w * r.h * 0.32
            ):
                continue
            dx = (r.centerx + 0.5 * (r.w % 2) - self.w / 2) / f
            dy = (self.h / 2 - r.centery - 0.5 * (r.h % 2)) / f
            ray = d.cam_xmat[cid].reshape(3, 3) @ np.array([dx, dy, -1])
            if ray[2] >= -1e-5:
                continue
            p = eye + ray * (0.017 - eye[2]) / ray[2]
            if abs(p[0]) < 0.70 and abs(p[1]) < 0.30:
                candidates.append((c.count(), p[:2]))
        if not candidates:
            return None
        candidates.sort(key=lambda r: -r[0])
        if len(candidates) > 1 and candidates[1][0] > 0.55 * candidates[0][0]:
            return None
        return candidates[0][1]

    def read(self, m, d):
        if not self.enabled:
            return None
        t = time.perf_counter()
        p, q = [self.detect(m, d, n, self.image(d, n)) for n in self.views]
        if p is not None and q is not None:
            if dist(p, q) > 0.022:
                result, mode = None, "disagree"
            else:
                result, mode = 0.7 * p + 0.3 * q, "pair"
        elif p is not None:
            result, mode = p, "top"
        elif q is not None:
            result, mode = q, "end"
        else:
            result, mode = None, "lost"
        self.out.append((d.time, p, q, result, mode, (time.perf_counter() - t) * 1e3))
        return result
