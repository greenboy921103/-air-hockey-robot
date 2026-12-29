"""Local, keyboard and mouse driven match setup. No simulation is stepped here."""

import pygame as pg
import random
from airhockey.decision.fsm import Referee
from airhockey.safety import court
from airhockey.decision import opponent

ROWS = [
    ("shape", "경기장", court.LABELS),
    ("strategy", "수비 전략", opponent.STRATEGIES),
    ("style", "플레이 성향", opponent.STYLES),
    ("level", "반응 설정", opponent.LEVELS),
    (
        "bridge",
        "골문 뒤 평면",
        {48: "48 mm", "damped": "48 + 감쇠", 36: "36 mm", 24: "24 mm"},
    ),
]


class Lobby:
    def __init__(self, ui, settings):
        self.ui = ui
        self.fsm = Referee()
        self.history = []
        self.data = dict(settings)
        self.focus = 0
        self.options = []
        self.run = pg.Rect(705, 594, 508, 66)
        self.dice = pg.Rect(56, 594, 276, 66)

    def shuffle(self):
        for key, _, values in ROWS[1:3]:
            self.data[key] = random.choice(list(values))

    def transition(self, event):
        prev = self.fsm.state
        code = self.fsm.apply(event)
        if code:
            self.history.append((code, prev, event, self.fsm.state))
        return code

    def event(self, e, session=None):
        if e.type == pg.QUIT:
            return "quit"
        if e.type == pg.KEYDOWN and e.key == pg.K_F8:
            if session is not None:
                session.event(e)
                return "locked"
            self.transition("stop")
            return
        if self.fsm.state == 9:
            if e.type == pg.KEYDOWN:
                if e.key == pg.K_ESCAPE:
                    return "quit"
                if e.key == pg.K_F9 and session is None:
                    # No running game or active axes. Stay on the initial menu.
                    self.transition("clear")
            return
        if e.type == pg.KEYDOWN:
            if e.key == pg.K_ESCAPE:
                return "cancel"
            if e.key in (pg.K_RETURN, pg.K_KP_ENTER):
                return "play"
            if e.key == pg.K_SPACE:
                self.shuffle()
            if e.key in (pg.K_DOWN, pg.K_TAB, pg.K_UP):
                self.focus = (self.focus + (-1 if e.key == pg.K_UP else 1)) % len(ROWS)
            if e.key in (pg.K_LEFT, pg.K_RIGHT):
                key, _, opts = ROWS[self.focus]
                values = list(opts)
                self.data[key] = values[
                    (values.index(self.data[key]) + (1 if e.key == pg.K_RIGHT else -1))
                    % len(values)
                ]
        if e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
            for r, i, key, value in self.options:
                if r.collidepoint(e.pos):
                    self.focus = i
                    self.data[key] = value
            if self.run.collidepoint(e.pos):
                return "play"
            if self.dice.collidepoint(e.pos):
                self.shuffle()

    def draw(self, b):
        u = self.ui
        b.fill("#071724")
        navy = "#102839"
        border = "#254358"
        muted = "#a3bacc"
        soft = "#e9f6fa"
        mint = "#65ead3"

        def tx(t, sz, x, y, c=soft, anchor="midleft"):
            u.text(b, t, sz, (x, y), c, anchor)

        def panel(r, c, edge=None):
            pg.draw.rect(b, c, r, border_radius=11)
            if edge:
                pg.draw.rect(b, edge, r, 1, border_radius=11)

        tx("AIR HOCKEY", 38, 56, 57)
        tx("SeSAC    /    MuJoCo     •     1 : 1", 17, 330, 61, mint)
        tx("3점 선승      /      사람 선공", 19, 1213, 57, muted, "midright")
        pg.draw.line(b, border, (56, 105), (1213, 105))
        panel((56, 139, 535, 409), navy, border)
        k = self.data["shape"]
        tx("COURT   /   0" + str(list(court.RADII).index(k) + 1), 16, 84, 173, mint)
        tx(court.LABELS[k], 25, 560, 173, soft, "midright")

        def at(x, y):
            return int(323 + 330 * x), int(334 - 330 * y)

        pts = [at(*p) for p in court.outline(k)]
        for side, col in [(-1, "#2479ec"), (1, "#fb7143")]:
            x = at(side * court.line(k), 0)[0]
            panel((x - 52 if side < 0 else x - 3, 298, 55, 72), col)
        pg.draw.polygon(b, "#dcf2f4", pts)
        pg.draw.lines(b, "#6593a4", True, pts, 3)
        pg.draw.line(b, "#85b7c1", at(0, -0.30), at(0, 0.30), 2)
        pg.draw.circle(b, "#85b7c1", at(0, 0), 33, 2)
        for side, col in [(-1, "#256de4"), (1, "#ef6328")]:
            pg.draw.line(
                b, col, at(side * court.line(k), 0.1), at(side * court.line(k), -0.1), 4
            )
            loc = at(side * 0.50, 0)
            pg.draw.circle(b, col, loc, 14)
            pg.draw.circle(b, soft, loc, 6, 2)
        pg.draw.circle(b, "#132330", at(-0.38, 0), 8)
        tx("사람", 18, 140, 481, "#81baff")
        tx("로봇", 18, 505, 481, "#ff9666", "midright")
        tx("골문 폭 200 mm", 16, 323, 481, muted, "center")
        self.options = []
        for i, (key, title, opts) in enumerate(ROWS):
            y = 130 + 87 * i
            tx(title, 17, 638, y + 10, mint if i == self.focus else muted)
            step = 585 / len(opts)
            for j, (value, name) in enumerate(opts.items()):
                rect = pg.Rect(round(638 + j * step), y + 30, int(step - 9), 44)
                selected = self.data[key] == value
                panel(
                    rect, "#163f45" if selected else navy, mint if selected else border
                )
                tx(
                    name,
                    16 if len(opts) > 3 else 18,
                    *rect.center,
                    mint if selected else soft,
                    "center",
                )
                self.options.append((rect, i, key, value))
        panel(self.dice, navy, border)
        tx("상대 무작위 선택    SPACE", 18, *self.dice.center, mint, "center")
        tx("방향키로 변경   ·   ESC 취소", 16, 359, 626, muted)
        panel(self.run, mint)
        tx("새 경기 시작     ENTER", 22, *self.run.center, "#092630", "center")
        msg = (
            "24 mm 실험값은 일부 저속 퍽이 골라인 앞에서 멈출 수 있어요."
            if self.data["bridge"] == 24
            else "경기 중 F2로 설정 열기   ·   새 경기 시작 시 점수 초기화   ·   반응 설정은 시험용입니다."
        )
        if self.data["bridge"] == "damped":
            msg = "양쪽 골라인 22 mm 뒤부터 감속 · 기본 0.15, 경사 길이 50 mm 시험은 0.18 N·s/m"
        tx(msg, 15, 56, 688, muted)
        if self.fsm.state == 9:
            panel(pg.Rect(48, 576, 1184, 116), "#481722")
            tx("안전 정지   /   시작 잠금", 26, 78, 611, "#ffad96")
            tx(
                "F9로 해제 후 새 경기 시작을 다시 선택하세요.   ·   Esc 종료",
                18,
                78,
                654,
            )
