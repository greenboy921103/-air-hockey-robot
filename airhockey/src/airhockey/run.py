"""Interactive practice with a top-down view of the live MuJoCo world."""

import os

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import argparse, math, sys
from pathlib import Path
from datetime import datetime
from collections import deque
from functools import lru_cache
import pygame as pg
from airhockey.config import PHYSICS
from airhockey.logging.trace import Log
from airhockey.safety.recovery import REASONS
from airhockey.decision.match import Match
from airhockey.safety import court
from airhockey.decision import opponent
from airhockey.io.lobby import Lobby
from airhockey.io.live import Display

W, H = 1280, 720
S = 720
CX, CY = 640, 354
BG = "#081825"
INK = "#142e3f"
CYAN = "#61ead7"
WHITE = "#edf7ff"
MUTED = "#9db5c7"
BLUE = "#1370ee"
ORANGE = "#f66226"


PAUSES = {
    "cursor": "마우스가 창 밖으로 나감",
    "focus": "다른 창으로 전환",
    "minimize": "창 최소화",
    "camera": "카메라 조작",
    "view": "화면 전환",
    "menu": "설정 메뉴",
    "lag": "화면 갱신 지연",
    "space": "Space 입력",
    "safety": "안전 정지 후 대기",
    "rebind": "로봇 서브 전 수비 준비",
    "retry": "재개 준비",
}

CHALLENGES = {
    "drift": ((0.578, 0.279, -0.01, 0), "모서리 · 느리게 이동하는 퍽"),
    "deep": ((0.58, -0.28, 0, 0), "모서리 · 양쪽 벽에 닿은 퍽"),
    "post": ((0.58, 0.075, 0.4, 0.12), "골포스트 접촉 후 통과"),
    "damping": ((0.619, 0.075, 0.022, -0.07), "득점 후 감쇠와 재서브"),
    "reflux": ((0.619, 0.075, 0.022, -0.07), "득점 후 골라인 쪽 되튐 · 보류"),
    "bridge": ((0.619, 0.0, 0.001, -0.07), "득점 후 경사 앞 횡이동"),
    "exit": ((0.19, 0.145, 0, 1.4, 0.009, 1.45), "완전 이탈 후 수동 재배치 시험"),
    "behind": ((0.525, 0.18, 0, 0), "뒤쪽 정지 퍽 · 패들 우회"),
    "corner": ((0.579, 0.279, 0, 0), "구석 정체 · 반복 타격 관찰"),
    "edge-auto": ((0.610, 0, 0, 0), "미득점 자동 복구 · 로봇 진영"),
    "edge-player": ((-0.610, 0, 0, 0), "미득점 자동 복구 · 사람 진영"),
    "edge-check": ((0.610, 0, 0, 0), "복구 실험 · 랠리 중단 뒤 T 확인"),
    "edge": ((0.610, 0, 0, 0), "골라인 걸침 · 미득점"),
    "signal": ((0.58, 0.05, 0.50, 0), "회수 중 일시적 신호 누락 시험"),
    "slow": ((0.15, 0, 0.2, 0), "느린 퍽 · 후진 후 타격"),
    "retry": ((0.435, 0, 0.26, 0), "근접 수비 · 추가 타격"),
}
INTENT = {
    "WATCH": "자연 귀환 예상 · 골문 대기",
    "DETOUR": "정지 퍽 옆으로 우회",
    "SWEEP": "측면 타격",
    "WIND": "뒤로 준비",
    "SWING": "전진 타격",
    "CHASE": "추가 타격 접근",
    "ALIGN_HIT": "타격 위치 정렬",
    "BLOCK": "예상 경로 선점",
    "BRAKE": "관측 누락 · 제동",
    "WAIT": "대기",
    "ACQUIRE": "관측 중",
    "NUDGE": "느린 퍽 밀기",
    "HOME": "골문 앞 복귀",
}


def screen(x, y):
    return round(CX + S * x), round(CY - S * y)


def world(pos):
    return (pos[0] - CX) / S, (CY - pos[1]) / S


@lru_cache(None)
def face(size):
    for name in (
        "C:/Windows/Fonts/malgunbd.ttf",
        "/System/Library/Fonts/AppleSDGothicNeo.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    ):
        if Path(name).is_file():
            return pg.font.Font(name, size)
    return pg.font.SysFont("malgungothic,nanumgothic,notosanscjkkr", size, bold=True)


def text(img, msg, size, pos, color=WHITE, anchor="center"):
    t = face(size).render(msg, True, color)
    img.blit(t, t.get_rect(**{anchor: pos}))


def box(img, col, rect, r=0, w=0):
    pg.draw.rect(img, col, rect, width=w, border_radius=r)


def circ(img, col, pos, r, w=0):
    pg.draw.circle(img, col, pos, r, w)


def line(img, c, p, q, w=1):
    pg.draw.line(img, c, p, q, w)


def backdrop(shape="rect", bridge=48):
    b = pg.Surface((W, H))
    b.fill(BG)
    box(b, "#0d2638", (0, 0, W, 89))
    text(b, "AIR HOCKEY", 26, (37, 30), WHITE, "midleft")
    text(b, "SeSAC    /    RALLY LAB     1.2", 14, (39, 62), CYAN, "midleft")
    text(b, "사람", 21, (489, 43), "#7fbaff")
    text(b, "로봇", 21, (791, 43), "#ffa279")
    text(b, "/", 25, (640, 43), MUTED)
    box(b, "#142f40", (26, 608, 1228, 88), 18)
    pts = [screen(x, y) for x, y in court.outline(shape)]
    pg.draw.polygon(b, "#e1f1f5", pts)
    pg.draw.lines(b, "#47758a", True, pts, 6)
    for side, col in [(-1, BLUE), (1, ORANGE)]:
        x, _ = screen(side * court.line(shape), 0)
        left = x if side == 1 else x - 180
        box(b, "#305066", (left, 273, 180, 162), 9)
        box(b, "#245465", (left, 282, 180, 144))
        for i in range(101):
            xx, _ = screen(side * (court.line(shape) + bridge / 1000 + i / 1000), 0)
            line(b, (85 - i // 2, 171 - i // 2, 178 - i // 2), (xx, 282), (xx, 425))
        line(b, col, (x, 282), (x, 426), 4)
        px, py = screen(side * 0.45, 0)
        circ(b, "#9acbd3", (px, py), 18, 2)
        circ(b, "#93c1ca", (px, py), 3)
        for j in [-1, 1]:
            if shape == "rect":
                line(b, col, (x, 354 + j * 74), (x, 354 + j * 215), 4)
            q = screen(side * 0.33, j * 0.18)
            circ(b, "#b0d3db", q, 28, 2)
            circ(b, "#b0d3db", q, 4)
    circ(b, "#8fbfcb", (CX, CY), 73, 3)
    circ(b, "#8fbfcb", (CX, CY), 6)
    line(b, "#93c0ca", (CX, 138), (CX, 569), 3)
    for xx in range(220, 1070, 24):
        line(b, "#558699", (xx, 126), (xx, 129), 2)
        line(b, "#558699", (xx, 579), (xx, 582), 2)
    for i, label in enumerate(("SPACE   일시정지", "R   새 경기", "ESC   종료")):
        text(b, label, 16, (796 + 157 * i, 653), MUTED)
    return b


class Session:
    def __init__(
        self,
        mode="C",
        root=None,
        serve_test=False,
        player_test=False,
        classic=False,
        challenge=None,
        *,
        shape="rect",
        bridge=48,
        strategy="A",
        style="adaptive",
        level="standard",
        source="simulation",
        shield=False,
        slope=3.0,
        length_mm=100.0,
    ):
        self.challenge = challenge
        self.classic = classic
        self.serve_test = serve_test
        self.player_test = player_test
        self.mode = mode
        self.root = root
        self.log = None
        self.settings = dict(
            shield=shield,
            slope=slope,
            length_mm=length_mm,
            shape=shape,
            bridge=48 if bridge == "damped" else bridge,
            drag=(0.18 if length_mm == 50 else 0.15) if bridge == "damped" else 0.0,
            strategy=strategy,
            style=style,
            level=level,
        )
        self.source = source
        self.bg = backdrop(shape, self.settings["bridge"])
        self.restart()

    def restart(self):
        if self.log:
            self.log.close()
        self.a = Match(
            self.mode,
            auto_edge=self.challenge not in ("edge", "edge-check"),
            rematch=bool(getattr(self, "a", None) and self.a.board.winner),
            classic=self.classic,
            **self.settings,
            source=self.source,
            fixture=CHALLENGES[self.challenge][0]
            if self.challenge
            else (-0.58, 0.05, -0.5, 0.0)
            if self.player_test
            else (0.58, 0.05, 0.5, 0.0)
            if self.serve_test
            else None,
        )
        self.signal_test_pending = self.challenge == "signal"
        self.notice = ""
        self.rebind = False
        self.grab = (0, 0)
        self.playing = False
        self.paused = False
        self.quit = False
        self.pause_cause = ""
        self.trail = deque(maxlen=15)
        self.log = None
        if self.root:
            self.log = Log(
                self.a, Path(self.root) / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            )

    def pause_label(self):
        return PAUSES.get(self.pause_cause, "일시정지")

    def pause(self, cause="unknown"):
        if self.playing:
            self.playing = False
            self.paused = True
            self.pause_cause = cause
            self.a.log("pause_cause_" + cause)
            self.a.log("pause")
            if self.log and cause != "safety":
                self.log.snapshot()

    def hold_text(self):
        a = self.a
        if self.notice:
            return self.notice
        if getattr(a, "auto_edge", False) and a.reason == "stalled_goal":
            return "복구 보류 · T 경로 재검사"
        if self.challenge == "edge-check" and a.reason == "stalled_goal":
            return "실험 전용 · T 밀대 경로 확인"
        if a.reason == "placement_required":
            return "T 실제 서브 배치 확인"
        if (
            a.reason == "reflux_or_edge"
            and not a.reflux
            and math.hypot(*a.vel) < 0.0005
        ):
            return "T 정지·경로 재확인 후 복구"
        if a.reason == "goal_conflict":
            return "T 양쪽 신호 해소 후 통과 재검사"
        if a.reason in ("not_settled", "align_timeout"):
            return "T 위치 재확인 · R 새 경기"
        if a.reason == "escaped":
            return "M 수동 재배치 · 점수와 서브권 유지"
        if (
            a.reason
            in (
                "unseen",
                "interlock",
                "lane_occupied",
                "zone_lost",
                "serve_interlock",
                "serve_unseen",
            )
            and a.suspended
        ):
            return "T 원인 해소 확인 후 재개"
        return "보류 · R 새 경기 (점수 초기화)"

    def event(self, e):
        if e.type == pg.KEYDOWN and e.key == pg.K_F8:
            self.pause("safety")
            self.a.emergency_stop()
            if self.log:
                self.log.snapshot()
            return
        if (
            getattr(self.a, "emergency", False)
            and e.type != pg.QUIT
            and not (e.type == pg.KEYDOWN and e.key == pg.K_ESCAPE)
        ):
            if e.type == pg.KEYDOWN and e.key == pg.K_F9:
                self.a.release_stop()
            return
        if e.type == pg.QUIT or (e.type == pg.KEYDOWN and e.key == pg.K_ESCAPE):
            self.quit = True
        elif e.type == pg.KEYDOWN and e.key == pg.K_m and self.a.state == "HOLD":
            if self.a.manual_restart():
                self.rebind = True
                self.playing = False
                self.pause_cause = "retry"
                self.paused = not self.a.first
                self.trail.clear()
                self.notice = ""
            else:
                self.a.log("manual_denied")
                if self.a.reason == "escaped":
                    self.notice = "M 재배치 불가 · 장치 확인 필요"
            if self.log:
                self.log.snapshot()
        elif e.type == pg.KEYDOWN and e.key == pg.K_t and self.a.state == "HOLD":
            from airhockey.safety.rescue import begin

            if self.a.retry() or (
                self.challenge == "edge-check"
                and self.a.reason == "stalled_goal"
                and begin(self.a, trial=True)
            ):
                self.rebind = True
                self.pause_cause = "retry"
                self.paused = self.a.state in ("SHOT", "COUNTDOWN", "STRIKE")
                self.playing = not self.paused and not self.a.finished
                self.notice = ""
            else:
                self.a.log("retry_denied")
                self.notice = (
                    ""
                    if self.a.reason == "escaped"
                    else "T 재개 불가 · 원인 미해소 또는 범위 밖"
                )
            if self.log:
                self.log.snapshot()
        elif e.type == pg.KEYDOWN and e.key == pg.K_r:
            self.restart()
        elif e.type in (pg.WINDOWFOCUSLOST, pg.WINDOWMINIMIZED, pg.WINDOWLEAVE) or (
            e.type == pg.KEYDOWN and e.key == pg.K_SPACE
        ):
            self.pause(
                {
                    pg.WINDOWFOCUSLOST: "focus",
                    pg.WINDOWMINIMIZED: "minimize",
                    pg.WINDOWLEAVE: "cursor",
                    pg.KEYDOWN: "space",
                }[e.type]
            )
        elif (
            e.type == pg.MOUSEBUTTONDOWN
            and e.button == 1
            and not self.playing
            and not self.a.finished
        ):
            if self.a.state not in ("SHOT", "COUNTDOWN", "STRIKE"):
                if (
                    getattr(self.a, "emergencies", 0)
                    and self.a.fsm.state == 10
                    and not self.a.resume_checked()
                ):
                    return
                self.rebind = True
                self.paused = False
                self.playing = True
                self.a.log("resume")
                return
            if math.dist(world(e.pos), self.a.human) <= 0.045:
                if (
                    getattr(self.a, "emergencies", 0)
                    and self.a.fsm.state == 10
                    and not self.a.resume_checked()
                ):
                    return
                self.playing = True
                self.rebind = False
                px, py = screen(*self.a.human)
                self.grab = (e.pos[0] - px, e.pos[1] - py)
                self.a.log("resume" if self.paused else "click_start")
                self.paused = False
                self.a.aim(*self.a.human)
        elif (
            e.type == pg.MOUSEMOTION
            and self.playing
            and self.a.state in ("SHOT", "COUNTDOWN", "STRIKE")
        ):
            self.a.aim(*world((e.pos[0] - self.grab[0], e.pos[1] - self.grab[1])))

    def frame_time(self, dt, was_playing):
        # Long render frames during passive recovery need no mouse input.
        # Still respect explicit pauses, focus loss, and the existing live-play guard.
        if not was_playing or not self.playing:
            return
        if dt > 250 and self.a.state in ("SHOT", "COUNTDOWN", "STRIKE"):
            self.a.log("frame_delay")
            self.pause("lag")
        elif dt > 250:
            self.a.log("delayed_recovery_frame")
        self.advance(min(50, dt))

    def advance(self, steps):
        if not self.playing:
            return
        for _ in range(steps):
            was_first = self.a.first
            interrupt = (
                self.signal_test_pending
                and self.a.state == "PUSH"
                and self.a.push > 0.10
            )
            if interrupt:
                self.a.log("fixture_signal_off")
                self.a.can_see = False
            self.a.step()
            if getattr(self.a, "emergency", False):
                self.pause("safety")
                if self.log:
                    self.log.snapshot()
                break
            if interrupt:
                self.a.can_see = True
                self.a.log("fixture_signal_restored")
                self.signal_test_pending = False
            if self.a.first and not was_first:
                # The physical paddle moved under automatic control. Discard the old grip.
                self.rebind = True
                self.playing = False
                self.paused = False
                self.a.log("await_player_click")
                if self.log:
                    self.log.snapshot()
                break
            if self.a.state == "COUNTDOWN" and self.rebind:
                self.pause("rebind")
                break
            if self.a.finished:
                self.playing = False
                if self.log:
                    if self.a.state == "HOLD":
                        self.log.snapshot()
                    else:
                        self.log.close()
                break
        self.trail.append(screen(*self.a.pos[:2]))

    def progress(self):
        if self.a.state == "REARM":
            return "서브 재확인", "패들 복귀 중"
        a = self.a
        if a.state == "COUNTDOWN":
            left = max(0.0, a.delay - (a.d.time - a.since))
            return "로봇 서브", f"{left:.1f}초 뒤 타격   ·   파란 패들로 수비해"
        if a.state == "STRIKE":
            return "로봇 서브", "타격 중"
        return (
            "미득점 · 기존 서브권 유지"
            if a.rescue_side and not a.goal_side
            else "로봇 득점 · 자동 준비"
            if a.left_return
            else "사람 득점"
        ), {
            "SETTLE": f"회수 위치 관찰 중  {a.d.time - a.since:.1f}초",
            "ALIGN": "패들 정렬",
            "PUSH": "밀대로 퍽 배치",
            "RETRACT": "밀대 복귀",
            "BYPASS": "패들 우회",
            "CHECK": "서브 준비 확인",
        }.get(a.state, "퍽 회수")

    def draw(self, img, tag=""):
        a = self.a
        img.blit(self.bg, (0, 0))
        for x, val in [(571, a.board.player_score), (709, a.board.robot_score)]:
            text(img, str(val), 45, (x, 40))
        text(
            img,
            tag
            or court.LABELS[a.c.shape]
            + "   /   "
            + a.strategy
            + "  "
            + opponent.STYLES[a.style],
            17,
            (1241, 28),
            MUTED,
            "midright",
        )
        text(
            img,
            f"{a.d.time:05.2f} s    ·    유효 반구 {a.valid_returns}",
            18,
            (1241, 59),
            CYAN,
            "midright",
        )
        for side, col in [(-1, BLUE), (1, ORANGE)]:
            x = side * (a.c.rest - (a.right_blade[0] if side > 0 else a.left_blade[0]))
            for j in (-1, 1):
                line(img, col, screen(x, 0), screen(x - side * 0.080, j * 0.092), 5)
        for i, xy in enumerate(self.trail):
            circ(img, "#a3c6d0", xy, 2 + i // 3)

        def paddle(pos, col, shade):
            x, y = screen(*pos)
            circ(img, "#98b8c4", (x + 2, y + 4), 26)
            circ(img, shade, (x, y), 26)
            circ(img, col, (x, y - 2), 24)
            circ(img, shade, (x, y - 2), 14)
            circ(img, col, (x, y - 5), 12)
            circ(img, "#ffffff", (x - 3, y - 10), 2)

        paddle(a.human, BLUE, "#074492")
        paddle(
            (0.52 + a.d.joint("robot_x").qpos[0], a.d.joint("robot_y").qpos[0]),
            ORANGE,
            "#aa3914",
        )
        if self.playing and a.state == "SHOT":
            x, y = screen(*a.mouse)
            circ(img, "#2561be", (x, y), 8, 2)
            circ(img, "white", (x, y), 3)
        x, y = screen(*a.pos[:2])
        circ(img, "#7b9ba9", (x + 2, y + 3), 15)
        circ(img, "#0c192a", (x, y), 15)
        circ(img, "#293b50", (x, y), 11)
        circ(img, "#fbdb6e", (x + 4, y - 4), 3)
        if a.finished:
            msg = {
                "READY": "득점  ·  로봇 서브 준비 완료",
                "HUMAN": "로봇 득점  ·  사람 서브 대기",
                "END": "사람 승리" if a.board.winner == "player" else "로봇 승리",
                "HOLD": "연습 중단  ·  " + a.reason,
            }[a.state]
            hint = "R 키를 눌러 새 경기를 시작해"
            if a.state == "HOLD":
                msg = "경기 보류 · " + REASONS.get(a.reason, a.reason)
                hint = self.hold_text()
        elif not self.playing:
            circ(img, BLUE, screen(*a.human), 32, 2)
            msg = (
                "내 서브"
                if a.first and self.rebind
                else self.pause_label()
                if self.paused
                else "서브 시험"
                if self.serve_test or self.player_test or self.challenge
                else "사람 선공"
            )
            hint = (
                "파란 패들을 클릭한 뒤 마우스로 퍽을 쳐 봐"
                if a.first and self.rebind
                else "파란 패들을 다시 클릭해"
                if self.paused
                else "파란 패들을 클릭해 시험 시작"
                if self.serve_test or self.player_test or self.challenge
                else "파란 패들을 한 번 클릭하고 마우스로 퍽을 쳐 봐"
            )
            if a.state not in ("SHOT", "COUNTDOWN", "STRIKE"):
                hint = "클릭해 자동 준비 계속"
        elif a.state != "SHOT":
            msg, hint = self.progress()
        else:
            msg = "서브 준비" if a.first else "랠리 진행"
            intent = INTENT
            hint = (
                "마우스로 파란 패들을 움직여"
                if a.first
                else "로봇  /  " + intent[a.guard.intent]
            )
        if getattr(a, "monitor", None) and a.monitor.manual:
            msg = f"수동 재배치 {a.monitor.manual}회 · " + msg
        text(img, msg, 23, (54, 651), CYAN, "midleft")
        text(
            img, hint, 18, (max(207, 71 + face(23).size(msg)[0]), 652), WHITE, "midleft"
        )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=list("ABC"), default="C")
    p.add_argument("--slope", type=float, default=PHYSICS["slope_deg"])
    p.add_argument("--length-mm", type=float, default=PHYSICS["return_length_mm"])
    p.add_argument("--shield", action="store_true", help="Paired side and rear guards")
    p.add_argument("--no-log", action="store_true")
    p.add_argument("--view", choices=("3d", "2d", "dual"), default="3d")
    p.add_argument("--low", action="store_true")
    p.add_argument("--classic", action="store_true")
    cases = p.add_mutually_exclusive_group()
    cases.add_argument("--serve-test", action="store_true")
    cases.add_argument("--player-test", action="store_true")
    cases.add_argument("--challenge", choices=list(CHALLENGES))
    p.add_argument("--shape", choices=court.RADII, default="rect")
    p.add_argument("--bridge", type=int, choices=[48, 36, 24], default=PHYSICS["bridge_mm"])
    p.add_argument("--strategy", choices=opponent.STRATEGIES, default="A")
    p.add_argument("--style", choices=opponent.STYLES, default="adaptive")
    p.add_argument("--level", choices=opponent.LEVELS, default="standard")
    p.add_argument(
        "--damped", action="store_true", help="48 mm + experimental passive resistance"
    )
    p.add_argument("--menu", action="store_true")
    p.add_argument(
        "--record", action="store_true", help="Record only the game surface to AVI"
    )
    args = p.parse_args()
    pg.display.init()
    pg.font.init()
    pg.display.set_caption(
        "SeSAC | Air Hockey 1.2 / Day 10" + (" | v0.4 controls" if args.classic else "")
    )
    win = pg.display.set_mode((W, H), pg.SCALED | pg.RESIZABLE)
    from airhockey.logging.recording import Recorder

    ui = sys.modules[__name__]
    settings = {
        k: getattr(args, k) for k in ("shape", "bridge", "strategy", "style", "level")
    }
    if args.damped or args.challenge == "damping":
        settings["bridge"] = "damped"
    if args.record and args.no_log:
        p.error("Recording requires logging")
    preset = args.challenge or args.serve_test or args.player_test or args.classic

    def create():
        root = (
            None
            if args.no_log
            else "runs/"
            + (
                args.challenge
                or (
                    "player-test"
                    if args.player_test
                    else "serve-test"
                    if args.serve_test
                    else "play"
                )
            )
        )
        s = Session(
            args.mode,
            root,
            args.serve_test,
            args.player_test,
            args.classic,
            args.challenge,
            **settings,
            shield=args.shield,
            slope=args.slope,
            length_mm=args.length_mm,
            source="fixture" if preset else "interactive",
        )
        return s, Display(s, ui, args.view, args.low)

    clock = pg.time.Clock()
    lobby = Lobby(ui, settings) if args.menu and not preset else None
    s = surface = None
    rec = Recorder()

    def finish():
        rec.close()
        if surface:
            surface.close()
        if s and s.log:
            s.log.close()

    try:
        while True:
            dt = clock.tick(60)
            if lobby:
                lobby.draw(win)
                pg.display.flip()
                for e in pg.event.get():
                    act = lobby.event(e, s)
                    if act == "locked":
                        lobby = None
                        break
                    if act == "quit" or (act == "cancel" and s is None):
                        return
                    if act == "play":
                        settings = lobby.data
                        finish()
                        s = surface = lobby = None
                        break
                    if act == "cancel":
                        lobby = None
                        break
                continue
            if not s:
                s, surface = create()
                dt = 0
            was = s.playing
            for e in pg.event.get():
                if (
                    e.type == pg.KEYDOWN
                    and e.key == pg.K_F2
                    and not preset
                    and not s.a.emergency
                ):
                    s.pause("menu")
                    lobby = Lobby(ui, settings)
                    break
                surface.event(e)
            if s.quit:
                return
            if lobby:
                continue
            s.frame_time(dt, was)
            tag = (
                CHALLENGES[args.challenge][1]
                if args.challenge
                else "사람 실점 시험"
                if args.player_test
                else "로봇 실점 시험"
                if args.serve_test
                else court.LABELS[s.a.c.shape]
                + "   /   "
                + s.a.strategy
                + "  "
                + opponent.STYLES[s.a.style]
                + "   /   "
                + opponent.LEVELS[s.a.level]
            )
            surface.draw(win, tag)
            if s.a.emergency:
                box(win, "#481722", (230, 268, 820, 172), 18)
                text(win, "안전 정지   /   구동 잠금", 35, (640, 313), "#ffad96")
                text(
                    win,
                    "이상 해소 후 F9로 잠금 해제   ·   재개는 별도 클릭",
                    21,
                    (640, 377),
                )
            elif s.notice.startswith("녹화"):
                text(win, s.notice, 20, (640, 130), ORANGE)
            elif not s.playing and not s.a.finished:
                text(win, "F8   안전 정지", 16, (1175, 605), CYAN)
            if args.record and s.log:
                if not rec.done or rec.path != s.log.p:
                    box(win, "#102839", (1146, 88, 108, 34), 7)
                    circ(win, "#ff7259", (1162, 105), 5)
                    text(win, "게임 녹화", 15, (1208, 105), WHITE)
                try:
                    rec.capture(
                        win,
                        s.log.p,
                        s.a,
                        ui_state=(
                            s.playing,
                            s.paused,
                            s.a.emergency,
                            s.notice,
                            s.rebind,
                        ),
                    )
                except (OSError, RuntimeError, pg.error) as exc:
                    print("Recording stopped:", exc)
                    s.a.log("recording_error")
                    args.record = False
                    s.notice = "녹화 오류 · 터미널 확인"
                    try:
                        rec.close()
                    except OSError:
                        rec.file = None
            pg.display.flip()
    finally:
        finish()
        pg.quit()


if __name__ == "__main__":
    main()
