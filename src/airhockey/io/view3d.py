"""Read-only perspective view of the current simulation. Never integrates physics."""

import copy
import math
import numpy as np
import mujoco as mj
import pygame as pg


class Projection:
    """Mono projection of the actual MuJoCo perspective cameras onto a pygame viewport."""

    def __init__(self, scene, viewport):
        a, b = scene.camera
        self.eye = (a.pos.astype(float) + b.pos) * 0.5
        self.f = a.forward.astype(float)
        self.up = a.up.astype(float)
        self.side = np.cross(self.f, self.up)
        self.center = np.array(viewport.center, float)
        self.focal = viewport.h * a.frustum_near / (a.frustum_top - a.frustum_bottom)
        self.rect = viewport.copy()

    def pixel(self, x, y, z=0.035):
        delta = np.array((x, y, z)) - self.eye
        depth = self.f @ delta
        if depth <= 0.001:
            return None
        return self.center + self.focal / depth * np.array(
            (self.side @ delta, -self.up @ delta)
        )

    def world(self, pos, z=0.035):
        dx, dy = (np.asarray(pos) - self.center) / self.focal
        direction = self.f + dx * self.side - dy * self.up
        if direction[2] >= -1e-5:
            return None
        k = (z - self.eye[2]) / direction[2]
        if k <= 0:
            return None
        return (self.eye + k * direction)[:2]


class View:
    presets = [
        ("전체", 90, -46, 1.125, (0.0, -0.025, 0.015)),
        ("위에서", 90, -88, 1.025, (0.0, 0.0, 0.01)),
        ("사람 쪽", 20, -36, 1.65, (-0.14, -0.04, 0.01)),
        ("로봇 골문", 108, -32, 0.62, (0.59, 0.0, 0.016)),
    ]

    def __init__(self, a, low=False):
        self.low = low
        self.w, self.h = (640, 280) if low else (1280, 560)
        # Display copy avoids frame-dependent changes to the solver and contact data.
        self.m = copy.copy(a.m)
        self.m.vis.quality.offsamples = 1 if low else 4
        self.m.vis.quality.shadowsize = 1024
        self.m.vis.headlight.ambient[:] = (0.40, 0.42, 0.45)
        self.m.vis.headlight.diffuse[:] = (0.25, 0.25, 0.25)
        # Material tint on visual copy only. Keep the puck/mark visible in bright light.
        self.m.geom("surface").rgba[:3] = (0.65, 0.80, 0.84)
        self.m.geom("ring_center").rgba[:3] = (0.65, 0.80, 0.84)
        for side in ("left", "right"):
            self.m.geom(side + "_inner").rgba[:3] = (0.65, 0.80, 0.84)
            self.m.geom(side + "_bridge").rgba[:3] = (0.65, 0.80, 0.84)
        self.m.geom("disc").rgba[:3] = (0.08, 0.093, 0.15)
        self.d = mj.MjData(self.m)
        self.renderer = mj.Renderer(self.m, height=self.h, width=self.w)
        self.opt = mj.MjvOption()
        self.cam = mj.MjvCamera()
        mj.mjv_defaultCamera(self.cam)
        self.proj = None
        self.visible = True
        self.preset(0)

    def preset(self, i):
        self.index = i % len(self.presets)
        self.name, self.cam.azimuth, self.cam.elevation, self.cam.distance, point = (
            self.presets[self.index]
        )
        self.cam.lookat[:] = point

    def orbit(self, dx, dy, pan=False):
        if pan:
            angle = math.radians(self.cam.azimuth)
            c, s = math.cos(angle), math.sin(angle)
            self.cam.lookat[:2] += (
                self.cam.distance
                * 0.00165
                * np.array((-dx * s + dy * c, dx * c + dy * s))
            )
            self.cam.lookat[:2] = np.clip(self.cam.lookat[:2], (-0.9, -0.4), (0.9, 0.4))
        else:
            self.cam.azimuth = (self.cam.azimuth - 0.38 * dx) % 360.0
            self.cam.elevation = max(-89.0, min(-8.0, self.cam.elevation - 0.29 * dy))
        self.name = "자유 시점"

    def zoom(self, notches):
        self.cam.distance = max(
            0.28, min(3.0, self.cam.distance * math.exp(-0.12 * notches))
        )
        self.name = "자유 시점"

    def draw(self, a, out, dual=False):
        rect = pg.Rect(608, 126, 656, 448) if dual else pg.Rect(0, 76, 1280, 560)
        # Only positions affect the displayed rigid bodies. No mj_step on this copy.
        self.d.qpos[:] = a.d.qpos
        self.d.qvel[:] = a.d.qvel
        self.d.time = a.d.time
        mj.mj_fwdPosition(self.m, self.d)
        self.opt.geomgroup[3] = int(self.visible)
        rend = self.renderer
        distance = self.cam.distance
        try:
            if dual:
                self.cam.distance = distance * (1.43 if self.index != 2 else 1.15)
            rend.update_scene(self.d, camera=self.cam, scene_option=self.opt)
        finally:
            self.cam.distance = distance
        scene = rend.scene
        scene.flags[mj.mjtRndFlag.mjRND_SHADOW] = int(not self.low)
        self.proj = Projection(scene, rect)
        # Render-only plinth. Never inserted into the physical model.
        g = scene.geoms[scene.ngeom]
        mj.mjv_initGeom(
            g,
            mj.mjtGeom.mjGEOM_BOX,
            np.array([30.0, 30.0, 0.01]),
            np.array([0.0, 0.0, -0.090]),
            np.eye(3).ravel(),
            np.array([0.065, 0.136, 0.205, 1], np.float32),
        )
        scene.ngeom += 1
        rgb = rend.render()
        src = pg.image.frombuffer(rgb, (self.w, self.h), "RGB")
        width = round(self.h * rect.w / rect.h)
        src = src.subsurface(((self.w - width) // 2, 0, width, self.h))
        if src.get_size() != rect.size:
            src = pg.transform.scale(src, rect.size)
        out.blit(src, rect)
        return rect

    def close(self):
        if self.renderer is not None:
            self.renderer.close()
            self.renderer = None
