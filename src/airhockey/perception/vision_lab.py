"""E05 RGB-only candidate. The default game uses the original range sensor."""

from airhockey.perception.vision import Fusion
import mujoco as mj
import numpy as np
from math import tan, radians
import pygame as pg


class ColorFusion(Fusion):
    def image(self, d, name):
        # Disable the shadow render pass only on independent sensor cameras.
        self.cam.scene.flags[mj.mjtRndFlag.mjRND_SHADOW] = 0
        return super().image(d, name)

    def detect(self, m, d, name, rgb):
        # Puck is blue-black. The gantry stem is also dark but greener.
        r, g, b = rgb.astype(np.int16).transpose(2, 0, 1)
        ink = (
            (b < 60)
            & (b > 8)
            & (b > g * 1.25)
            & (b > r * 1.55)
            & (b < r * 2.6)
            & (g >= r)
            & (g < r * 1.6)
            & (self.bg[name] - r - g - b > 40)
        )
        mask = pg.mask.Mask((self.w, self.h))
        for y, x in zip(*np.where(ink)):
            mask.set_at((int(x), int(y)))
        comps = sorted(mask.connected_components(6), key=lambda c: -c.count())
        if not comps or len(comps) > 1 and comps[1].count() > 0.55 * comps[0].count():
            return None
        c = comps[0]
        rect = c.get_bounding_rects()[0]
        if (
            max(rect.size) > self.w * 0.066
            or min(rect.size) < 2
            or c.count() < rect.w * rect.h * 0.32
        ):
            return None
        points = np.array(
            [
                (x + 0.5, y + 0.5)
                for y in range(rect.top, rect.bottom)
                for x in range(rect.left, rect.right)
                if c.get_at((x, y))
            ]
        )
        u, v = points.mean(axis=0)
        cid = m.camera(name).id
        f = self.h * 0.5 / tan(radians(m.cam_fovy[cid] * 0.5))
        eye = d.cam_xpos[cid]
        ray = d.cam_xmat[cid].reshape(3, 3) @ np.array(
            [(u - self.w / 2) / f, (self.h / 2 - v) / f, -1]
        )
        if ray[2] >= -1e-5:
            return None
        # More side surface is visible in the oblique view.
        z = 0.017 if name == "top" else 0.013
        p = eye + ray * (z - eye[2]) / ray[2]
        if abs(p[0]) < 0.70 and abs(p[1]) < 0.30:
            return p[:2]
        return None
