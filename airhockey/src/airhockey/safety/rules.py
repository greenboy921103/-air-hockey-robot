"""Interlocks and supervised transitions."""
from math import isfinite
from airhockey.safety.court import clearance
from airhockey.decision.fsm import Referee
from airhockey.config import SETTINGS

def finite_feedback(a):
    """Reject nonfinite generalized positions and velocities before stepping."""
    return all(map(isfinite, a.d.qpos)) and all(map(isfinite, a.d.qvel))


def safe_axes(a):
    if not finite_feedback(a):
        return False
    if not (a.axis_ok and a.protection_ok and a.healthy and a.clear) or any(
        a.d.warning.number
    ):
        return False
    for s, n in ((1, "robot"), (-1, "player")):
        x = 0.52 + s * a.d.joint(n + "_x").qpos[0]
        y = a.d.joint(n + "_y").qpos[0]
        if not (
            isfinite(x)
            and isfinite(y)
            and x >= 0.035
            and clearance(a.c.shape, x, y) >= 0
        ):
            return False
    return True


class Supervision:
    def init_supervision(self, rematch=False):
        self.fsm = Referee(8 if rematch else 0)
        self.transitions = []
        self.emergency = False
        self.protection_ok = self.axis_ok = True
        self.emergencies = 0
        self.rally_number = 0
        self.rally_start = self.d.time
        self.last_watch = 0
        self.retry_used = False
        self.raw_signals = []
        self.contact_since = None
        self.transition("new")
        if self.first:
            self.transition("human_ready")
        else:
            self.fsm.state = 4

    def transition(self, event):
        prev = self.fsm.state
        code = self.fsm.apply(event)
        if code:
            if self.fsm.state != 6:
                self.contact_since = None
            elif code == "T10":
                self.contact_since = self.d.time
            b = self.board
            self.transitions.append(
                (
                    round(self.d.time, 6),
                    self.rally_number,
                    code,
                    prev,
                    event,
                    self.fsm.state,
                    b.player_score,
                    b.robot_score,
                    b.next_server,
                    self.monitor.manual,
                )
            )
        return code

    def emergency_stop(self):
        self.transition("stop")
        if not self.emergency:
            self.emergencies += 1
            self.emergency = True
            self.log("safety_lock")
        self.d.ctrl[:] = 0
        self.command[:] = 0
        self.hcmd[:] = 0.0, 0.0
        self.goal[:] = self.pad
        if all(map(isfinite, self.human)):
            self.aim(*self.human)

    def release_stop(self):
        if not self.emergency or not safe_axes(self):
            return False
        self.emergency = False
        self.transition("release")
        self.log("safety_released_paused")
        return True

    def resume_checked(self):
        if (
            self.emergency
            or self.fsm.state != 10
            or self.finished
            or not safe_axes(self)
        ):
            return False
        if self.state == "SHOT" and self.board.rally_active:
            self.reset_guard()
            self.next_obs = self.d.time
            self.transition("resume")
        else:
            self.transition("prepare")
            if self.first:
                self.transition("human_ready")
            if self.state in ("STRIKE", "COUNTDOWN"):
                self.transition("robot_ready")
        self.log("safety_resume")
        return True

    def review_contact(self):
        """D16 T15. Review only a single uninterrupted contact. Never force a stroke."""
        if self.fsm.state != 6 or self.contact_since is None:
            return
        if "robot" not in self.contacts:
            self.contact_since = None
        elif (
            self.state == "SHOT"
            and self.board.rally_active
            and not self.emergency
            and self.d.time - self.contact_since >= SETTINGS["review"]["continuous_contact_s"] - 1e-10
        ):
            # Provisional observation window from D16. Preserve pending return and retry.
            self.transition("wait")
            self.log("contact_review_wait")

    def record_change(self, ev):
        # Translation to milestones happens after the authoritative board update.
        state = self.fsm.state
        if ev == "player_serve_contact" or ev == "robot_serve_contact":
            self.rally_number += 1
            self.rally_start = self.d.time
            self.transition("serve")
            self.retry_used = False
        elif ev == "player_ready":
            self.transition("human_ready")
        elif ev == "COUNTDOWN":
            self.transition("robot_ready")
        elif ev == "robot_contact" and self.state == "SHOT":
            if state == 4:
                self.transition("attack")
            self.transition("hit")
        elif ev in ("valid_return", "serve_crossed"):
            self.transition("cross")
        elif ev in ("SETTLE", "END"):
            self.transition("win" if ev == "END" else "goal")
        elif ev.startswith("guard_"):
            mode = ev[6:]
            active = mode in (
                "BLOCK",
                "WIND",
                "SWING",
                "DETOUR",
                "SWEEP",
                "NUDGE",
                "CHASE",
                "ALIGN_HIT",
            )
            if mode == "BRAKE":
                self.transition("lost")
            elif mode not in ("ACQUIRE", "WAIT"):
                if state == 7:
                    self.transition("reacquire" if active else "track")
                elif state == 6 and active and "robot" not in self.contacts:
                    self.transition("follow" if mode == "CHASE" else "reverse")
                elif state == 4 and active:
                    self.transition("attack")
                elif state == 5 and mode in ("HOME", "WATCH"):
                    self.transition("miss")
        elif ev.startswith("exit_"):
            self.transition("exit")
        elif ev == "natural_return":
            self.transition("return")
            self.reset_guard()
            self.next_obs = self.d.time
        elif ev.startswith("stop_"):
            if ev.startswith("stop_stalled"):
                self.transition("stall")
            elif state == 11:
                self.transition("fail")
            elif state in (1, 2, 3):
                self.transition("fault")
            else:
                self.transition("conflict")
        elif ev.startswith("confirmed_resume"):
            self.transition("resume" if self.board.rally_active else "prepare")
        elif ev.startswith("manual_reposition"):
            self.transition("prepare")
            self.transition("human_ready" if self.first else "robot_ready")

    def log(self, ev):
        super().log(ev)
        if hasattr(self, "fsm"):
            self.record_change(ev)

    def step(self):
        if self.emergency:
            return
        if not self.axis_ok or not self.protection_ok or not finite_feedback(self):
            self.emergency_stop()
            return
        super().step()
        if self.fsm.state == 6:
            self.review_contact()
        if not self.finished:
            # Joint coordinates are actual post-step data, not a clipped target.
            for s, n in ((1, "robot"), (-1, "player")):
                x = 0.52 + s * self.d.joint(n + "_x").qpos[0]
                y = self.d.joint(n + "_y").qpos[0]
                if (
                    not isfinite(x + y)
                    or x < 0.035
                    or clearance(self.c.shape, x, y) < 0
                ):
                    self.emergency_stop()
                    return
