"""Reconcile delayed sensor records at a held tick. No call here moves the puck."""

from dataclasses import dataclass
from math import isfinite
from airhockey.safety.rules import safe_axes
from airhockey.safety.court import clearance
from airhockey.control.lab import projection


@dataclass(frozen=True)
class Evidence:
    rally: int
    # The detector supplies only fully certified crossing timestamps and side.
    goal_t: float | None = None
    goal_end: int = 0
    exit_t: float | None = None
    captured: bool = False
    false_alarm: bool = False
    exhausted: bool = False


def reconcile(a, e):
    b = a.board
    pending = (
        a.state == "SHOT"
        and a.fsm.state == 11
        and a.monitor.escape is not None
        and b.rally_active
    )
    if (
        a.emergency
        or not safe_axes(a)
        or not a.can_see
        or not a.scan.enabled
        or (
            not pending
            and (
                a.state != "HOLD"
                or a.reason
                not in ("goal_conflict", "uncertified_entry", "exit_uncertain")
            )
        )
        or e.rally != a.rally_number
        or b.winner
        or a.goal_t is not None
        or a.signal_override is not None
        and all(a.signal_override)
        or a.fsm.state not in (10, 11)
    ):
        return False
    if (e.goal_t is None and e.goal_end != 0) or any(
        v is not None and (not isfinite(v) or not a.rally_start <= v <= a.d.time)
        for v in (e.goal_t, e.exit_t, a.monitor.escape)
    ):
        return False
    if e.exhausted and (e.captured or e.goal_t is not None or e.exit_t is not None):
        return False
    g = e.goal_t
    ex = a.monitor.escape
    if e.exit_t is not None:
        ex = e.exit_t if ex is None else min(ex, e.exit_t)
    if e.false_alarm and (e.exhausted or e.captured or ex is not None or g is not None):
        return False
    if g is not None and ex == g:
        return False
    if g is not None and (ex is None or g < ex):
        if e.goal_end not in (-1, 1) or e.exhausted:
            return False
        # Exit detection may have frozen the ledger. Restore eligibility once.
        if not b.rally_active:
            if a.reason != "exit_uncertain" or not b.serve(b.next_server):
                return False
        b.observe_goals(in_player_goal=e.goal_end < 0, in_robot_goal=e.goal_end > 0)
        a.goal_side = e.goal_end
        a.goal_t = g
        a.record_signal("reviewed", g, e.goal_end < 0, e.goal_end > 0)
        if a.fsm.state == 11:
            a.transition("prior_win" if b.winner else "prior_goal")
        a.monitor.escape = None
        a.suspended = None
        a.log("review_certified_goal")
        a.change("END" if b.winner else "SETTLE")
        return True
    if e.false_alarm and b.rally_active:
        x, y, z = a.pos
        if clearance(a.c.shape, abs(x), y, 0.020) < 0 or not 0.001 < z < 0.026:
            return False
        a.suspended = None
        a.entered = 0
        a.post_touch = False
        a.reset_guard()
        a.next_obs = a.d.time
        a.change("SHOT")
        a.transition("resume")
        a.log("review_false_alarm")
        return True
    if e.captured and ex is not None:
        server = a.monitor.side or a.monitor.last_server
        action = "capture"
    elif e.exhausted and ex is None and g is None:
        server = a.monitor.last_server
        action = "inconclusive"
    else:
        return False
    if server not in ("player", "robot"):
        return False
    if b.rally_active:
        b.restart_stalled_rally(server)
    else:
        b.next_server = server
    a.transition(action)
    # Entitlement alone never certifies placement or enables a pusher.
    if pending:
        # Capture proof resolves the point, not the placement. Stop until rechecked.
        a.monitor.escape = None
        a.monitor.interruptions += 1
        a.monitor.status = "placement_required"
        a.suspended = (a.state, a.since, a.stable, a.btarget, a.goal.copy())
        a.change("HOLD", "placement_required")
        a.d.ctrl[:] = 0
    a.reason = "placement_required"
    a.log("review_placement_" + server)
    return True


def recheck(a):
    if a.reason != "goal_conflict":
        return False
    x, y, z = a.pos
    s = 1 if x >= 0 else -1
    if (
        a.entered == s
        and s * a.vel[0] > 0
        and abs(x) - projection(a.rot[0, 2]) > a.c.line + 1e-12
        and abs(y) + projection(a.rot[1, 2]) <= 0.1
        and 0 <= z
        and z + projection(a.rot[2, 2]) <= 0.026
    ):
        return reconcile(a, Evidence(a.rally_number, a.d.time, s))
    return reconcile(a, Evidence(a.rally_number, false_alarm=True))
