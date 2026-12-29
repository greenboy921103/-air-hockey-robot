"""Shared court geometry, in metres. Coordinates refer to the inside of the rails."""

import math
from functools import lru_cache

from airhockey.config import SETTINGS
RADII = SETTINGS["corner_radius_m"]
LABELS = {
    "rect": "직각형",
    "round75": "둥근 모서리 75",
    "round": "둥근 모서리 150",
    "capsule": "캡슐형",
}


@lru_cache(None)
def points(shape):
    # Top right inner contour from the goal to the long straight.
    r = RADII[shape]
    if not r:
        return ((0.6, 0.1), (0.6, 0.3))
    a = math.asin(0.1 / r) if r == 0.3 else 0.0
    n = math.ceil((math.pi / 2 - a) * r / 0.016)
    arc = [
        (
            0.6 - r + r * math.cos(a + (math.pi / 2 - a) * i / n),
            0.3 - r + r * math.sin(a + (math.pi / 2 - a) * i / n),
        )
        for i in range(n + 1)
    ]
    if r < 0.3:
        arc.insert(0, (0.6, 0.1))
    return tuple(arc)


def outline(shape):
    q = points(shape)
    return [
        (sx * x, sy * y)
        for sx, sy, seq in [
            (1, 1, q),
            (-1, 1, reversed(q)),
            (-1, -1, q),
            (1, -1, reversed(q)),
        ]
        for x, y in seq
    ]


def line(shape):
    return points(shape)[0][0]


def clearance(shape, x, y, radius=0.035):
    """Conservative circular envelope. Reserve chord sagitta on the polygonal wall."""
    x, y = abs(x), abs(y)
    r = RADII[shape]
    gap = min(line(shape) - x, 0.3 - y)
    if r:
        u, v = x - (0.6 - r), y - (0.3 - r)
        if u > 0 and v > 0:
            gap = min(gap, r - math.hypot(u, v) - 0.00045)
    return gap - radius


def project(shape, x, y, pad=0.041):
    if shape == "rect":
        return x, y
    r = RADII[shape]
    ax, ay = 0.6 - r, 0.3 - r
    u, v = max(0, abs(x) - ax), max(0, abs(y) - ay)
    length = math.hypot(u, v)
    if length > r - pad:
        k = (r - pad) / length
        x = math.copysign(abs(x) - u * (1 - k), x)
        y = math.copysign(abs(y) - v * (1 - k), y)
    return math.copysign(min(abs(x), line(shape) - pad), x), y


def stop_gap(shape, x, y, vx, vy, ax, ay):
    def end(p, v, a):
        q = p + v * (0.012 + abs(v) / (2 * 0.86 * a))
        return max(abs(p), abs(q))

    return clearance(shape, end(x, vx, ax), end(y, vy, ay))


def walls(shape, box, assets, geoms, ice, navy, teal, orange, blue, fmt):
    q = points(shape)
    # Physical wall chords terminate at the two goal posts. The base mesh
    # follows the polygon. Only the flat physical floor supports the puck.
    poly = outline(shape)
    for name, z, bottom, color in (
        ("base", -0.029, -0.048, navy),
        ("surface", 0, -0.03, ice),
    ):
        vertices = [c for h in (bottom, z) for x, y in poly for c in (x, y, h)]
        assets.append(f'<mesh name="{name}_outline" vertex="{fmt(vertices)}"/>')
        flags = 'contype="0" conaffinity="0" group="2"' if name == "base" else ""
        geoms.append(
            f'<geom name="{name}" type="mesh" mesh="{name}_outline" rgba="{color}" {flags}/>'
        )

    for sy in (-1, 1):
        box(f"side_wall{sy}", (0, 0.31 * sy, 0.025), (q[-1][0] + 0.0002, 0.01, 0.025))
        box(
            f"side_trim{sy}",
            (0, 0.31 * sy, 0.0503),
            (q[-1][0], 0.002, 0.0003),
            teal,
            True,
        )
        for sx, name, color in [(-1, "left", blue), (1, "right", orange)]:
            for i, ((x, y), (a, b)) in enumerate(zip(q, q[1:])):
                dx, dy = a - x, b - y
                length = math.hypot(dx, dy)
                mx, my = (
                    sx * ((x + a) / 2 + 0.010 * dy / length),
                    sy * ((y + b) / 2 - 0.010 * dx / length),
                )
                attr = f'euler="0 0 {math.atan2(sy * dy, sx * dx)}"'
                title = f"{name}_post{sy}" if not i else f"arc_wall{sx}_{sy}_{i}"
                box(
                    title,
                    (mx, my, 0.025),
                    (length / 2 + 0.000015, 0.010, 0.025),
                    navy,
                    False,
                    attr,
                )
                box(
                    title + "_paint",
                    (mx, my, 0.0503),
                    (length / 2 + 0.000015, 0.002, 0.0003),
                    color,
                    True,
                    attr,
                )
