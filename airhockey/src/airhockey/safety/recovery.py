"""Match supervision. Uses ideal zone sensors, not the guard's observations."""

from math import hypot, isfinite, dist
from airhockey.control.lab import projection
from airhockey.safety.court import clearance

REASONS = {
    "rescue_denied": "복구 조건 변경 · 구동 중단",
    "placement_required": "서브권 보존 · 실제 배치 미확인",
    "goal_conflict": "양쪽 골문 신호 충돌",
    "align_timeout": "회수 정렬 시간 초과",
    "unsafe_pose": "퍽 자세 확인 필요",
    "off_center": "서브 위치 이탈",
    "out_of_lane": "회수 통로 이탈",
    "stalled_goal": "골라인에 걸림 · 미득점",
    "stalled_corner": "구석 정체 · 미득점",
    "stalled_field": "접근 불가 · 미득점",
    "exit_uncertain": "경기장 복귀 미확인",
    "escaped": "퍽 이탈 · 미득점",
    "unseen": "관측 중단",
    "uncertified_entry": "통과 판정 불명",
    "interlock": "회수 허가 조건 미충족",
    "lane_occupied": "밀대 통로 간섭",
    "zone_lost": "회수 위치 불명",
    "drive_fault": "밀대 구동 이상",
    "reflux_or_edge": "득점 뒤 되튐",
    "blocked": "밀대 진행 불가",
    "not_settled": "회수 중 정지 지연",
    "serve_interlock": "서브 조건 미충족",
}


class Supervisor:
    def __init__(self):
        self.reset()
        self.interruptions = 0
        self.manual = 0
        self.resumes = 0
        self.last_server = "player"

        self.status = ""

    def reset(self):
        self.escape = None
        self.anchor = None
        self.idle = 0.0
        self.side = None
        self.unseen = None
        self.corner_since = None

    def escaped(self, a):
        """Suspend scoring outside the legal surface. Allow a short natural return."""
        x, y, z = a.pos
        u, v = abs(x), abs(y)
        t = a.d.time
        on_field = clearance(a.c.shape, u, v, 0) >= 0
        outside = (
            v > 0.30
            or (not on_field and v > 0.10001)
            or u > a.c.line
            and (v > 0.10 or z > 0.026 or u > a.c.rest + 0.03)
            or z < -0.02
        )
        if self.escape is None:
            if not outside:
                return False
            self.escape = t
            self.side = (
                "robot" if x > 0.001 else "player" if x < -0.001 else self.last_server
            )
            a.entered = 0
            a.log("exit_" + self.side)
        if on_field and 0.001 < z < 0.026:
            self.escape = None
            self.side = None
            self.anchor = None
            a.log("natural_return")
            return False
        # Horizontal separation alone is insufficient while the puck is airborne.
        if z < -0.035 and (v > 0.35 or u > a.c.rest + 0.07):
            self.stop(a, "escaped", self.last_server)
        elif t - self.escape > 0.75:
            self.stop(a, "exit_uncertain", self.last_server)
        return True

    def stop(self, a, reason, server):
        ended = a.board.rally_active and a.board.restart_stalled_rally(server)
        a.in_service = a.robot_pending = a.pending_rehit = False
        if ended and reason == "stalled_goal" and a.auto_edge:
            from airhockey.safety.rescue import begin

            a.log("dead_rally_confirmed")
            if begin(a, automatic=True):
                a.auto_edge_count += 1
                return
        a.hold(reason)

    def watch(self, a):
        if not a.board.rally_active or self.escape is not None:
            return
        x, y, z = a.pos
        t = a.d.time
        speed = hypot(*a.vel)
        # The goal beam is independent from overhead tracking.
        mouth = abs(x) >= a.c.line - 0.02 and abs(y) <= 0.101
        if a.guard.seen is None and not mouth:
            if self.unseen is None:
                self.unseen = t
            if t - self.unseen > 1.2:
                a.hold("unseen")
                return
        else:
            self.unseen = None
        if speed > 0.003 or self.anchor is None or dist(self.anchor, a.pos) > 0.0015:
            self.idle = t
            self.anchor = tuple(a.pos)
        # Do not freeze a tracked approach mid-stroke. Recovery has a finite budget.
        if x > 0 and t - self.idle < 6.0 and a.guard.intent in ("DETOUR", "SWEEP"):
            return
        # A corner squeeze can oscillate rather than come completely to rest.
        corner = abs(x) > 0.55 and abs(y) > 0.25
        if not corner:
            self.corner_since = None
        elif self.corner_since is None:
            self.corner_since = t
        elif (
            t - self.corner_since > 4.5
            and speed < 0.001
            and t - self.idle > 0.75
            and (x > 0 or abs(x) > 0.575)
        ):
            self.stop(a, "stalled_corner", "robot" if x > 0 else "player")
            return
        # Never turn an idle but playable human possession into a free restart.
        if x <= 0 and not mouth:
            return
        if t - self.idle < (1.5 if mouth else 3.4):
            return
        if speed > 0.0005 or abs(z - 0.009) > 0.003:
            return
        actor_speed = (
            hypot(*a.d.sensordata[2:4]) if x > 0 else hypot(a.hspeed[0], a.hyspeed[0])
        )
        if actor_speed > 0.012 and t - self.idle < 5.0:
            return
        self.stop(
            a,
            "stalled_goal"
            if mouth
            else "stalled_corner"
            if corner
            else "stalled_field",
            "robot" if x > 0 else "player",
        )

    def inspect(self, a, stage):
        """In addition to fault-injection flags, inspect actual blade and puck geometry."""
        x, y, z = a.pos
        x *= 1 if a.manual_countdown else a.return_side
        if not (a.can_see and a.clear and a.healthy):
            return "interlock"
        if (
            not a.scan.enabled
            or not all(map(isfinite, (x, y, z)))
            or not (
                0.40 <= x <= a.c.rest + 0.02 and abs(y) < 0.101 and -0.004 <= z <= 0.026
            )
        ):
            return "zone_lost"
        parked = a.right_blade[0] if a.left_return else a.left_blade[0]
        if (
            abs(parked) > 0.001
            or not -0.001 <= a.push <= a.final_distance + 0.004
            or abs(a.blade_vel[0]) > 0.65
            or any(a.d.warning.number)
        ):
            return "drive_fault"
        if (
            stage
            in ("SETTLE", "ALIGN", "BYPASS", "CHECK", "READY", "COUNTDOWN", "STRIKE")
            and abs(a.push) > 0.001
        ):
            return "drive_fault"
        if stage in ("PUSH", "RETRACT"):
            px, py = a.human if a.left_return else a.pad
            if abs(px * a.return_side - 0.395) > 0.007 or abs(py) > 0.006:
                return "lane_occupied"
            # Only the puck may touch the V-shaped blade while in transit.
            for contact in a.d.contact:
                if contact.dist > 0:
                    continue
                i, j = contact.geom
                if a.disc in (i, j):
                    continue
                if any(a._names[k].startswith(("left_v", "right_v")) for k in (i, j)):
                    return "lane_occupied"
            if abs(a.btarget - a.push) > 0.006:
                return "drive_fault"
        return ""

    def allow_push(self, a):
        reason = self.inspect(a, "PUSH")
        if reason:
            return reason
        if a.rescue_side:
            from airhockey.safety.rescue import permitted, mouth

            return "" if permitted(a) and mouth(a, a.rescue_side) else "zone_lost"
        if (
            a.goal_side * a.pos[0] <= a.c.line + projection(a.rot[0, 2])
            or a.goal_t is None
        ):
            return "zone_lost"
        return ""
