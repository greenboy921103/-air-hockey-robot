"""Single-puck lab. Only __init__ writes qpos / qvel. Forces and contacts move all bodies."""

from math import sin, cos, pi, hypot, sqrt
import numpy as np
import mujoco as mj
from airhockey.safety.court import RADII
from airhockey.io.model import Config, build
from airhockey.decision.judge import Scoreboard


def projection(u):
    """Half extent of a solid cylinder projected onto a unit direction."""
    u = max(-1.0, min(1.0, u))
    return 0.02 * sqrt(1 - u * u) + 0.008 * abs(u)


def permit(goal, stopped, robot_serve, no_winner, located, clear, healthy):
    return all((goal, stopped, robot_serve, no_winner, located, clear, healthy))


def clip(x, limit):
    return max(-limit, min(limit, x))


# Representative point of each equal-area outer sector.
rr = 0.02 * (2 / 3) * (1 - 1 / 27) / (1 - 1 / 9) * sin(pi / 8) / (pi / 8)
SAMPLES = [(0.0, 0.0)] + [
    (rr * cos(i * pi / 4), rr * sin(i * pi / 4)) for i in range(8)
]


class Lab:
    two_sided = (
        False  # Single-goal lab stops after a left goal. Match enables both sides.
    )

    def __init__(
        self,
        c=Config(),
        x=0.15,
        y=0.0,
        vx=0.5,
        vy=0.0,
        score=(0, 0),
        model=None,
        z=0.009,
        vz=0.0,
        pitch=0.0,
        air=True,
    ):
        self.c = c
        self.m = m = model if model is not None else build(c)
        self.d = d = mj.MjData(m)
        self.air = air
        self.bid = m.body("puck").id
        self.qi = m.joint("puck_free").qposadr[0]
        self.vi = m.joint("puck_free").dofadr[0]
        self.pos = d.qpos[self.qi : self.qi + 3]
        self.vel = d.qvel[self.vi : self.vi + 3]
        self.rot = d.xmat[self.bid].reshape(3, 3)
        self.pos[:] = x, y, z
        d.qpos[self.qi + 3 : self.qi + 7] = cos(pitch / 2), 0, sin(pitch / 2), 0
        self.vel[:] = vx, vy, vz
        # Park both mallets outside the test lane; no interception in a goal fixture.
        park_y = 0.12 if c.shape == "capsule" else 0.19
        d.joint("robot_y").qpos[0] = park_y
        d.joint("player_y").qpos[0] = park_y
        self.left_blade = d.joint("player_return").qpos
        self.left_vel = d.joint("player_return").qvel
        self.right_blade = d.joint("return").qpos
        self.hand_joints = [d.joint(name) for name in ("player_x", "player_y")]
        self.right_vel = d.joint("return").qvel
        self.pad = np.array([0.52, park_y])
        self.mouse = np.array([-0.52, park_y])
        self.goal_side = 0
        self.rescue_side = 0
        self.rescue_key = None
        self.rescues = 0
        self.board = Scoreboard(*score, rally_active=True, next_server=None)
        self.entered = 0
        self.state = "SHOT"
        self.reason = ""
        self.events = []
        self.since = 0.0
        self.stable = 0.0
        self.elapsed = 0.0
        self.goal_t = None
        self.wait_logged = False
        self.post_touch = False
        self.can_see = self.clear = self.healthy = True
        self.kind = ""
        self.max_depth = -1.0
        self.arrived = False
        self.reflux = False
        self.max_travel = 0.0
        self.air_total = 0.0
        self.goal = np.array([0.52, park_y])
        self.command = np.zeros(2)
        self.final_distance = c.rest - (0.45 + 0.02 * hypot(1, c.depth_mm / 92))
        self.btarget = 0.0
        self.waypoint = 0
        self.warning = ""
        self.acc = 0.0
        self.dt = c.dt
        self.disc = m.geom("disc").id
        self._names = [m.geom(i).name for i in range(m.ngeom)]
        self._omega = np.empty(6)
        self.contact_names = ""
        self.progress_depth = self.progress_at = 0.0
        self.started = False
        self.log("start")
        mj.mj_forward(m, d)

    @property
    def return_side(self):
        return self.rescue_side or self.goal_side

    @property
    def left_return(self):
        return self.two_sided and self.return_side == -1

    @property
    def blade(self):
        return self.left_blade if self.left_return else self.right_blade

    @property
    def blade_vel(self):
        return self.left_vel if self.left_return else self.right_vel

    @property
    def push(self):
        return float(self.blade[0])

    def log(self, event):
        self.events.append(
            (
                round(self.d.time, 6),
                event,
                self.state,
                *[round(float(x), 6) for x in self.pos],
                round(self.push, 6),
            )
        )

    def change(self, s, reason=""):
        if s in ("ALIGN", "SETTLE"):
            self.progress_depth = abs(self.pos[0])
            self.progress_at = self.d.time
        self.state = s
        self.since = self.d.time
        self.stable = 0.0
        self.reason = reason
        self.log(s + (":" + reason if reason else ""))

    def hold(self, reason):
        self.btarget = self.push
        self.goal[:] = self.pad
        self.change("HOLD", reason)

    def lift(self):
        """Nine equal-area samples. Add world-frame resultant & torque at the puck COM."""
        self.air_total = 0.0
        d = self.d
        f = d.xfrc_applied[self.bid]
        f[:] = 0.0
        if not self.air:
            return
        x, y, z = self.pos
        if abs(x) > 0.672 or z > 0.025 or z < 0:
            return
        ax, ay, az, bx, by, bz, cx, cy, cz = map(float, self.rot.flat)
        if cz <= 0:
            return
        mj.mj_objectVelocity(self.m, d, mj.mjtObj.mjOBJ_BODY, self.bid, self._omega, 0)
        wx, wy = map(float, self._omega[:2])
        vz = float(self.vel[2])
        total = tx = ty = 0.0
        radius = RADII[self.c.shape]
        for u, v in SAMPLES:
            rx = ax * u + ay * v - az * 0.008
            ry = bx * u + by * v - bz * 0.008
            h = z + cx * u + cy * v - cz * 0.008
            xp, yp = abs(x + rx), abs(y + ry)
            if (
                h >= 0.002
                or yp > 0.30
                or xp > self.c.lip
                or (xp > self.c.line and yp > 0.1)
                or (
                    radius
                    and yp > 0.1
                    and xp > 0.6 - radius
                    and yp > 0.3 - radius
                    and (xp - 0.6 + radius) ** 2 + (yp - 0.3 + radius) ** 2 > radius**2
                )
            ):
                continue
            a = max(0.0, min(1.0, (0.002 - h) * 1000))
            support = (a * a * (3 - 2 * a)) / len(SAMPLES)
            force = support * min(
                0.4905,
                max(
                    0.0, 0.24525 + 245.25 * (0.001 - h) - 3.5 * (vz + wx * ry - wy * rx)
                ),
            )
            total += force
            tx += force * ry
            ty -= force * rx
        f[:] = (-0.001 * self.vel[0], -0.001 * self.vel[1], total, tx, ty, 0.0)
        # Optional fixed dissipative zone on both bridges. The power is
        # -c*w*|v_xy|^2 <= 0. No scoring, game phase or direction input.
        # Approximate onset as the leading edge reaching 42 mm beyond the line.
        if self.c.drag and abs(y) < 0.100 and 0.005 < z < 0.013:
            w = max(
                0.0,
                min(
                    1.0,
                    (abs(x) - self.c.line - 0.022) / 0.006,
                    (self.c.lip + 0.010 - abs(x)) / 0.010,
                ),
            )
            f[:2] -= self.c.drag * w * self.vel[:2]
        self.air_total = total

    def at_post(self, side, y, half_width):
        # A soft contact across the mouth must be witnessed on this step by
        # the puck and the correct post. Never infer contact from y alone.
        if not self.two_sided or self.entered != side or abs(y) >= 0.1:
            return False
        if self.rot[2, 2] < 0.999 or abs(y) + half_width > 0.1015:
            return False
        name = ("right" if side > 0 else "left") + "_post" + ("1" if y > 0 else "-1")
        for c in self.d.contact:
            i, j = c.geom
            if (
                self.disc not in (i, j)
                or self._names[j if i == self.disc else i] != name
            ):
                continue
            if -0.001 <= c.dist <= 0 and abs(c.pos[0] - side * self.c.line) < 0.021:
                if not self.post_touch:
                    self.log("post_contact_pending")
                self.post_touch = True
                return True
        return False

    def observe_goal(self):
        """Ideal virtual aperture. Reject paths that cannot be certified. No score on refeed."""
        x, y, z = self.pos
        side = 1 if x >= 0 else -1
        dep = abs(x) - self.c.line
        self.max_depth = max(self.max_depth, dep)
        if dep >= self.c.end - self.c.line + 0.020 and not self.arrived:
            self.arrived = True
            self.log("tray")
        if self.goal_side:
            if (
                self.state in ("SETTLE", "ALIGN", "HUMAN", "END")
                and self.goal_side * x < self.c.line
                and not self.reflux
            ):
                self.reflux = True
                self.log("reflux")
            return
        if not self.board.rally_active:
            return
        rx = projection(self.rot[0, 2])
        if dep < -rx:
            self.entered = 0
            self.post_touch = False
        elif dep <= rx + 1e-12:
            # The mouth is a plane. A flat cylinder intersects it in a chord,
            # not its full diameter. For tilt bound the footprint by an enclosing
            # circle AND the projected width. Keep the full rear-edge rule above.
            radius = 0.020 + 0.008 * hypot(self.rot[0, 2], self.rot[1, 2])
            half_chord = sqrt(max(0.0, radius * radius - dep * dep))
            half_width = min(projection(self.rot[1, 2]), half_chord)
            if (
                (
                    abs(y) + half_width > 0.10000001
                    and not self.at_post(side, y, half_width)
                )
                or z + projection(self.rot[2, 2]) > 0.02600001
                or z < 0
            ):
                self.entered = 2
            elif not self.entered and side * self.vel[0] > 0:
                self.entered = side
        elif self.entered == side and side * self.vel[0] > 0:
            if self.post_touch:
                if (
                    abs(y) + projection(self.rot[1, 2]) > 0.10000001
                    or z + projection(self.rot[2, 2]) > 0.02600001
                    or z < 0
                ):
                    self.hold("uncertified_entry")
                    return
                self.log("post_cleared")
            self.goal_side = side
            self.goal_t = self.d.time
            self.board.observe_goals(in_player_goal=side < 0, in_robot_goal=side > 0)
            self.change(
                "END"
                if self.board.winner
                else "SETTLE"
                if side == 1 or self.two_sided
                else "HUMAN"
            )
        elif self.state == "SHOT":
            self.hold("uncertified_entry")

    def ok(self):
        return permit(
            self.return_side == 1 or self.left_return,
            not self.board.rally_active,
            self.board.next_server == ("player" if self.left_return else "robot"),
            self.board.winner is None,
            self.can_see,
            self.clear,
            self.healthy,
        )

    def manage(self):
        t = self.d.time
        x, y, z = self.pos
        elapsed = t - self.since
        speed = hypot(self.vel[0], self.vel[1])
        if self.state in ("SHOT", "END", "HUMAN", "HOLD", "READY"):
            return
        if not self.ok():
            self.hold("interlock")
            return
        # Depth increases toward either goal. Keep the actual targets in world coordinates.
        sign = -1 if self.left_return else 1
        x *= sign
        if self.left_return:
            target = self.mouse
            px, py = self.human
            pad_speed = hypot(self.hspeed[0], self.hyspeed[0])
        else:
            target = self.goal
            px, py = self.pad
            pad_speed = hypot(*self.d.sensordata[2:4])
        if self.state in ("SETTLE", "ALIGN"):
            if x > self.progress_depth + 0.003:
                self.progress_at = t
                self.progress_depth = x
            # A shallow descent can restart after briefly slowing. Continue
            # observing only while it is progressing, with an absolute deadline.
            progressing = (
                self.two_sided and t - self.progress_at < 1.15 and elapsed < 12
            )
            if self.reflux or (not self.rescue_side and x < self.c.line + 0.02):
                self.hold("reflux_or_edge")
                return
            # A slow lateral slide on the flat bridge can take many seconds to
            # decay. Only a certified goal with no motion toward the field may
            # enter the separate tracked recovery path.
            drift = (
                self.two_sided
                and self.goal_t is not None
                and t - self.goal_t > 2.5
                and self.c.line + 0.021 < x < self.c.lip
                and 0 <= sign * self.vel[0] < 0.003
                and speed < 0.035
                and abs(y) < 0.079
                and self.rot[2, 2] > 0.995
                and abs(z - 0.009) < 0.001
                and abs(self.vel[2]) < 0.003
            )
            if (speed < 0.015 and abs(self.vel[2]) < 0.01) or drift:
                self.stable += self.dt
            else:
                self.stable = 0.0
            if self.state == "SETTLE":
                if self.stable >= 0.12:
                    self.kind = "tray" if x >= self.c.end + 0.020 else "mid"
                    target[:] = (sign * 0.395, 0)
                    self.change("ALIGN")
                elif self.two_sided and elapsed > 2.5 and not self.wait_logged:
                    self.wait_logged = True
                    self.log("observe_slow_return")
                elif elapsed > (8.0 if self.two_sided else 2.5) and not progressing:
                    self.hold("not_settled")
            elif (
                self.stable >= 0.10
                and hypot(px - target[0], py - target[1]) < 0.001
                and pad_speed < 0.01
            ):
                if abs(y) > 0.081 or x > self.c.rest or self.rot[2, 2] < 0.93:
                    self.hold("unsafe_pose")
                else:
                    if drift and speed >= 0.015:
                        self.log("tracked_bridge_drift")
                    self.started = True
                    self.change("PUSH")
            elif elapsed > (4.0 if self.two_sided else 1.6) and not progressing:
                self.hold("align_timeout")
        elif self.state == "PUSH":
            self.btarget = min(self.final_distance, self.btarget + self.dt * 0.14)
            if abs(y) > 0.10 or z > 0.023 or self.rot[2, 2] < 0.85:
                self.hold("out_of_lane")
            elif self.btarget - self.push > 0.006:
                self.hold("blocked")
            elif self.btarget >= self.final_distance and elapsed > 0:
                self.stable += self.dt
                if self.stable >= 0.50:
                    if hypot(x - 0.45, y) > 0.005:
                        self.hold("off_center")
                    else:
                        self.change("RETRACT")
            elif elapsed > 6:
                self.hold("push_timeout")
        elif self.state == "RETRACT":
            self.btarget = max(0.0, self.btarget - self.dt * 0.25)
            if (
                self.btarget == 0
                and abs(self.push) < 0.001
                and abs(self.blade_vel[0]) < 0.005
            ):
                self.change("BYPASS")
            elif elapsed > 2.3:
                self.hold("retract_timeout")
        elif self.state == "BYPASS":
            stages = [(0.375, 0), (0.375, 0.085), (0.52, 0.085), (0.52, 0)]
            gx, gy = stages[self.waypoint]
            target[:] = sign * gx, gy
            if hypot(px - target[0], py - target[1]) < 0.001 and pad_speed < 0.01:
                self.waypoint += 1
                if self.waypoint == 4:
                    self.change("CHECK")
            elif elapsed > 4:
                self.hold("bypass_timeout")
        elif self.state == "CHECK":
            if (
                hypot(x - 0.45, y) <= 0.005
                and speed <= 0.010
                and abs(self.push) <= 0.001
                and hypot(px - sign * 0.52, py) <= 0.002
                and abs(self.vel[2]) < 0.01
                and self.rot[2, 2] > 0.98
                and abs(z - 0.009) < 0.001
            ):
                self.stable += self.dt
                if self.stable >= 0.100:
                    self.change("READY")
            else:
                self.stable = 0.0
            if elapsed > 0.5 and self.state == "CHECK":
                self.hold("not_ready")

    def motor(self):
        d = self.d
        # Position servo for fixture waypoints only. This is not a rally AI.
        err = self.goal - self.pad
        v = err * 13.0
        v *= min(1.0, 0.57 / max(1e-9, hypot(*v)))
        dv = v - self.command
        dv *= min(1.0, 2.8 * self.dt / max(1e-9, hypot(*dv)))
        self.command += dv
        self.acc = hypot(*dv) / self.dt
        vel = d.sensordata[2:4]
        d.ctrl[:2] = [1.10, 0.30] * (dv / self.dt + 65 * (self.command - vel)) + [
            0.50,
            0.25,
        ] * vel
        self.drive_blades()
        for i, joint in enumerate(self.hand_joints):
            d.ctrl[3 + i] = clip(
                140 * (self.mouse[i] - joint.qpos[0] + (0.52 if not i else 0))
                - 7 * joint.qvel[0],
                4,
            )

    def drive_blades(self):
        left = self.left_return
        for index, pos, vel, active in (
            (2, self.right_blade, self.right_vel, not left),
            (5, self.left_blade, self.left_vel, left),
        ):
            target = self.btarget if active else 0.0
            self.d.ctrl[index] = clip(2000 * (target - pos[0]) - 24 * vel[0], 2)

    def step(self):
        d = self.d
        mj.mj_step1(self.m, d)
        self.pad[:] = d.sensordata[:2]
        self.pad[0] += 0.52
        if self.state != "HOLD":
            self.observe_goal()
        self.manage()
        if self.two_sided and self.state == "HOLD":
            d.ctrl[:] = 0
            return
        self.lift()
        self.motor()
        self.max_travel = max(self.max_travel, self.push)
        mj.mj_step2(self.m, d)
        if d.time <= self.elapsed or not np.all(np.isfinite(d.qpos)):
            raise RuntimeError("integration failed")
        self.elapsed = d.time

    def run(self, timeout=14.0, sample=None):
        while self.d.time < timeout:
            self.step()
            if sample is not None:
                sample(self)
            if self.state in ("READY", "HOLD", "END"):
                break
            if self.state == "HUMAN" and self.d.time - self.since >= 1.75:
                break
            if self.state == "SHOT" and self.d.time > 5:
                break
        if self.state not in ("READY", "HOLD", "END", "HUMAN"):
            self.hold("timeout")
        return self.state
