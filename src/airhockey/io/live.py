"""Interactive 3D and split views. One Session owns one rally clock."""

import math, traceback
import numpy as np
import pygame as pg
from airhockey.io.view3d import View

NAVY = "#081925"
MINT = "#70e5ce"
SOFT = "#a9bccb"
LIGHT = "#f5fbff"
BLUE = "#89c6ff"
ORANGE = "#ff9966"


class Display:
    LEFT = pg.Rect(14, 234, 580, 222)
    CUT = pg.Rect(0, 110, 1280, 490)

    def __init__(self, session, ui, mode="3d", low=False):
        self.s = session
        self.ui = ui
        self.flat = pg.Surface((1280, 720))
        self.mode = mode
        self.low = low
        self.view = None
        self.drag = 0
        self.err = False
        self.grab = None
        self.dirty = True
        self.last_time = None
        self.canvas = pg.Surface((1280, 720))

    def close(self):
        if self.view:
            self.view.close()
        self.view = None

    def map2(self, pos):
        return (
            self.LEFT.x + (pos[0] - self.CUT.x) * self.LEFT.w / self.CUT.w,
            self.LEFT.y + (pos[1] - self.CUT.y) * self.LEFT.h / self.CUT.h,
        )

    def pixel(self, xy, z=0.035):
        if self.mode == "3d":
            if not self.view or not self.view.proj:
                return None
            return self.view.proj.pixel(*xy, z)
        pos = self.ui.screen(*xy)
        return self.map2(pos) if self.mode == "dual" else pos

    def point(self, pos):
        if self.mode == "3d":
            if not self.view or not self.view.proj:
                return None
            return self.view.proj.world(pos)
        if self.mode == "dual":
            pos = (
                self.CUT.x + (pos[0] - self.LEFT.x) * self.CUT.w / self.LEFT.w,
                self.CUT.y + (pos[1] - self.LEFT.y) * self.CUT.h / self.LEFT.h,
            )
        return np.array(self.ui.world(pos))

    def detach(self, cause="camera"):
        if self.s.a.state in ("SHOT", "COUNTDOWN", "STRIKE"):
            self.s.pause(cause)
        else:
            self.s.rebind = True
        self.grab = None
        self.dirty = True

    def set_mode(self, mode):
        self.detach("view")
        self.drag = 0
        self.mode = mode
        self.err = False

    def event(self, e):
        s = self.s
        a = s.a
        if getattr(a, "emergency", False) or (
            e.type == pg.KEYDOWN and e.key in (pg.K_F8, pg.K_F9)
        ):
            s.event(e)
            self.grab = None
            self.dirty = True
            return
        if self.mode != "2d" and e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
            for i, mode in enumerate(("3d", "2d", "dual")):
                if pg.Rect(217 + 83 * i, 20, 75, 36).collidepoint(e.pos):
                    self.set_mode(mode)
                    return
        if e.type == pg.KEYDOWN:
            if e.key in (pg.K_1, pg.K_2, pg.K_3):
                self.set_mode({pg.K_1: "3d", pg.K_2: "2d", pg.K_3: "dual"}[e.key])
                return
            if e.key in (pg.K_t, pg.K_m) and a.state == "HOLD":
                s.event(e)
                self.grab = None
                self.dirty = True
                return
            if e.key == pg.K_r:
                s.event(e)
                if self.view:
                    self.view.preset(0)
                self.grab = None
                self.drag = 0
                self.dirty = True
                return
            if self.view and self.mode != "2d" and e.key in (pg.K_c, pg.K_f, pg.K_g):
                if e.key == pg.K_g:
                    self.view.visible = not self.view.visible
                else:
                    self.detach()
                    self.view.preset(0 if e.key == pg.K_f else self.view.index + 1)
                self.dirty = True
                return
        if e.type in (pg.WINDOWLEAVE, pg.WINDOWFOCUSLOST, pg.WINDOWMINIMIZED):
            self.drag = 0
            self.grab = None
        if self.mode == "2d":
            s.event(e)
            return
        if e.type == pg.MOUSEBUTTONUP and e.button in (2, 3):
            self.drag = 0
            return
        if e.type == pg.MOUSEBUTTONDOWN and e.button in (2, 3):
            self.detach()
            self.drag = e.button
            return
        if e.type == pg.MOUSEWHEEL:
            if self.view:
                self.detach()
                self.view.zoom(e.y)
            return
        if e.type == pg.MOUSEMOTION and self.drag:
            if self.view:
                self.view.orbit(*e.rel, pan=self.drag == 2)
                self.dirty = True
            return
        if e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
            if self.drag or s.playing or a.finished or self.dirty:
                return
            if a.state not in ("SHOT", "COUNTDOWN", "STRIKE"):
                if (
                    getattr(a, "emergencies", 0)
                    and a.fsm.state == 10
                    and not a.resume_checked()
                ):
                    return
                s.rebind = True
                s.playing = True
                s.paused = False
                a.log("resume")
                return
            # Cover the base and knob of the real paddle. Do not issue a movement on click.
            pos = self.point(e.pos)
            if pos is None:
                return
            pick = math.dist(pos, a.human) <= 0.047
            if self.mode == "3d":
                p = self.view.proj.world(e.pos, 0.065)
                pick = pick or (p is not None and math.dist(p, a.human) < 0.024)
            if pick:
                if (
                    getattr(a, "emergencies", 0)
                    and a.fsm.state == 10
                    and not a.resume_checked()
                ):
                    return
                s.rebind = False
                self.grab = pos - np.asarray(a.human)
                a.aim(*a.human)
                a.log("resume" if s.paused else "click_start")
                s.paused = False
                s.playing = True
            return
        if e.type == pg.MOUSEMOTION:
            if (
                s.playing
                and self.grab is not None
                and a.state in ("SHOT", "COUNTDOWN", "STRIKE")
            ):
                p = self.point(e.pos)
                if p is not None:
                    a.aim(*(p - self.grab))
            return
        s.event(e)

    def draw(self, img, tag=""):
        s = self.s
        a = s.a
        txt = self.ui.text
        if self.mode == "2d":
            s.draw(img, "1   3D     /     2   2D     /     3   동시")
            if self.err:
                pg.draw.rect(img, NAVY, (0, 86, 1280, 33))
                txt(
                    img,
                    "3D 표시 오류  ·  2D 실행 중    /    터미널의 오류를 확인해 줘",
                    16,
                    (640, 102),
                    ORANGE,
                )
            self.dirty = False
            return
        dual = self.mode == "dual"
        img.fill(NAVY)
        try:
            if not self.view:
                self.view = View(a, self.low)
            if self.dirty or self.last_time != a.d.time:
                self.canvas.fill(NAVY)
                self.viewport = self.view.draw(a, self.canvas, dual)
                self.last_time = a.d.time
                self.dirty = False
            img.blit(self.canvas, self.viewport, self.viewport)
        except Exception:
            traceback.print_exc()
            self.close()
            self.set_mode("2d")
            self.err = True
            return self.draw(img, tag)
        v = self.view

        # Score and controls use the same simulation sample as both court views.
        def label(msg, size, x, y, col=LIGHT, anchor="midleft"):
            txt(img, msg, size, (x, y), col, anchor)

        def center(msg, size, x, y, col=LIGHT):
            label(msg, size, x, y, col, "center")

        def right(msg, size, x, y, col=LIGHT):
            label(msg, size, x, y, col, "midright")

        label("AIR HOCKEY", 24, 29, 25)
        label("SeSAC    /    MuJoCo    1.2", 14, 30, 54, MINT)
        for j, (key, name) in enumerate(
            [("3d", "1   3D"), ("2d", "2   2D"), ("dual", "3   동시")]
        ):
            x = 254 + j * 83
            active = self.mode == key
            pg.draw.rect(
                img,
                "#244654" if active else "#112938",
                (x - 37, 20, 75, 36),
                border_radius=8,
            )
            center(name, 16, x, 37, MINT if active else SOFT)
        center("사람", 19, 533, 37, BLUE)
        center(str(a.board.player_score), 36, 593, 34)
        center("·", 28, 640, 33, SOFT)
        center(str(a.board.robot_score), 36, 687, 34)
        center("로봇", 19, 747, 37, ORANGE)
        right(
            tag or f"유효 반구   {a.valid_returns}      /      {a.d.time:.2f} s",
            19,
            1250,
            25,
        )
        right(
            v.name
            + ("    ·    상부 숨김" if not v.visible else "")
            + "    /    받이 "
            + s.mode
            + f"    /    {a.c.bridge_mm} mm {'+ 감쇠' if a.c.drag else ''}  ·   {a.d.time:.1f} s",
            15,
            1250,
            54,
            SOFT,
        )
        if dual:
            s.draw(self.flat)
            img.blit(
                pg.transform.smoothscale(
                    self.flat.subsurface(self.CUT), self.LEFT.size
                ),
                self.LEFT,
            )
            label("01    마우스 조작", 18, 33, 101, BLUE)
            label("02    3D 관찰", 18, 618, 101, MINT)
            pg.draw.line(img, "#294557", (599, 90), (599, 610))
            if (
                not s.playing
                and not a.finished
                and a.state in ("SHOT", "COUNTDOWN", "STRIKE")
            ):
                center("왼쪽 화면의 파란 패들을 클릭해", 16, 301, 530, SOFT)
        elif not a.finished and a.state in ("SHOT", "COUNTDOWN", "STRIKE"):
            if not s.playing:
                points = [
                    self.pixel(
                        (
                            a.human[0] + 0.044 * math.cos(t),
                            a.human[1] + 0.044 * math.sin(t),
                        )
                    )
                    for t in np.linspace(0, math.tau, 48, endpoint=False)
                ]
                if all(
                    p is not None and self.viewport.collidepoint(*p) for p in points
                ):
                    pg.draw.lines(img, "#2081fb", True, points, 2)
            else:
                p = self.pixel(a.mouse)
                if p is not None and self.viewport.collidepoint(*p):
                    pg.draw.circle(img, "#1974c5", p, 7, 2)
                    pg.draw.circle(img, LIGHT, p, 3)
        q = a.d.qpos[a.qi + 3 : a.qi + 7]
        tilt = math.degrees(math.acos(np.clip(1 - 2 * (q[1] ** 2 + q[2] ** 2), -1, 1)))
        z = a.pos[2] * 1000
        speed = np.linalg.norm(a.vel)
        y = 602 if dual else 107
        pg.draw.rect(img, NAVY, (21, y - 19, 484, 38), border_radius=8)
        label(
            f"퍽 중심 높이  {z:.2f} mm     기울기  {tilt:.1f}°     속력  {speed:.2f} m/s",
            16,
            33,
            y,
            MINT,
        )
        if a.finished:
            status = {
                "HUMAN": "로봇 득점",
                "READY": "사람 득점 · 서브 준비 완료",
                "END": "사람 승리" if a.board.winner == "player" else "로봇 승리",
                "HOLD": "보류 " + a.reason,
            }[a.state] + "    /    R 새 경기"
        elif not s.playing:
            if a.state not in ("SHOT", "COUNTDOWN", "STRIKE"):
                status = s.pause_label() + "   /   클릭해 복구 계속"
            else:
                status = (
                    (
                        "내 서브"
                        if a.first and s.rebind
                        else "수비 준비 · 로봇 서브 대기"
                        if a.state == "COUNTDOWN" and s.rebind
                        else s.pause_label()
                        if s.paused
                        else "서브 시험"
                        if s.serve_test or s.player_test or s.challenge
                        else "사람 선공"
                    )
                    + "    /    파란 패들 클릭"
                    + ("    ·    F 시점 복원" if s.paused else "")
                )
        elif a.state != "SHOT":
            status = "   /   ".join(s.progress())
        else:
            status = (
                "서브 준비   /   마우스로 타격"
                if a.first
                else "로봇  /  "
                + self.ui.INTENT[a.guard.intent]
                + "     ·     유효 반구 "
                + str(a.valid_returns)
            )
        if a.state == "HOLD":
            summary = "득점 확정 · 점수 유지" if a.goal_side else "추가 득점 없음"
            pg.draw.rect(img, NAVY, (280, 133, 720, 74), border_radius=12)
            pg.draw.rect(img, ORANGE, (280, 133, 720, 74), width=2, border_radius=12)
            center(
                "경기 보류   /   " + self.ui.REASONS.get(a.reason, a.reason),
                21,
                640,
                155,
                ORANGE,
            )
            center(summary + "   ·   " + s.hold_text(), 17, 640, 184)
            status = (
                self.ui.REASONS.get(a.reason, a.reason) + "    /    " + s.hold_text()
            )
        if getattr(a, "monitor", None) and a.monitor.manual:
            status = f"수동 재배치 {a.monitor.manual}회  /  " + status
        label(status, 18, 30, 658)
        right(
            "우클릭 회전     휠 확대     휠 드래그 이동     C 시점     F 복원     G 상부",
            16,
            1250,
            658,
            SOFT,
        )
        label(
            "SPACE   일시정지     R   새 경기     ESC   종료"
            + (
                "     F2   경기 설정"
                if not (s.challenge or s.classic or s.player_test or s.serve_test)
                else ""
            )
            + "",
            16,
            30,
            694,
            SOFT,
        )
        right(
            "F   전체 경기장으로 돌아가기"
            if v.index == 3
            else "카메라 조작 후 파란 패들을 다시 클릭해",
            15,
            1250,
            694,
            SOFT,
        )
