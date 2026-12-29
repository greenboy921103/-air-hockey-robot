"""One live rally on the same MuJoCo model as the return lab."""

from airhockey.config import ROBOT, PHYSICS
import numpy as np
import mujoco as mj
from airhockey.safety import court
from airhockey.decision import opponent
from time import perf_counter_ns
from airhockey.control.lab import Lab, Config
from airhockey.decision.judge import Scoreboard
from airhockey.perception.scan import Scan
from airhockey.decision.defense import Guard, RecoveryGuard
from airhockey.control.axis import axis, limit


class Rally(Lab):
    def __init__(
        self,
        mode="C",
        fixture=None,
        classic=False,
        *,
        shape="rect",
        bridge=48,
        drag=0.0,
        strategy="A",
        style="adaptive",
        level="standard",
        dt=PHYSICS["step_s"],
        source="simulation",
        shield=False,
        slope=3.0,
        length_mm=100.0,
    ):
        # Only controlled tests may give the puck a non-zero initial speed.
        x, y, vx, vy = fixture[:4] if fixture is not None else (-0.45, 0.0, 0.0, 0.0)
        z, vz = (
            fixture[4:] if fixture is not None and len(fixture) > 4 else (0.009, 0.0)
        )
        super().__init__(
            Config(
                mode,
                shape=shape,
                bridge_mm=bridge,
                drag=drag,
                shield=shield,
                slope=slope,
                length_mm=length_mm,
                dt=dt,
                paddle_damping=0.32 if classic else PHYSICS["paddle_damping"],
            ),
            x=x,
            y=y,
            vx=vx,
            vy=vy,
            z=z,
            vz=vz,
        )
        self.fixture = fixture
        self.classic = classic
        self.strategy = strategy
        self.style = style
        self.level = level
        self.source = source
        if (
            strategy not in opponent.STRATEGIES
            or style not in opponent.STYLES
            or level not in opponent.HZ
        ):
            raise ValueError("Unknown opponent")
        self.reset_guard()
        self.decision_ns = self.decision_count = 0
        self.watch_ticks = 0
        self.delay_frames = 0
        self.samples = []
        self.scan = Scan(self.m)
        self.next_obs = 0.0
        self.last_obs = -1.0
        self.pad[:] = 0.52, 0
        self.goal[:] = self.pad
        self.mouse[:] = -0.52, 0
        self.pointer = tuple(self.mouse)
        self.hcmd = [0.0, 0.0]
        self.hpos = self.d.joint("player_x").qpos
        self.hy = self.d.joint("player_y").qpos
        self.hspeed = self.d.joint("player_x").qvel
        self.hyspeed = self.d.joint("player_y").qvel
        for name in ("player_y", "robot_y"):
            self.d.joint(name).qpos[0] = 0.0
        self.contacts = set()
        self.robot_pending = False
        self.valid_returns = 0
        self.player_hits = 0
        self.robot_hits = 0
        self.rallies = 0
        self.pending_rehit = False
        self.first = fixture is None
        if self.first:
            self.board = Scoreboard()
        self.brake = [0.0, 0.0]
        self.wish = [0.0, 0.0]
        self.min_margin = [1.0, 1.0]
        self.min_brake = 1.0
        self.max_speed = self.max_acc = 0.0
        self.wall_steps = 0
        self.minor = 0
        self.trace = None
        self.detailed = False
        self.rid = self.m.geom("mallet").id
        self.hid = self.m.geom("player").id
        mj.mj_forward(self.m, self.d)
        self.events.clear()
        self.log("human_serve" if self.first else "fixture")

    def reset_guard(self):
        self.guard = Guard() if self.classic else RecoveryGuard()
        if not self.classic:
            self.guard.slow_in = {"rally": 0.51, "counter": 0.21, "adaptive": 0.36}[
                self.style
            ]
            self.guard.slow_out = {"rally": 0.34, "counter": 0.19, "adaptive": 0.27}[
                self.style
            ]
        self.samples = []
        self.outlook = "tracking"
        self.sweep = None
        self.path_time = None
        self.path_bounces = 0
        self.sample_time = None

    @property
    def human(self):
        return self.hpos[0] - 0.52, self.hy[0]

    def aim(self, x, y):
        self.pointer = (float(x), float(y))
        self.mouse[:] = court.project(
            self.c.shape, min(-0.039, max(-0.561, x)), limit(y, 0.261)
        )

    @property
    def finished(self):
        return self.state in ("HOLD", "END", "READY", "HUMAN")

    def detect(self):
        touch = set()
        for c in self.d.contact:
            if c.dist > 0:
                continue
            i, j = c.geom
            if self.disc in (i, j):
                k = j if i == self.disc else i
                if k == self.hid:
                    touch.add("human")
                if k == self.rid:
                    touch.add("robot")
                if "wall" in self._names[k]:
                    touch.add("bank")
            elif self.rid in (i, j) or self.hid in (i, j):
                names = self._names[i] + self._names[j]
                if "wall" in names or "post" in names:
                    touch.add("pad_wall")
        if "pad_wall" in touch:
            self.wall_steps += 1
        if self.state != "SHOT":
            for name in sorted(touch - self.contacts):
                self.log("recovery_" + name + "_contact")
        for name in sorted(self.contacts - touch):
            self.log(name + "_release")
        if self.state == "SHOT":
            if self.robot_pending and self.pos[0] < 0.0:
                self.valid_returns += 1
                self.pending_rehit = True
                self.robot_pending = False
                self.log("valid_return")
            for name in sorted(touch - self.contacts):
                self.log(name + "_contact")
                if name == "robot" and self.pos[0] > 0:
                    self.robot_hits += 1
                    self.robot_pending = True
                if name == "human":
                    if self.first and not self.board.serve("player"):
                        self.hold("serve_denied")
                        return
                    if self.pending_rehit and self.player_hits > 0:
                        self.rallies += 1
                        self.log("human_rehit")
                    self.pending_rehit = self.first = self.robot_pending = False
                    self.player_hits += 1
        self.contacts = touch

    def manage(self):
        self.detect()
        if self.state == "SHOT":
            if self.d.time + 1e-10 >= self.next_obs:
                self.last_obs = self.d.time
                self.next_obs += 1 / opponent.HZ[self.level]
                old_intent = self.guard.intent
                reading = self.scan.read(self.m, self.d)
                self.samples.append((self.last_obs, reading))
                lag = self.delay_frames + (2 if self.level == "relaxed" else 0)
                if len(self.samples) > lag:
                    self.sample_time, sample = self.samples.pop(0)
                else:
                    self.sample_time, sample = None, None
                if reading is None:
                    self.samples.clear()
                    self.sample_time, sample = None, None
                start = perf_counter_ns()
                self.guard.update(self.last_obs, sample, self.pad)
                opponent.choose(self)
                self.decision_ns += perf_counter_ns() - start
                self.decision_count += 1
                self.watch_ticks += int(self.guard.intent == "WATCH")
                if self.guard.intent != old_intent and not self.classic:
                    self.log("guard_" + self.guard.intent)
            self.goal[:] = court.project(self.c.shape, *self.guard.target)
        else:
            if self.state == "SETTLE":
                self.goal[:] = 0.52, 0.0
            super().manage()

    def motor(self):
        d = self.d
        dt = self.dt
        if self.state != "SHOT":
            super().motor()
        else:
            vel = d.sensordata[2:4]
            da = []
            curved = self.c.shape != "rect"
            gap2 = (
                court.stop_gap(self.c.shape, *self.pad, *vel, ROBOT["ax_mps2"], ROBOT["ay_mps2"])
                if curved
                else 1.0
            )
            self.min_brake = min(self.min_brake, gap2)
            for i, params in enumerate(
                (
                    (0.035, 0.565, ROBOT["max_x_mps"], ROBOT["ax_mps2"], 1.10, 0.5, 8),
                    (-0.265, 0.265, ROBOT["max_y_mps"], ROBOT["ay_mps2"], 0.30, 0.25, 2.5),
                )
            ):
                lo, hi, cap, acc, mass, drag, maxforce = params
                raw, u, gap = axis(
                    self.pad[i],
                    vel[i],
                    self.command[i],
                    self.goal[i],
                    lo,
                    hi,
                    cap,
                    acc,
                    dt,
                )
                if self.guard.intent == "BRAKE" or (
                    gap2 < 0.0035 and u * self.pad[i] > 0
                ):
                    u = self.command[i] + limit(-self.command[i], acc * dt)
                self.brake[i] = gap
                self.wish[i] = raw
                a = (u - self.command[i]) / dt
                da.append(a)
                self.command[i] = u
                d.ctrl[i] = limit(
                    mass * (a + 70 * (u - vel[i])) + drag * vel[i], maxforce
                )
            self.acc = np.hypot(*da)
            self.max_acc = max(self.max_acc, self.acc)
            self.max_speed = max(self.max_speed, np.hypot(*self.command))
            self.min_brake = min(self.min_brake, *self.brake)
            self.drive_blades()
        quick = not self.classic and self.state in ("SHOT", "COUNTDOWN", "STRIKE")
        mouse_tuning = (2.15, 22.0, 28.0) if quick else (1.65, 14.0, 18.0)
        hx, hy = self.human
        hand_gap = (
            court.stop_gap(
                self.c.shape,
                hx,
                hy,
                self.hspeed[0],
                self.hyspeed[0],
                mouse_tuning[1],
                mouse_tuning[1],
            )
            if self.c.shape != "rect"
            else 1.0
        )
        for i, (p, v, lo, hi) in enumerate(
            ((hx, self.hspeed[0], -0.565, -0.035), (hy, self.hyspeed[0], -0.265, 0.265))
        ):
            _, u, _ = axis(
                p,
                v,
                self.hcmd[i],
                self.mouse[i],
                lo,
                hi,
                *mouse_tuning[:2],
                dt,
                mouse_tuning[2],
            )
            if hand_gap < 0.0035 and u * p > 0:
                u = self.hcmd[i] + limit(-self.hcmd[i], mouse_tuning[1] * dt)
            a = (u - self.hcmd[i]) / dt
            self.hcmd[i] = u
            d.ctrl[3 + i] = limit(0.12 * (a + 100 * (u - v)) + 0.4 * v, 4.0)
        margins = (
            min(-0.035 - hx, court.clearance(self.c.shape, hx, hy)),
            min(self.pad[0] - 0.035, court.clearance(self.c.shape, *self.pad)),
        )
        self.min_margin = [min(u, v) for u, v in zip(self.min_margin, margins)]
        if self.trace and (self.detailed or self.tick % 5 == 0 or self.finished):
            g = self.guard
            live = self.state == "SHOT"
            self.trace.writerow(
                [
                    round(d.time, 6),
                    self.state,
                    g.intent if live else "RECOVERY",
                    self.last_obs if live else "",
                    *(g.seen if live and g.seen is not None else ("", "")),
                    *((live and g.velocity) or ("", "")),
                    g.eta if live else "",
                    g.intercept if live else "",
                    g.bounces if live else "",
                    *(g.raw if live else ("", "")),
                    *self.goal,
                    *(self.wish if live else ("", "")),
                    *self.command,
                    self.acc,
                    *self.pad,
                    *d.sensordata[2:4],
                    *(self.brake if live else ("", "")),
                    *self.pointer,
                    *self.mouse,
                    hx,
                    hy,
                    *margins,
                    *self.pos,
                    *self.vel,
                    *d.ctrl,
                    self.right_blade[0],
                    self.left_blade[0],
                    *d.actuator_force[:2],
                    d.ncon,
                    "+".join(sorted(self.contacts)),
                    self.valid_returns,
                    self.sample_time,
                    self.outlook,
                    self.path_time,
                    self.path_bounces,
                    gap2 if live else "",
                    hand_gap,
                ]
            )

    def step(self):
        if self.finished:
            return
        self.tick = round(self.d.time / self.dt)
        super().step()

    def stats(self):
        return dict(
            profile="v0.4" if self.classic else "full-1.2",
            shape=self.c.shape,
            goal_plane_m=self.c.line,
            bridge_mm=self.c.bridge_mm,
            drag=self.c.drag,
            strategy=self.strategy,
            style=self.style,
            level=self.level,
            source=self.source,
            shield=self.c.shield,
            slope=self.c.slope,
            length_mm=self.c.length_mm,
            decision_count=self.decision_count,
            decision_us=round(self.decision_ns / 1000 / max(1, self.decision_count), 3),
            watch_ticks=self.watch_ticks,
            state=self.state,
            reason=self.reason,
            duration=round(self.d.time, 4),
            human_hits=self.player_hits,
            robot_hits=self.robot_hits,
            valid_returns=self.valid_returns,
            rehits=self.rallies,
            points_player=self.board.player_score,
            points_robot=self.board.robot_score,
            human_margin_mm=round(1000 * self.min_margin[0], 5),
            robot_margin_mm=round(1000 * self.min_margin[1], 5),
            stop_margin_mm=round(1000 * self.min_brake, 5),
            wall_contact_steps=self.wall_steps,
            peak_cmd_speed=round(float(self.max_speed), 6),
            peak_cmd_acc=round(float(self.max_acc), 6),
            warnings=int(sum(self.d.warning.number)),
        )
