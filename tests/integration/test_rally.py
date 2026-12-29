"""Input + control integration, independent of a physical monitor or mouse."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import unittest
from airhockey.run import Session, pg, screen, world, W, H
from airhockey.control.rally import Rally
from airhockey.control.axis import axis
import numpy as np


class Practice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pg.font.init()
        pg.display.init()
        cls.win = pg.display.set_mode((W, H))

    @classmethod
    def tearDownClass(cls):
        pg.display.quit()
        pg.font.quit()

    def make(self, classic=False):
        s = Session(classic=classic)
        s.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=screen(*s.a.human)))
        return s

    def test_wait(self):
        s = Session()
        s.advance(500)
        self.assertEqual(s.a.d.time, 0)
        self.assertTrue(s.a.first)
        self.assertFalse(s.a.board.rally_active)
        self.assertEqual(s.a.board.next_server, "player")
        s.draw(self.win)
        s.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=(640, 350)))
        self.assertFalse(s.playing)
        self.assertEqual((s.a.board.player_score, s.a.board.robot_score), (0, 0))

    def test_no_contact(self):
        s = self.make()
        s.event(pg.event.Event(pg.MOUSEMOTION, pos=screen(-0.52, 0.18)))
        s.advance(650)
        self.assertGreater(s.a.human[1], 0.16)
        self.assertLess(np.linalg.norm(s.a.pos[:2] - [-0.45, 0]), 1e-6)
        self.assertEqual(s.a.player_hits, 0)

    def test_pause_clear_restart(self):
        s = self.make()
        s.advance(10)
        s.event(pg.event.Event(pg.WINDOWFOCUSLOST))
        before = s.a.mouse.copy()
        s.event(pg.event.Event(pg.MOUSEMOTION, pos=(800, 50)))
        s.advance(100)
        self.assertAlmostEqual(s.a.d.time, 0.010)
        self.assertTrue(np.array_equal(before, s.a.mouse))
        s.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=screen(*s.a.human)))
        self.assertTrue(s.playing)
        s.event(pg.event.Event(pg.KEYDOWN, key=pg.K_SPACE))
        self.assertFalse(s.playing)
        s.event(pg.event.Event(pg.KEYDOWN, key=pg.K_r))
        self.assertEqual(s.a.d.time, 0.0)

    def test_rally(self):
        # The archived pixel / rebound sequence belongs to the v0.4 control profile.
        for offset in (0, -30, 15):
            s = self.make(classic=True)
            s.advance(300)
            s.event(pg.event.Event(pg.MOUSEMOTION, pos=(381, 354 - offset)))
            s.advance(250)
            s.event(pg.event.Event(pg.MOUSEMOTION, pos=screen(-0.52, 0)))
            s.advance(4450)
            events = [e[1] for e in s.a.events]
            self.assertLess(
                events.index("human_contact"), events.index("robot_contact")
            )
            self.assertLess(events.index("robot_contact"), events.index("valid_return"))
            self.assertLess(events.index("valid_return"), events.index("human_rehit"))
            self.assertEqual(s.a.valid_returns, 1)
            self.assertEqual(s.a.rallies, 1)
            if offset == 15:
                self.assertEqual(
                    (s.a.board.player_score, s.a.board.robot_score), (0, 1)
                )
            if offset == -30:
                self.assertIn("bank_contact", events)

    def test_physical_bounds(self):
        s = self.make()
        for pos in [(0, 0), (1000, 700), (1150, 10), (5, 680)] * 2:
            s.event(pg.event.Event(pg.MOUSEMOTION, pos=pos))
            s.advance(500)
        self.assertGreater(min(s.a.min_margin), 0)
        self.assertEqual(s.a.wall_steps, 0)

    def test_mirrored(self):
        for sign in [-1, 1]:
            a = Rally(fixture=(0.15, 0.2 * sign, 0.50, 0.35 * sign))
            for i in range(5000):
                a.step()
            self.assertIn("bank_contact", [e[1] for e in a.events])
            self.assertEqual(a.valid_returns, 1)
            self.assertGreater(a.min_brake, 0)
            self.assertGreater(min(a.min_margin), 0)
            self.assertLessEqual(a.max_speed, 0.834)
            self.assertLessEqual(a.max_acc, 2.762)

    def test_sensor_drop(self):
        a = Rally(fixture=(0.15, 0.2, 0.5, 0.35))
        for _ in range(300):
            a.step()
        self.assertGreater(a.command[1], 0.1)
        a.scan.enabled = False
        for _ in range(430):
            a.step()
        self.assertEqual(a.guard.intent, "BRAKE")
        self.assertIsNone(a.guard.intercept)
        self.assertEqual(np.linalg.norm(a.command), 0.0)

    def test_speed_sensitive(self):
        # Same position and target, different current speeds.
        _, u1, g1 = axis(0.245, 0.1, 0.1, 0.259, -0.265, 0.265, 0.72, 2.25, 0.001)
        _, u2, g2 = axis(0.245, 0.5, 0.5, 0.259, -0.265, 0.265, 0.72, 2.25, 0.001)
        self.assertTrue(u1 > 0.1 and u2 < 0.5 and g1 > 0 and g2 < 0)

    def test_return_after_goal(self):
        a = Rally(fixture=(0.58, 0.05, 0.5, 0))
        for _ in range(13000):
            if a.finished:
                break
            a.step()
        self.assertEqual(a.state, "READY")
        self.assertEqual(a.board.player_score, 1)
        self.assertEqual(a.valid_returns, 0)
        self.assertTrue(a.started)
        self.assertLess(abs(a.push), 0.001)
