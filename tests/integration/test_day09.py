"""Day 9 regressions. Synthetic events or fault injection, never human results."""

import unittest
from math import isclose
import pygame as pg
from airhockey.io.lobby import Lobby
from airhockey.decision.match import Match
from airhockey.decision.judge import Scoreboard, has_fully_crossed_goal_line
from airhockey.safety.court import clearance
from airhockey.control.axis import axis
from airhockey.decision.fsm import Referee
from airhockey.run import Session, screen
from airhockey import run as play


def key(k):
    return pg.event.Event(pg.KEYDOWN, key=k)


def menu():
    return Lobby(
        play,
        dict(
            shape="round",
            bridge="damped",
            strategy="D",
            style="adaptive",
            level="standard",
        ),
    )


class Boundaries(unittest.TestCase):
    def test_u01_both(self):
        for robot in (True, False):
            b = Scoreboard()
            self.assertTrue(b.serve("player"))
            totals = []
            for x in (619, 620, 621, 621):
                bit = has_fully_crossed_goal_line(
                    center_mm=x, goal_line_mm=600, radius_mm=20
                )
                b.observe_goals(
                    in_robot_goal=bit and robot, in_player_goal=bit and not robot
                )
                totals.append(b.robot_score + b.player_score)
            self.assertEqual(totals, [0, 0, 1, 1])
            self.assertEqual(b.next_server, "robot" if robot else "player")

    def test_u05(self):
        for s in (-1, 1):
            for y in (264, 265, 266):
                self.assertAlmostEqual(
                    1000 * clearance("rect", 0.300, s * y / 1000), 265 - y, places=9
                )

    def test_u06(self):
        for s in (-1, 1):
            for dt in (0.001, 0.0005):
                raw, u, g = axis(
                    0.245 * s, 0.5 * s, 0.5 * s, 0.32 * s, -0.265, 0.265, 0.72, 2.25, dt
                )
                self.assertLess(g, 0)
                self.assertGreater(s * raw, 0)
                self.assertLess(abs(u), 0.5)
                self.assertLessEqual(abs(u - 0.5 * s), dt * 2.25 + 1e-12)

    def test_r08_mirror(self):
        for side in (1, -1):
            a = Match(
                fixture=(side * 0.58, 0.05, side * 0.5, 0), shield=True, drag=0.15
            )
            a.board.player_score = a.board.robot_score = 2
            for _ in range(240):
                a.step()
                if a.finished:
                    break
            b = a.board
            self.assertEqual(a.state, "END")
            self.assertEqual(
                (b.player_score, b.robot_score), (3, 2) if side == 1 else (2, 3)
            )
            self.assertIsNone(b.next_server)
            self.assertFalse(b.serve("robot"))
            self.assertFalse(b.serve("player"))
            self.assertFalse(a.started)
            b.observe_goals(in_robot_goal=True, in_player_goal=False)
            self.assertEqual(b.robot_score + b.player_score, 5)

    def test_s28_conflict(self):
        a = Match()
        a.board.next_server = "robot"  # inconsistent permission during S2
        a.aim(-0.35, 0)
        for _ in range(400):
            a.step()
            if a.finished:
                break
        self.assertEqual((a.state, a.fsm.state, a.reason), ("HOLD", 10, "serve_denied"))
        self.assertIn(("T28", 2, "fault", 10), [r[2:6] for r in a.transitions])
        self.assertFalse(a.board.rally_active or a.started)
        self.assertEqual(a.board.player_score + a.board.robot_score, 0)

    def test_s30_s32_before_start(self):
        l = menu()
        self.assertIsNone(l.event(key(pg.K_F8)))
        self.assertIsNone(l.event(key(pg.K_RETURN)))
        self.assertIsNone(
            l.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=l.run.center))
        )
        l.event(key(pg.K_F8))
        self.assertIsNone(l.event(key(pg.K_F9)))
        self.assertEqual(
            l.history,
            [("T30", 0, "stop", 9), ("T42", 9, "stop", 9), ("T32", 9, "clear", 0)],
        )
        self.assertEqual(l.event(key(pg.K_RETURN)), "play")

    def test_s15_attached(self):
        # Inject a long continuous contact into the supervisor only.
        a = Match(fixture=(0.30, 0.10, 0, 0))
        a.contacts = {"robot"}
        a.log("robot_contact")
        self.assertEqual(a.fsm.state, 6)
        a.robot_pending = True
        a.retry_used = True
        a.d.time = 1.099
        a.review_contact()
        self.assertEqual(a.fsm.state, 6)
        a.d.time = 1.100
        a.review_contact()
        self.assertEqual(a.fsm.state, 4)
        self.assertTrue(a.retry_used and a.robot_pending)
        self.assertEqual(a.valid_returns, 0)
        self.assertEqual(a.transitions[-1][2:6], ("T15", 6, "wait", 4))

    def test_s15_separated(self):
        a = Match(fixture=(0.30, 0.10, 0, 0))
        a.log("robot_contact")
        a.d.time = 1.3
        a.review_contact()
        self.assertEqual(a.fsm.state, 6)
        a.log("valid_return")
        self.assertEqual(a.transitions[-1][2], "T12")

    def test_v01_v05_v06(self):
        for name in ("axis_ok", "protection_ok"):
            a = Match(fixture=(0.15, 0.12, 0.5, 0), shield=True)
            for _ in range(180):
                a.step()
            self.assertGreater(max(map(abs, a.command)), 0)
            before = a.d.qpos.copy()
            setattr(a, name, False)
            a.step()
            self.assertEqual(a.fsm.state, 9)
            self.assertTrue(a.emergency)
            self.assertEqual(max(map(abs, a.d.ctrl)), 0)
            self.assertFalse(a.release_stop())
            setattr(a, name, True)
            a.step()
            self.assertTrue(a.emergency)
            self.assertTrue(a.release_stop())
            self.assertEqual(a.fsm.state, 10)
            self.assertTrue((before == a.d.qpos).all())

    def test_axis_invalid_feedback(self):
        for j in ("robot_x", "robot_y", "player_x", "player_y"):
            a = Match()
            a.d.joint(j).qvel[0] = float("nan")
            t = a.d.time
            a.step()
            self.assertTrue(a.emergency)
            self.assertEqual(a.d.time, t)
            self.assertFalse(a.release_stop())

    def test_nonfinite_position(self):
        a = Match()
        a.d.joint("robot_x").qpos[0] = float("nan")
        t = a.d.time
        a.step()
        self.assertTrue(a.emergency)
        self.assertEqual(a.d.time, t)

    def test_menu_during_match(self):
        pg.font.init()
        s = Session()
        l = menu()
        s.playing = False
        self.assertEqual(l.event(key(pg.K_F8), s), "locked")
        self.assertTrue(s.a.emergency)
        s.event(key(pg.K_F9))
        self.assertFalse(s.playing)
        self.assertEqual(s.a.fsm.state, 10)

    def test_menu_render(self):
        pg.font.init()
        l = menu()
        l.event(key(pg.K_F8))
        l.draw(pg.Surface((1280, 720)))
        self.assertIsNone(l.event(key(pg.K_RETURN)))


if __name__ == "__main__":
    unittest.main()
