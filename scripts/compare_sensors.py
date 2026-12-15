"""Reproducible day-7 camera study. Run from the repository root with Python."""

import csv
import math
import sys
from collections import deque
from pathlib import Path

import check_gantry as g
import cv2
import mujoco as mj
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "sensors"
OUT.mkdir(parents=True, exist_ok=True)
cv2.setNumThreads(1)
# Name, width (16:9), frames/sec, active views. No truth-based camera selection.
CONFIG = {
    "tuned60": (640, 60, ("top", "end")),
    "top60": (640, 60, ("top",)),
    "dual60": (640, 60, ("top", "end")),
    "end60": (640, 60, ("end",)),
    "top30": (640, 30, ("top",)),
    "top120": (640, 120, ("top",)),
    "low60": (320, 60, ("top",)),
    "high60": (960, 60, ("top",)),
}
# x, y, vx, limit in seconds. The same motor command in each sweep.
SWEEPS = {
    "blind": (0.35, -0.12, 0.0, 1.15),
    "near": (0.42, -0.19, 0.0, 0.90),
    "moving": (0.15, -0.12, 0.5, 0.72),
}
SHOTS = {
    "pass": (0.15, 0.12, 0.50, 1.5),
    "primary_loss": (0.15, 0.12, 0.50, 1.5),
    "all_loss": (0.15, 0.12, 0.50, 1.5),
}
for speed in (0.5, 1.0, 1.5):
    for y in (-60, 0, 60):
        SHOTS[f"r10_{speed}_{y}"] = (-0.3, y / 1000, speed, 2.70)


def model_for(width):
    xml = (ROOT / "models/air_hockey_v2.xml").read_text(encoding="utf-8")
    # Axis +X in the image points down and toward +X. Aim at (0.2,0,0).
    cam = '<camera name="end" pos="1 0 .82" xyaxes=".82 0 -.8 0 1 0" fovy="48"/>'
    m = mj.MjModel.from_xml_string(xml.replace("<worldbody>", "<worldbody>" + cam))
    m.vis.global_.offwidth = max(width, 640)
    m.vis.global_.offheight = max(width * 9 // 16, 480)
    return m


def estimate(mask, cam, z, radius, min_fill=0.0):
    h, w = mask.shape
    f = h / (2 * math.tan(math.radians(24)))
    _, _, parts, centers = cv2.connectedComponentsWithStats(mask)
    ca, sa = (
        (1.0, 0.0)
        if cam == "top"
        else (0.82 / math.hypot(0.82, 0.8), 0.8 / math.hypot(0.82, 0.8))
    )
    pos = 0.0 if cam == "top" else 1.0
    candidates = []
    for (_, _, bw, bh, area), (u, v) in zip(parts[1:], centers[1:]):
        a, b = (u - (w - 1) / 2) / f, ((h - 1) / 2 - v) / f
        # Intersection of the pixel ray with the calibrated object plane.
        depth = (0.82 - z) / (ca + a * sa)
        x = pos + depth * (a * ca - sa)
        y = depth * b
        expected = math.pi * (radius * f / depth) ** 2 * (0.82 - z) / depth
        if cam == "top":
            ok = 0.62 * expected <= area <= 1.45 * expected and 0.70 < bw / bh < 1.45
        else:
            # In the oblique view the visible cylinder side adds pixels.
            ok = 0.62 * expected <= area <= 2.40 * expected and 0.40 < bw / bh < 1.75
        if ok and area / (bw * bh) >= min_fill and abs(x) < 0.6 and abs(y) < 0.3:
            candidates.append(np.array([x, y]))
    return candidates[0] if len(candidates) == 1 else None


def read_camera(r, d, cam, tuned=False):
    r.update_scene(d, camera=cam)
    rgb = r.render()
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    # In the end view the shadow joins the puck at V=89. Isolate the black surface.
    adjust = tuned and cam == "end"
    xy = estimate(
        cv2.inRange(hsv, (0, 0, 10), (179, 94, 56 if adjust else 98)),
        cam,
        0.009 if adjust else 0.017,
        0.020,
    )
    player = estimate(
        cv2.inRange(hsv, (100, 100, 60), (126, 255, 255)), cam, 0.035, 0.035
    )
    if player is not None and player[0] > 0:
        player = None
    if tuned:
        # Keep the original left-half mask for the player. End view for puck only.
        player = g.detect(rgb)[1] if cam == "top" else None
    return xy, player, rgb


def start(m, x, y, v):
    d = mj.MjData(m)
    d.joint("puck_x").qpos[0] = x + 0.45
    d.joint("puck_y").qpos[0] = y
    d.joint("puck_x").qvel[0] = v
    return d


def one(m, r, cfg, name, params, trace, reader=read_camera):
    x, y, v, timeout = params
    d = start(m, x, y, v)
    w, fps, views = CONFIG[cfg]
    dt = m.opt.timestep
    tracker = g.Tracker()
    queue = deque()
    prev = np.zeros(2)
    target = g.HOME
    state = "defend"
    contact = cross = None
    err = []
    pe = []
    raw = lost = longest = rescued = bad = player_bad = frame = 0
    first_track = None
    pair = {m.geom("disc").id, m.geom("mallet").id}
    sweep = name in SWEEPS
    maxcmd = maxacc = 0.0
    for step in range(round(timeout / dt) + 1):
        mj.mj_forward(m, d)
        now = step * dt
        # Scoring and mechanics checks only
        puck = d.body("puck").xpos[:2].copy()
        paddle = d.body("robot_paddle").xpos[:2].copy()
        assert np.all(paddle >= g.LOW - 1e-8) and np.all(paddle <= g.HIGH + 1e-8)
        assert abs(d.body("gantry").xpos[0] - paddle[0]) < 1e-8
        assert abs(d.body("carriage").xpos[1] - paddle[1]) < 1e-8
        if contact is None and any({c.geom1, c.geom2} == pair for c in d.contact):
            contact = now
        if contact is not None and puck[0] < 0:
            cross = now
            break
        while queue and queue[0][0] <= step:
            _, stamp, measurement = queue.popleft()
            state, xy, vel = tracker.update(now, stamp, measurement)
            if state == "track" and first_track is None:
                first_track = now
            target = g.choose_target(
                state, xy, vel, g.HOME + np.round(d.sensordata[:2], 4)
            )
        if sweep:
            target = np.array([0.245, 0.150])
        if step == round(frame / (fps * dt)):
            used = player = None
            source = ""
            available = False
            fail = 0.2 <= now < 0.4 and name in ("primary_loss", "all_loss")
            for i, cam in enumerate(views):
                if cfg == "tuned60" and used is not None:
                    break
                value, blue, img = reader(r, d, cam, cfg == "tuned60")
                if cfg == "dual60" and name == "blind" and frame == 28:
                    g.save("compare-" + cam, img)
                available |= value is not None
                if fail and (i == 0 or name == "all_loss"):
                    continue
                if used is None and value is not None:
                    used = value
                    source = cam
                    rescued += int(i > 0)
                if player is None:
                    player = blue
            raw += int(available)
            if player is not None:
                pe.append(
                    float(
                        np.linalg.norm(player - d.body("player_paddle").xpos[:2]) * 1000
                    )
                )
                player_bad += int(pe[-1] > 20)
            if used is None:
                lost += 1
                longest = max(longest, lost)
            else:
                lost = 0
                err.append(float(np.linalg.norm(used - puck) * 1000))
                bad += int(err[-1] > 20)
            # 16.67ms nominal latency at all frame rates, rounded to physics ticks.
            due = round((frame / fps + 1 / 60) / dt)
            queue.append((due, now, used))
            trace.writerow(
                [
                    cfg,
                    name,
                    frame,
                    round(now, 3),
                    *g.mm(puck),
                    *g.mm(paddle),
                    *g.mm(used),
                    *g.mm(player),
                    int(fail),
                    source,
                    state,
                    round(due * dt, 3),
                    *g.mm(target),
                ]
            )
            frame += 1
        prev, acc = g.drive(d, target, prev, dt)
        maxcmd = max(maxcmd, float(np.linalg.norm(prev)))
        maxacc = max(maxacc, float(acc))
        mj.mj_step(m, d)
    assert maxcmd <= 1.000001 and maxacc <= 3.000001

    def fmt(n):
        return round(n, 4) if n is not None else ""

    if sweep:
        assert contact is None
    return [
        cfg,
        name,
        w,
        fps,
        len(views),
        frame,
        raw,
        len(err),
        bad,
        longest,
        round(longest * 1000 / fps, 2),
        fmt(np.mean(err) if err else None),
        fmt(max(err, default=None)),
        len(pe),
        player_bad,
        fmt(max(pe, default=None)),
        rescued,
        fmt(first_track),
        fmt(contact),
        fmt(cross),
        fmt(maxcmd),
        fmt(maxacc),
    ]


HEADER = "config case width fps cameras frames raw_seen used over20_mm max_gap_frames max_gap_ms mean_mm max_mm player_seen player_over20_mm player_max_mm fallback_used first_track_s contact_s cross_s max_cmd_mps max_cmd_mps2".split()
TRACE = "config case frame time_s true_x_mm true_y_mm pad_x_mm pad_y_mm rgb_x_mm rgb_y_mm player_x_mm player_y_mm injected source mode due_s target_x_mm target_y_mm".split()


def study(cfg):
    width = CONFIG[cfg][0]
    m = model_for(width)
    with (
        mj.Renderer(m, width * 9 // 16, width) as r,
        (OUT / (cfg + ".csv")).open("w", newline="") as stream,
        (OUT / (cfg + "-frames.csv")).open("w", newline="") as f,
    ):
        summary = csv.writer(stream)
        summary.writerow(HEADER)
        trace = csv.writer(f)
        trace.writerow(TRACE)
        for name, params in {**SWEEPS, **SHOTS}.items():
            row = one(m, r, cfg, name, params, trace)
            summary.writerow(row)
            stream.flush()
            print(*row, flush=True)


if __name__ == "__main__":
    print("MuJoCo", mj.__version__)
    for c in sys.argv[1:] or CONFIG:
        study(c)
