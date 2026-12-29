"""Regression and fault tests for interrupted rallies."""

import unittest
import numpy as np
from airhockey import run as play
from airhockey.run import Session, pg
from airhockey.decision.match import Match


def advance(a, n, until=lambda a: False):
    for _ in range(n):
        a.step()
        if a.finished or until(a):
            break


class Recovery(unittest.TestCase):
    def test_detour(self):
        for y in [0.18, -0.18]:
            a = Match(fixture=(0.525, y, 0, 0))
            advance(a, 6000, lambda a: a.valid_returns)
            self.assertGreaterEqual(a.robot_hits, 1)
            self.assertEqual(a.valid_returns, 1)
            self.assertLess(a.pos[0], 0)
            self.assertGreater(min(*a.min_margin, a.min_brake), 0)
            self.assertEqual((a.wall_steps, a.max_travel), (0, 0))

    def test_partial_both_goals(self):
        for sign, who in ((1, "robot"), (-1, "player")):
            a = Match(fixture=(sign * 0.61, 0, 0, 0))
            a.board.player_score = a.board.robot_score = 1
            advance(a, 2000)
            self.assertEqual((a.reason, a.board.next_server), ("stalled_goal", who))
            self.assertEqual(
                (a.board.player_score, a.board.robot_score, a.max_travel), (1, 1, 0)
            )
            self.assertFalse(a.manual_restart())
            self.assertFalse(a.retry())

    def test_slow_still_moving(self):
        a = Match(fixture=(0.61, 0, 0.001, 0))
        advance(a, 1900)
        self.assertTrue(a.board.rally_active)
        self.assertGreater(a.pos[0], 0.611)
        self.assertFalse(a.finished)

    def test_human_possession(self):
        a = Match(fixture=(-0.3, 0.18, 0, 0))
        advance(a, 5200)
        self.assertFalse(a.finished)
        self.assertTrue(a.board.rally_active)

    def test_interlock(self):
        a = Match(fixture=(0.58, 0.05, 0.5, 0))
        advance(a, 6000, lambda a: a.state == "PUSH" and a.push > 0.11)
        self.assertEqual(a.state, "PUSH")
        self.assertEqual(a.monitor.inspect(a, "PUSH"), "")
        original = a.pad.copy()
        a.pad[:] = (0.52, 0)
        self.assertEqual(a.monitor.inspect(a, "PUSH"), "lane_occupied")
        a.pad[:] = original
        a.scan.enabled = False
        a.step()
        self.assertEqual(a.reason, "zone_lost")
        self.assertFalse(a.retry())
        self.assertFalse(a.manual_restart())
        self.assertFalse(a.d.ctrl.any())
        before = a.d.qpos.copy()
        a.scan.enabled = True
        self.assertTrue(a.retry())
        np.testing.assert_array_equal(a.d.qpos, before)
        self.assertEqual(a.state, "PUSH")
        advance(a, 10000, lambda a: a.serve_crossings)
        self.assertEqual(
            (a.board.player_score, a.robot_serves, a.serve_crossings), (1, 1, 1)
        )

    def test_no_observation(self):
        a = Match(fixture=(0.23, 0.05, 0, 0))
        a.scan.enabled = False
        advance(a, 1600)
        self.assertEqual(a.reason, "unseen")
        self.assertFalse(a.retry())
        self.assertFalse(a.manual_restart())
        a.scan.enabled = True
        self.assertTrue(a.retry())
        self.assertTrue(a.board.rally_active)
        self.assertEqual(a.monitor.manual, 0)

    def test_airborne_return(self):
        a = Match(fixture=(0.2, 0.36, 0, -1.4, 0.11, 0.0))
        advance(a, 400)
        self.assertTrue(a.board.rally_active)
        self.assertIn("natural_return", [e[1] for e in a.events])
        self.assertEqual(
            (a.monitor.manual, a.monitor.interruptions, a.goal_side), (0, 0, 0)
        )

    def test_unresolved_exit_and_drive_fault(self):
        a = Match(fixture=(0.2, 0.32, 0, 0))
        a.observe_goal()
        a.d.time = 0.76
        a.observe_goal()
        self.assertEqual(a.reason, "exit_uncertain")
        self.assertFalse(a.manual_restart())
        a = Match(fixture=(0.58, 0.05, 0.5, 0))
        advance(a, 300, lambda a: a.state == "SETTLE")
        a.left_blade[0] = 0.005
        a.step()
        self.assertEqual(a.reason, "drive_fault")
        self.assertFalse(a.retry())
        self.assertFalse(a.manual_restart())
        self.assertEqual((a.board.player_score, a.board.next_server), (1, "robot"))

    def test_exit_return_sensor_sequence(self):
        # Input samples for the referee only, not a simulated flight.
        a = Match(fixture=(0.2, 0.32, 0, 0))
        a.observe_goal()
        self.assertIsNotNone(a.monitor.escape)
        a.pos[:] = (0.63, 0, 0.009)
        a.observe_goal()
        self.assertFalse(a.finished)
        a.pos[:] = (0.32, 0.18, 0.009)
        a.observe_goal()
        self.assertIsNone(a.monitor.escape)
        self.assertTrue(a.board.rally_active)
        self.assertEqual(a.board.player_score, 0)
        self.assertFalse(a.manual_restart())

    def test_manual_both_sides(self):
        for side in ("robot", "player"):
            a = Match(fixture=(0.1, 0.36, 0, 0))
            a.board.player_score = a.board.robot_score = 2
            a.monitor.last_server = side
            data = a.d
            self.assertFalse(a.manual_restart())
            advance(a, 500)
            self.assertEqual((a.reason, a.board.next_server), ("escaped", side))
            self.assertFalse(a.retry())
            a.healthy = False
            self.assertFalse(a.manual_restart())
            a.healthy = True
            self.assertTrue(a.manual_restart())
            self.assertIs(data, a.d)
            self.assertFalse(a.manual_restart())
            self.assertFalse(a.board.rally_active)
            self.assertEqual(a.board.next_server, side)
            if side == "player":
                a.aim(-0.3, 0)
            advance(a, 1600, lambda a: a.board.rally_active)
            self.assertTrue(a.board.rally_active)
            self.assertEqual(
                (a.robot_serves, a.player_serves),
                (int(side == "robot"), int(side == "player")),
            )
            self.assertEqual(
                (a.board.player_score, a.board.robot_score, a.monitor.manual), (2, 2, 1)
            )
            self.assertEqual(a.max_travel, 0)
            self.assertFalse(a.stats()["unassisted_finish"])

    def test_winner_lock(self):
        a = Match(fixture=(0.58, 0.05, 0.5, 0))
        a.board.player_score = a.board.robot_score = 2
        advance(a, 200)
        self.assertEqual(a.board.winner, "player")
        self.assertFalse(a.retry())
        self.assertFalse(a.manual_restart())
        self.assertEqual(a.max_travel, 0)


class Keys(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pg.display.init()
        pg.font.init()
        play.face.cache_clear()
        cls.img = pg.display.set_mode((1280, 720))

    @classmethod
    def tearDownClass(cls):
        play.face.cache_clear()
        pg.font.quit()
        pg.display.quit()

    def test_signal(self):
        s = Session(challenge="signal")
        s.playing = True
        s.advance(5600)
        a = s.a
        self.assertEqual(a.reason, "interlock")
        self.assertEqual(a.suspended[0], "PUSH")
        s.event(pg.event.Event(pg.KEYDOWN, key=pg.K_m))
        self.assertEqual(a.state, "HOLD")
        s.event(pg.event.Event(pg.KEYDOWN, key=pg.K_t))
        s.advance(10000)
        self.assertEqual(a.state, "COUNTDOWN")
        self.assertFalse(s.playing)
        self.assertEqual((a.monitor.resumes, a.monitor.manual), (1, 0))
        self.assertEqual(a.board.next_server, "robot")

    def test_exit_key(self):
        s = Session(challenge="exit")
        s.playing = True
        s.advance(750)
        self.assertEqual(s.a.reason, "escaped")
        for _ in range(2):
            s.event(pg.event.Event(pg.KEYDOWN, key=pg.K_m))
        self.assertTrue(s.a.first)
        self.assertFalse(s.playing)
        self.assertEqual(s.a.monitor.manual, 1)
        s.draw(self.img)
