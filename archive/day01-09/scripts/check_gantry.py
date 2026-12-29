"""Day 7. Run from VS Code with Python, MuJoCo, NumPy and OpenCV."""

from pathlib import Path
import csv
import math

import cv2
import mujoco as mj
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FPS = 60
WIDTH, HEIGHT = 640, 360
HOME = np.array([0.520, 0.0])
LOW = np.array([0.035, -0.265])
HIGH = np.array([0.565, 0.265])
MAX_AGE = 0.100
MASS = np.array([1.10, 0.30])
DAMPING = np.array([0.50, 0.25])
RADIUS = 0.020
OUT = ROOT / "results" / "gantry"
IMAGES = ROOT / "docs" / "images"


def limit(vector, magnitude):
    norm = np.linalg.norm(vector)
    return vector * (magnitude / norm) if norm > magnitude else vector


def position(mask, z, radius):
    # Each material has its own top surface and perspective scale.
    scale = (0.820 - z) * 2 * math.tan(math.radians(24)) / HEIGHT
    area = math.pi * (radius / scale) ** 2
    _, _, parts, centers = cv2.connectedComponentsWithStats(mask)
    candidates = []
    for (_, _, w, h, size), (u, v) in zip(parts[1:], centers[1:]):
        if not (0.62 * area <= size <= 1.45 * area and 0.70 < w / h < 1.45):
            continue
        xy = np.array([u - (WIDTH - 1) / 2, (HEIGHT - 1) / 2 - v]) * scale
        if abs(xy[0]) < 0.60 and abs(xy[1]) < 0.30:
            candidates.append(xy)
    return candidates[0] if len(candidates) == 1 else None


def detect(rgb):
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    puck = position(cv2.inRange(hsv, (0, 0, 10), (179, 94, 98)), 0.017, RADIUS)
    blue = cv2.inRange(hsv, (100, 100, 60), (126, 255, 255))
    blue[:, WIDTH // 2 :] = 0
    player = position(blue, 0.035, 0.035)
    return puck, player


class Tracker:
    """Only delayed RGB detections and their simulation timestamps enter here."""

    def __init__(self):
        self.samples = []

    def update(self, now, stamp, xy):
        if self.samples and now - self.samples[-1][0] > MAX_AGE + 1e-9:
            self.samples.clear()
        if xy is not None:
            self.samples.append((stamp, xy))
            self.samples = self.samples[-5:]
        if len(self.samples) < 2:
            return "defend", None, None
        t0, p0 = self.samples[0]
        t1, p1 = self.samples[-1]
        velocity = (p1 - p0) / (t1 - t0)
        predicted = p1 + velocity * (now - t1)
        if xy is None and (abs(predicted[1]) >= 0.28 or abs(predicted[0]) >= 0.58):
            self.samples.clear()
            return "defend", None, None
        return ("predict" if xy is None else "track"), predicted, velocity


def choose_target(state, xy, velocity, encoder):
    if state == "defend" or velocity[0] < -0.10 or xy[0] <= 0:
        return HOME
    # Align first, then advance. In these straight tests the lane has constant y.
    target_y = xy[1]
    if velocity[0] > 0.10:
        time_left = (0.435 - xy[0]) / velocity[0]
        target_y += velocity[1] * max(0.0, time_left)
        advance = time_left < 0.16
    else:
        advance = abs(target_y - encoder[1]) < 0.006
    return np.array([max(0.08, xy[0] - 0.095) if advance else 0.52, target_y])


def drive(data, target, previous, dt):
    encoder = HOME + np.round(data.sensordata[:2], 4)
    speed = data.sensordata[2:4]
    error = np.clip(target, LOW + 0.010, HIGH - 0.010) - encoder
    desired = limit(6 * error, 1.0)
    command = previous + limit(desired - previous, 3 * dt)
    acceleration = (command - previous) / dt
    data.ctrl[:] = MASS * (acceleration + 40 * (command - speed)) + DAMPING * speed
    return command, np.linalg.norm(acceleration)


def mm(xy):
    if xy is None:
        return ["", ""]
    return [round(float(value) * 1000, 3) for value in xy]


def run_case(model, renderer, name, x, y, vx, duration, log):
    data = mj.MjData(model)
    dt = model.opt.timestep
    data.joint("puck_x").qpos[0] = x + 0.45
    data.joint("puck_y").qpos[0] = y
    data.joint("puck_x").qvel[0] = vx
    tracker = Tracker()
    pending = None
    state, target = "defend", HOME
    previous = np.zeros(2)
    frame = 0
    contact = crossed = None
    player_errors = []
    min_x = max_x = 0.520
    burst = longest = detections = blue = 0
    errors = []
    modes = []
    max_speed = max_acc = max_offset = 0.0
    pair = {model.geom("disc").id, model.geom("mallet").id}
    captures = []
    for step in range(round(duration / dt) + 1):
        mj.mj_forward(model, data)
        now = data.time
        # Ground truth below is reserved for scoring and checking mechanics.
        real = data.body("puck").xpos[:2].copy()
        paddle = data.body("robot_paddle").xpos[:2].copy()
        min_x = min(min_x, paddle[0])
        max_x = max(max_x, paddle[0])
        beam = data.body("gantry").xpos[:2]
        offset = max(
            abs(beam[0] - paddle[0]),
            abs(beam[1]),
            abs(data.body("carriage").xpos[1] - paddle[1]),
        )
        max_offset = max(max_offset, offset)
        assert np.all(paddle >= LOW - 1e-8) and np.all(paddle <= HIGH + 1e-8)
        if contact is None and any({c.geom1, c.geom2} == pair for c in data.contact):
            contact = now
        if contact is not None and real[0] < 0:
            crossed = now
            break
        if now + dt / 2 >= frame / FPS:
            renderer.update_scene(data, camera="top")
            rgb = renderer.render()
            raw, player = detect(rgb)
            if name == "blind" and frame == 22:
                camera = mj.MjvCamera()
                mj.mjv_defaultCamera(camera)
                camera.lookat[:] = [0.185, 0, 0.03]
                camera.azimuth, camera.elevation, camera.distance = 125, -31, 1.22
                renderer.update_scene(data, camera=camera)
                save("gantry-v2", renderer.render())
            if name == "start":
                save("top-v2", rgb)
            if name == "pass" and frame in (0, 20, 32):
                captures.append(rgb.copy())
            if name == "blind" and frame in (0, 28, 52):
                captures.append(rgb.copy())
            if raw is None:
                burst += 1
                longest = max(longest, burst)
            else:
                burst = 0
                detections += 1
                errors.append(np.linalg.norm(raw - real) * 1000)
            if player is not None:
                player_errors.append(
                    np.linalg.norm(player - data.body("player_paddle").xpos[:2]) * 1000
                )
                blue += 1
            # One frame of transport/processing delay. Deliberate outage for C.
            if pending is not None:
                state, xy, velocity = tracker.update(now, *pending)
                encoder = HOME + np.round(data.sensordata[:2], 4)
                target = choose_target(state, xy, velocity, encoder)
            injected = name == "outage" and 12 <= frame < 24
            pending = (now, None if injected else raw)
            if name == "blind":
                # Independent axis sweep to measure occlusion, no puck feedback.
                target = np.array([0.245, 0.15])
            if name == "outage" and state == "defend":
                np.testing.assert_allclose(target, HOME)
            if not modes or modes[-1] != state:
                modes.append(state)
            log.writerow(
                [
                    name,
                    frame,
                    round(now, 3),
                    *mm(real),
                    *mm(raw),
                    *mm(player),
                    *mm(paddle),
                    *mm(beam),
                    state,
                    int(injected),
                    *mm(target),
                ]
            )
            frame += 1
        previous, acceleration = drive(data, target, previous, dt)
        max_speed = max(max_speed, np.linalg.norm(previous))
        max_acc = max(max_acc, acceleration)
        mj.mj_step(model, data)
    if captures:
        save(name + "-v2", np.vstack(captures))
    assert max_speed <= 1.000001 and max_acc <= 3.000001 and max_offset < 1e-8
    if name in ("P1", "P2", "P3", "pass", "serve"):
        assert contact is not None and crossed is not None and contact < crossed, name
    if name == "outage":
        assert "track/predict/defend/track" in "/".join(modes)
    return [
        name,
        frame,
        detections,
        blue,
        round(max(player_errors), 2) if player_errors else "",
        round(min_x * 1000, 2),
        round(max_x * 1000, 2),
        longest,
        round(max(errors), 2) if errors else "",
        round(max_speed, 4),
        round(max_acc, 4),
        round(max_offset * 1000, 6),
        None if contact is None else round(contact, 3),
        None if crossed is None else round(crossed, 3),
        "/".join(modes),
    ]


def save(stem, rgb):
    image = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    (IMAGES / (stem + ".png")).write_bytes(cv2.imencode(".png", image)[1].tobytes())


def main():
    model = mj.MjModel.from_xml_path(str(ROOT / "models/air_hockey_v2.xml"))
    print("MuJoCo", mj.__version__)
    mass = np.array(
        [model.body(name).mass[0] for name in ("gantry", "carriage", "robot_paddle")]
    )
    np.testing.assert_allclose([sum(mass), sum(mass[1:])], MASS)
    np.testing.assert_allclose(model.dof_damping[-2:], DAMPING)
    force = MASS * 3 + DAMPING
    assert np.all(model.actuator_ctrlrange[:, 1] >= 2 * force)
    print(
        "peak N",
        force,
        "torque with margin Nm",
        force * 2 * 0.040 / (2 * math.pi * 0.85),
    )
    cases = [
        ("start", -0.45, 0, 0, 0),
        ("blind", 0.35, -0.12, 0, 1.15),
        ("outage", 0.15, 0.12, 0.50, 1.5),
        ("pass", 0.15, 0.12, 0.50, 2.5),
        ("P1", 0.30, -0.15, 0, 2.5),
        ("P2", 0.30, 0, 0, 2.5),
        ("P3", 0.30, 0.15, 0, 2.5),
        ("serve", 0.45, 0, 0, 2.5),
    ]
    OUT.mkdir(exist_ok=True, parents=True)
    IMAGES.mkdir(exist_ok=True, parents=True)
    with (
        mj.Renderer(model, HEIGHT, WIDTH) as renderer,
        (OUT / "frames.csv").open("w", newline="") as trace,
        (OUT / "summary.csv").open("w", newline="") as result,
    ):
        log = csv.writer(trace)
        summary = csv.writer(result)
        log.writerow(
            [
                "case",
                "frame",
                "time_s",
                "true_x_mm",
                "true_y_mm",
                "rgb_x_mm",
                "rgb_y_mm",
                "player_x_mm",
                "player_y_mm",
                "pad_x_mm",
                "pad_y_mm",
                "beam_x_mm",
                "beam_y_mm",
                "mode",
                "drop",
                "target_x_mm",
                "target_y_mm",
            ]
        )
        summary.writerow(
            [
                "case",
                "frames",
                "puck_seen",
                "player_seen",
                "player_error_mm",
                "min_pad_x_mm",
                "max_pad_x_mm",
                "max_miss_frames",
                "max_error_mm",
                "max_cmd_mps",
                "max_cmd_mps2",
                "joint_error_mm",
                "contact_s",
                "cross_s",
                "modes",
            ]
        )
        for case in cases:
            row = run_case(model, renderer, *case, log)
            summary.writerow(row)
            print(*row, flush=True)


if __name__ == "__main__":
    main()
