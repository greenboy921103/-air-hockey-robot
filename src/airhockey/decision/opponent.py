"""Opponent policy uses labelled range observations, clock and encoder feedback."""

import math
from airhockey.safety.court import RADII, line, clearance, project
from airhockey.control.axis import limit

STYLES = {"rally": "적극적 랠리", "counter": "수비 후 반격", "adaptive": "상황 적응"}
STRATEGIES = {"A": "적극 개입", "D": "경로 예측"}
LEVELS = {"relaxed": "여유", "standard": "표준", "quick": "민첩"}
from airhockey.config import SETTINGS
HZ = SETTINGS["observation_hz"]


def forecast(shape, p, v):
    """Estimate the unopposed path by line/circle intersections on the robot half."""
    x, y = map(float, p)
    vx, vy = map(float, v)
    r = RADII[shape]
    cx, cy = 0.6 - r, 0.3 - r
    clock = 0.0
    contact_y = None
    hit_count = 0
    for _ in range(8):
        candidates = []
        if vx < -0.00001:
            candidates.append((-x / vx, "return", 0.0, 0.0))
        if vx > 0.00001:
            t = (line(shape) - x) / vx
            if abs(y + t * vy) <= 0.080:
                candidates.append((t, "goal", 0.0, 0.0))
            t = (0.58 - x) / vx
            if 0.080 < abs(y + t * vy) <= cy + 0.00001:
                candidates.append((t, "wall", 1.0, 0.0))
        if abs(vy) > 0.00001:
            t = (math.copysign(0.28, vy) - y) / vy
            if 0 <= x + t * vx <= cx + 0.00001:
                candidates.append((t, "wall", 0.0, math.copysign(1.0, vy)))
        if r:
            for sy in (-1, 1):
                u, w = x - cx, y - sy * cy
                b = u * vx + w * vy
                a = vx * vx + vy * vy
                disc = b * b - a * (u * u + w * w - (r - 0.020) ** 2)
                if disc < 0 or a < 1e-9:
                    continue
                t = (-b + math.sqrt(disc)) / a
                nx, ny = (u + t * vx) / (r - 0.020), (w + t * vy) / (r - 0.020)
                if nx >= 0 and sy * ny >= 0 and abs(y + vy * t) > 0.08:
                    candidates.append((t, "wall", nx, ny))
        events = [e for e in candidates if e[0] > 1e-6]
        if not events:
            break
        t, kind, nx, ny = min(events)
        if contact_y is None and vx > 0.001 and x <= 0.465 <= x + vx * t:
            contact_y = y + (0.465 - x) * vy / vx
        clock += t
        if clock > 4.0:
            break
        if kind != "wall":
            return kind, clock, contact_y, hit_count
        x, y = x + t * vx, y + t * vy
        vn = vx * nx + vy * ny
        vx, vy = vx - 1.72 * vn * nx, vy - 1.72 * vn * ny
        hit_count += 1
    return "uncertain", None, contact_y, hit_count


def choose(a):
    g = a.guard
    a.outlook = "tracking"
    a.path_time = None
    a.path_bounces = 0
    if rail_sweep(a):
        return
    if a.classic or g.seen is None or g.velocity is None:
        return
    x, y = g.seen
    vx, vy = g.velocity
    speed = math.hypot(vx, vy)
    if x <= 0:
        return
    if (
        len(g.track) >= 5
        and 0.065 < x < 0.38
        and abs(y) > 0.24
        and speed < 0.12
        and vx > -0.06
        and x < a.pad[0] - 0.058
    ):
        # Seen on a slow grazing bank: rearming a backswing on each noisy
        # velocity reversal left the puck untouched. Use a continuous approach.
        g.aim("CHASE", x - 0.028, limit(y, 0.256))
        return
    if a.strategy == "D" and speed > 0.13:
        result, eta, intercept, n = forecast(a.c.shape, g.seen, g.velocity)
        a.outlook = result
        a.path_time = eta
        a.path_bounces = n
        if (
            result == "return"
            and eta < 2.15
            and abs(y) > 0.079
            and g.intent not in ("SWING", "WIND")
        ):
            g.aim("WATCH", 0.52, limit(y * 0.14, 0.048))
            return
        if (
            result == "goal"
            and vx > 0.22
            and intercept is not None
            and g.intent == "BLOCK"
        ):
            g.aim("BLOCK", 0.52, intercept)
    if g.intent in ("SWEEP", "DETOUR", "BRAKE", "ACQUIRE"):
        return
    if (
        a.style == "counter"
        and vx > 0.16
        and x < 0.465
        and speed > 0.21
        and g.intent not in ("SWING", "WIND")
    ):
        yp = g.intercept if g.intercept is not None else y
        g.aim("BLOCK", 0.52, limit(yp, 0.205))
    elif a.style == "rally" and g.intent in ("SWING", "CHASE", "BLOCK", "WIND"):
        tx, ty = g.raw
        if g.intent == "BLOCK" and x < 0.35:
            tx = 0.475
        g.aim(g.intent, tx, ty + limit(ty * 0.075, 0.009))
    elif a.style == "counter" and g.intent in ("SWING", "WIND"):
        tx, ty = g.raw
        g.aim(g.intent, tx, ty - limit(ty * 0.06, 0.006))


def rail_sweep(a):
    """For slow pucks on an arc approach along its tangent, away from our goal."""
    g = a.guard
    r = RADII[a.c.shape]
    if not r or a.classic or g.seen is None or g.velocity is None:
        a.sweep = None
        return False
    x, y = g.seen
    t = a.last_obs
    u, v = x - (0.6 - r), abs(y) - (0.3 - r)
    length = math.hypot(u, v)
    if (
        (a.c.shape == "capsule" and abs(y) < 0.19)
        or x < 0.255
        or abs(y) < 0.11
        or u < -0.04
        or v < -0.01
        or length < r - 0.075
        or math.hypot(*g.velocity) > 0.10
    ):
        a.sweep = None
        return False
    if not a.sweep:
        if math.hypot(*g.velocity) > 0.047 or len(g.track) < 5:
            return False
        a.sweep = ["align", t, 1 if y > 0 else -1]
    phase, began, sign = a.sweep
    if t - began > 2.45:
        a.sweep = None
        return False
    nx, ny = u / length, v / length

    def pos(side, inset):
        return project(
            a.c.shape,
            x + side * ny - inset * nx,
            y - sign * (side * nx + inset * ny),
            0.045,
        )

    target = pos(0.082, 0.070)
    if phase == "align":
        if math.dist(a.pad, target) > 0.015 and t - began < 1.35:
            g.aim("DETOUR", *target)
            return True
        a.sweep[0] = "tap"
    if math.dist(a.pad, g.seen) < 0.056:
        a.sweep = None
        g.aim("HOME", 0.52, 0)
        return True
    if r < 0.1:
        # A wide sweep squeezes the puck into this small radius.
        g.aim("SWEEP", *pos(-0.015, 0.018))
        return True
    if ny < 0.87:
        g.aim("SWEEP", *pos(-0.045, 0.028))
        return True
    near = pos(0.055, 0.023)
    if a.sweep[0] == "tap" and math.dist(a.pad, near) > 0.012 and t - began < 1.65:
        g.aim("SWEEP", *near)
    else:
        a.sweep[0] = "cross"
        g.aim("SWEEP", *pos(-0.045, 0.015))
    return True
