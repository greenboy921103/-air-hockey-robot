"""One physical return for one stopped rally. A recovery side is never a goal."""

from math import hypot, isfinite
from airhockey.safety.rules import safe_axes


def ready(a):
    return (
        not a.emergency
        and safe_axes(a)
        and a.can_see
        and a.scan.enabled
        and (a.signal_override is None or not any(a.signal_override))
        and not a.board.winner
        and not a.board.rally_active
        and a.monitor.escape is None
        and not a.started
        and all(isfinite(v) for v in (*a.pos, *a.vel, *a.d.qvel))
        and abs(a.btarget) < 1e-8
        and max(abs(a.left_blade[0]), abs(a.right_blade[0])) < 0.001
        and max(abs(a.left_vel[0]), abs(a.right_vel[0])) < 0.005
        and a.rot[2, 2] > 0.998
        and abs(a.pos[2] - 0.009) < 0.0008
        and hypot(*a.vel) < 0.0005
    )


def mouth(a, side):
    x, y, z = a.pos
    return (
        side in (-1, 1)
        and a.c.line - 0.019 <= side * x <= a.c.line + 0.020
        and abs(y) <= 0.0795
        and a.rot[2, 2] > 0.998
        and abs(z - 0.009) < 0.0008
        and hypot(*a.vel) < 0.0005
    )


def begin(a, *, trial=False, automatic=False):
    if automatic and (not a.auto_edge or a.state != "SHOT"):
        return False
    reason = "stalled_goal" if automatic else a.reason
    if (not automatic and a.state != "HOLD") or a.rescue_side or not ready(a):
        return False
    if a.board.next_server not in ("robot", "player"):
        return False
    side = 1 if a.board.next_server == "robot" else -1
    # A valid decision plus physical placement is required. Never infer
    # a score or a settled pose from elapsed wall time.
    if reason == "placement_required" and not a.goal_side and a.goal_t is None:
        if (
            hypot(a.pos[0] - side * 0.45, a.pos[1]) < 0.003
            and hypot(a.human[0] + 0.52, a.human[1]) < 0.003
            and hypot(a.pad[0] - 0.52, a.pad[1]) < 0.003
            and hypot(*a.d.sensordata[2:4]) < 0.01
            and hypot(a.hspeed[0], a.hyspeed[0]) < 0.01
        ):
            a.new_rally(player=side < 0)
            if side > 0:
                a.manual_countdown = True
                a.change("COUNTDOWN")
            else:
                a.aim(*a.human)
                a.log("player_ready")
            a.suspended = None
            a.log("placement_verified")
            return True
    if not mouth(a, side):
        return False
    if reason == "reflux_or_edge":
        if a.goal_side != side or a.goal_t is None or a.reflux:
            return False
    elif reason in ("stalled_goal", "placement_required"):
        if (
            not (trial or automatic)
            or a.goal_side
            or a.goal_t is not None
            or a.entered == 2
        ):
            return False
    else:
        return False
    # Reject contact on the path to the keeper's receiving position.
    px, py = a.human if side < 0 else a.pad
    if (
        side * px > a.pos[0] * side - 0.056
        or hypot(*a.d.sensordata[2:4]) > 0.012
        or hypot(a.hspeed[0], a.hyspeed[0]) > 0.012
    ):
        return False
    if automatic:
        a.transition("stall")
        a.goal[:] = a.pad
        a.aim(*a.human)
    a.rescue_side = side
    a.rescue_key = (
        a.rally_number,
        a.board.player_score,
        a.board.robot_score,
        a.board.next_server,
    )
    a.suspended = None
    a.btarget = 0
    a.waypoint = 0
    a.rescues += 1
    a.transition("prepare")
    a.log("edge_recovery_start" if a.goal_side else "no_point_recovery_start")
    a.change("SETTLE")
    return True


def permitted(a):
    b = a.board
    return (
        not a.emergency
        and not b.rally_active
        and not b.winner
        and a.rescue_side in (-1, 1)
        and not a.reflux
        and safe_axes(a)
        and (not a.signal_override or not any(a.signal_override))
        and a.rescue_key
        == (a.rally_number, b.player_score, b.robot_score, b.next_server)
        and b.next_server == ("robot" if a.rescue_side > 0 else "player")
        and (
            (a.goal_side == a.rescue_side and a.goal_t is not None)
            or (not a.goal_side and a.goal_t is None)
        )
    )
