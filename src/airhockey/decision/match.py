"""Live play only. The single-goal Rally fixture still terminates at READY."""

from math import hypot
import mujoco as mj
from airhockey.control.rally import Rally
from airhockey.safety.recovery import Supervisor
from airhockey.safety.rules import Supervision


class Match(Supervision, Rally):
    two_sided = True
    delay = 1.0

    def __init__(
        self,
        mode="C",
        fixture=None,
        classic=False,
        rematch=False,
        auto_edge=None,
        **kwargs,
    ):
        super().__init__(mode, fixture, classic, **kwargs)
        # Preserve baseline forced-pose experiments unless they opt into the new rule.
        self.auto_edge = fixture is None if auto_edge is None else bool(auto_edge)
        self.auto_edge_count = 0
        self.robot_serves = 0
        self.player_serves = 0
        self.in_service = False
        self.serve_crossings = 0
        self.last_score = None
        self.monitor = Supervisor()
        self.signal_override = None
        self.init_supervision(rematch)
        self.suspended = None
        self.manual_countdown = False

    def record_signal(self, kind, event_time, player_end, robot_end):
        """Record a decision about a goal. Do not modify the score or state."""
        self.raw_signals.append((
            event_time, self.rally_number, player_end, robot_end,
            self.board.player_score, self.board.robot_score,
            self.monitor.last_server, kind, self.d.time,
        ))

    def goal_signals(self, player_end, robot_end):
        """Fail closed on simultaneous beams. One beam still needs aperture proof."""
        if self.state != "SHOT" or not self.board.rally_active or self.board.winner:
            return False
        if player_end and robot_end:
            self.record_signal("conflict", self.d.time, player_end, robot_end)
            self.log("both_goal_signals")
            self.hold("goal_conflict")
            return False
        return bool(player_end or robot_end)

    def observe_goal(self):
        if self.signal_override is not None and all(self.signal_override):
            self.goal_signals(*self.signal_override)
            return
        if (
            self.state == "SHOT"
            and self.board.rally_active
            and self.monitor.escaped(self)
        ):
            return
        previous = self.goal_t
        super().observe_goal()
        if previous is None and self.goal_t is not None:
            self.record_signal("certified", self.goal_t, self.goal_side < 0, self.goal_side > 0)

    def hold(self, reason):
        if self.state in ("HOLD", "END"):
            return
        self.suspended = (
            self.state,
            self.since,
            self.stable,
            self.btarget,
            self.goal.copy(),
        )
        self.monitor.interruptions += 1
        self.monitor.status = reason
        self.log("stop_" + reason)
        super().hold(reason)

    def manual_restart(self):
        """Operator intervention only. Preserve model, data object, clock, ledger and logs."""
        b = self.board
        if self.emergency:
            return False
        if (
            self.state != "HOLD"
            or self.reason != "escaped"
            or self.monitor.escape is None
            or b.rally_active
            or b.winner
            or b.next_server not in ("robot", "player")
            or self.goal_side
            or self.goal_t is not None
            or not (self.healthy and self.clear and self.can_see and self.scan.enabled)
            or any(self.d.warning.number)
            or max(abs(self.left_blade[0]), abs(self.right_blade[0])) > 0.001
        ):
            return False
        robot = b.next_server == "robot"
        self.log("manual_before_" + b.next_server)
        t = self.d.time
        mj.mj_resetData(self.m, self.d)
        self.d.time = t
        self.pos[:] = (0.45 if robot else -0.45), 0, 0.009
        self.d.qpos[self.qi + 3 : self.qi + 7] = 1, 0, 0, 0
        mj.mj_forward(self.m, self.d)
        self.pad[:] = 0.52, 0
        self.aim(-0.52, 0)
        self.command[:] = 0
        self.hcmd[:] = 0.0, 0.0
        self.btarget = 0.0
        self.contacts.clear()
        self.suspended = None
        self.monitor.manual += 1
        self.new_rally(player=not robot)
        if robot:
            self.manual_countdown = True
            self.change("COUNTDOWN")
        self.log("manual_reposition_" + b.next_server)
        return True

    def retry(self):
        # Never retry a stalled motor, ambiguous goal, or unlocated puck by pressing a key.
        if self.emergency:
            return False
        if self.state != "HOLD" or self.suspended is None or self.board.winner:
            return False
        if self.reason == "stalled_goal" and self.auto_edge:
            from airhockey.safety.rescue import begin

            return begin(self, trial=True)
        if self.reason in ("placement_required", "reflux_or_edge"):
            from airhockey.safety.rescue import begin

            return begin(self)
        if self.reason == "goal_conflict":
            from airhockey.safety.incident import recheck

            return recheck(self)
        stage, since, stable, btarget, goal = self.suspended
        if self.reason in ("not_settled", "align_timeout"):
            if (
                stage not in ("SETTLE", "ALIGN")
                or not self.ok()
                or self.monitor.inspect(self, stage)
                or self.goal_t is None
                or self.reflux
                or self.goal_side * self.pos[0] <= self.c.line + 0.02
                or self.started
                or abs(btarget) > 0.001
            ):
                return False
            since = self.d.time
            self.log("retry_observation_only")
        elif self.reason == "unseen":
            if self.scan.read(self.m, self.d) is None:
                return False
            self.monitor.unseen = None
            self.next_obs = self.d.time
        elif self.reason in (
            "interlock",
            "lane_occupied",
            "zone_lost",
            "serve_interlock",
            "serve_unseen",
        ):
            if stage not in (
                "SETTLE",
                "ALIGN",
                "PUSH",
                "RETRACT",
                "BYPASS",
                "CHECK",
                "COUNTDOWN",
            ):
                return False
            if (
                not (self.ok() or self.manual_countdown and self.serve_safe())
                or self.monitor.inspect(self, stage)
                or abs(btarget - self.push) > 0.006
            ):
                return False
            if stage == "COUNTDOWN" and (
                not self.serve_safe() or self.scan.read(self.m, self.d) is None
            ):
                return False
        else:
            return False
        self.state = stage
        self.since = self.d.time if stage == "COUNTDOWN" else since
        self.stable = 0.0 if stage in ("ALIGN", "SETTLE", "CHECK") else stable
        self.btarget = btarget
        self.goal[:] = goal
        self.reason = ""
        self.monitor.resumes += 1
        self.log("confirmed_resume_" + stage)
        self.suspended = None
        return True

    def new_rally(self, player=False):
        # Clear per-goal and tracking state, never the physical puck, motors or score.
        if self.rescue_side:
            self.log("recovery_complete")
        self.rescue_side = 0
        self.rescue_key = None
        self.monitor.reset()
        self.manual_countdown = False
        self.entered = self.goal_side = 0
        self.goal_t = None
        self.wait_logged = False
        self.post_touch = False
        self.waypoint = 0
        self.started = self.arrived = self.reflux = False
        self.kind = ""
        self.max_depth = -1.0
        self.reset_guard()
        self.next_obs = self.d.time
        self.last_obs = -1.0
        self.robot_pending = self.pending_rehit = False
        self.first = player
        self.goal[:] = 0.52, 0.0
        self.change("SHOT")

    def detect(self):
        if self.in_service and self.state == "SHOT":
            self.robot_pending = False
            if self.pos[0] < 0:
                self.serve_crossings += 1
                self.log("serve_crossed")
                self.in_service = False
        waiting = self.first
        super().detect()
        if waiting and not self.first and self.board.rally_active:
            self.monitor.last_server = "player"
            self.player_serves += 1
            self.log("player_serve_contact")
        if self.in_service:
            self.robot_pending = False

    def serve_safe(self):
        manual_ok = (
            self.manual_countdown
            and self.state in ("COUNTDOWN", "STRIKE", "HOLD", "REARM")
            and not self.goal_side
            and self.board.next_server == "robot"
            and not self.board.rally_active
            and not self.board.winner
            and self.clear
            and self.healthy
            and self.can_see
        )
        return (
            (manual_ok or self.ok())
            and self.scan.enabled
            and max(abs(self.left_blade[0]), abs(self.right_blade[0])) < 0.001
            and max(abs(self.left_vel[0]), abs(self.right_vel[0])) < 0.005
            and abs(self.btarget) < 1e-8
            and self.rot[2, 2] > 0.98
            and abs(self.pos[2] - 0.009) < 0.001
        )

    def manage(self):
        if self.state == "HOLD":
            return
        if self.state in (
            "SETTLE",
            "ALIGN",
            "PUSH",
            "RETRACT",
            "BYPASS",
            "CHECK",
            "COUNTDOWN",
            "STRIKE",
            "REARM",
        ):
            if self.rescue_side:
                from airhockey.safety.rescue import permitted, mouth

                if not permitted(self) or (
                    self.state in ("ALIGN", "SETTLE")
                    and not mouth(self, self.rescue_side)
                ):
                    self.hold("rescue_denied")
                    return
            fault = self.monitor.inspect(self, self.state)
            if fault:
                self.hold(fault)
                return
        if self.state == "SHOT" and self.monitor.escape is not None:
            self.guard.intent = "BRAKE"
            self.next_obs = self.d.time
            self.goal[:] = self.pad
            return
        old = self.state
        if self.manual_countdown or self.state == "REARM":
            # The pusher is locked. This countdown has no preceding goal.
            self.detect()
        else:
            super().manage()
        if self.state == "SHOT":
            self.monitor.watch(self)
        if self.state == "PUSH" and old == "ALIGN":
            fault = self.monitor.allow_push(self)
            if fault:
                self.started = False
                self.hold(fault)
                self.suspended = None
                return
            self.log("return_from_" + self.kind)
        if self.state in ("SETTLE", "HUMAN", "END"):
            self.robot_pending = self.pending_rehit = False
            self.in_service = False
        if self.state == "READY":
            if not self.serve_safe():
                self.hold("serve_interlock")
                return
            if self.left_return:
                if (
                    "human" in self.contacts
                    or hypot(self.hspeed[0], self.hyspeed[0]) > 0.01
                ):
                    self.hold("player_unstable")
                    return
                # Same input path as the opening serve. Board stays inactive until impact.
                self.new_rally(player=True)
                self.aim(*self.human)
                self.log("player_ready")
            else:
                self.change("COUNTDOWN")
        elif self.state in ("COUNTDOWN", "STRIKE"):
            if self.left_return or not self.serve_safe():
                self.hold("serve_interlock")
                return
            if self.state == "COUNTDOWN":
                if (
                    hypot(self.pos[0] - 0.45, self.pos[1]) > 0.005
                    or hypot(*self.vel[:2]) > 0.01
                    or abs(self.vel[2]) > 0.01
                    or hypot(self.pad[0] - 0.52, self.pad[1]) > 0.002
                    or hypot(*self.d.sensordata[2:4]) > 0.01
                    or "robot" in self.contacts
                ):
                    self.hold("serve_unstable")
                elif self.d.time - self.since >= self.delay:
                    observed = self.scan.read(self.m, self.d)
                    if (
                        observed is None
                        or hypot(observed[0] - 0.45, observed[1]) > 0.007
                    ):
                        self.hold("serve_unseen")
                        return
                    self.goal[:] = 0.405, 0.0
                    self.change("STRIKE")
            elif "robot" in self.contacts:
                if not self.board.serve("robot"):
                    self.hold("serve_denied")
                    return
                self.log("robot_serve_contact")
                self.monitor.last_server = "robot"
                self.robot_serves += 1
                self.in_service = True
                self.new_rally()
            elif self.d.time - self.since > 0.65:
                if (
                    not self.retry_used
                    and hypot(self.pos[0] - 0.45, self.pos[1]) < 0.002
                    and hypot(*self.vel[:2]) < 0.01
                ):
                    self.retry_used = True
                    self.transition("retry")
                    self.goal[:] = 0.52, 0
                    self.change("REARM")
                else:
                    self.hold("serve_missed")
            elif hypot(self.pos[0] - 0.45, self.pos[1]) > 0.008:
                self.transition("shift")
                self.hold("serve_unstable")
        elif self.state == "REARM":
            if not self.serve_safe() or self.d.time - self.since > 2:
                self.hold("serve_interlock")
            elif (
                hypot(self.pad[0] - 0.52, self.pad[1]) < 0.002
                and hypot(*self.d.sensordata[2:4]) < 0.01
            ):
                self.change("COUNTDOWN")
        score = self.board.player_score, self.board.robot_score
        if score != self.last_score:
            self.last_score = score
            self.log(f"score_{score[0]}_{score[1]}")

    def stats(self):
        return dict(
            **super().stats(),
            unassisted_finish=bool(
                self.board.winner
                and self.fixture is None
                and self.source == "interactive"
                and not self.monitor.manual
                and not self.monitor.interruptions
                and not self.emergencies
            ),
            auto_edge=self.auto_edge,
            auto_edge_count=self.auto_edge_count,
            physical_rescues=self.rescues,
            hold_count=self.monitor.interruptions,
            emergency_count=self.emergencies,
            safety_locked=self.emergency,
            rally_number=self.rally_number,
            last_stop=self.monitor.status,
            confirmed_resumes=self.monitor.resumes,
            manual_repositions=self.monitor.manual,
            last_server=self.monitor.last_server,
            robot_serves=self.robot_serves,
            player_serves=self.player_serves,
            serve_crossings=self.serve_crossings,
            winner=self.board.winner,
            next_server=self.board.next_server,
            active=self.board.rally_active,
        )
