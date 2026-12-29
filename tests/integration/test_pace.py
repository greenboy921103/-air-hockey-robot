"""Measured behaviour of the new profile, alongside the archived v0.4 input replay."""

import unittest
import numpy as np
from airhockey.run import Session, pg, screen
from pace_check import trial, CASES
from airhockey.decision.defense import TempoGuard
from airhockey.decision.match import Match


class Pace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pg.display.init()
        pg.font.init()
        from airhockey import run as play

        play.face.cache_clear()
        cls.img = pg.display.set_mode((1280, 720))

    @classmethod
    def tearDownClass(cls):
        from airhockey import run as play

        play.face.cache_clear()
        pg.font.quit()
        pg.display.quit()

    def test_mouse_and_serve(self):
        for case, field, scale in (
            ("mouse", "mouse90_s", -1),
            ("serve", "speed_mps", 1),
        ):
            old = trial(case, None, classic=True)
            new = trial(case, None)
            self.assertGreater(scale * new[field], scale * old[field])

    def test_wind_and_follow(self):
        for case in ("slow", "late"):
            old = trial(case, CASES[case], classic=True)
            new = trial(case, CASES[case])
            self.assertLess(new["across_s"], old["across_s"])
            self.assertGreater(min(new["brake_mm"], new["margin_mm"]), 0)
            self.assertEqual(new["wall"], 0)
            if case == "slow":
                self.assertGreater(new["back_mm"], 0)
                self.assertLess(new["strike_s"], new["contact_s"])
                self.assertGreater(new["speed_mps"], old["speed_mps"])
            else:
                self.assertLess(
                    new["follow_s"] - new["contact_s"],
                    old["follow_s"] - old["contact_s"],
                )
                self.assertLess(new["again_s"], old["again_s"])
                self.assertIsNone(new["strike_s"])

    def test_drift_and_very_slow(self):
        for fx in (CASES["drifting"], (0.15, 0, 0.03, 0), (0.31, 0, 0.065, 0)):
            r = trial("extra", fx)
            self.assertIsNotNone(r["across_s"])
            self.assertGreater(r["margin_mm"], 0)
            if fx[2] > 0:
                self.assertLess(r["strike_s"], r["contact_s"])

    def test_no_chase_fast_or_already_near_line(self):
        for x, speed in ((0.14, -0.25), (0.43, -0.52), (-0.1, -0.09)):
            g = TempoGuard()
            for i in range(10):
                g.update(i / 90, np.array([x + speed * i / 90, 0]), (0.52, 0))
                self.assertNotIn(g.intent, ("WIND", "SWING", "CHASE"))
        a = Match(fixture=CASES["fast"])
        for _ in range(1900):
            a.step()
        self.assertEqual(a.valid_returns, 1)
        self.assertFalse(
            any(e[1] in ("guard_WIND", "guard_SWING", "guard_CHASE") for e in a.events)
        )

    def test_loss_in_stroke(self):
        a = Match(fixture=CASES["slow"])
        for _ in range(490):
            a.step()
        self.assertEqual(a.guard.intent, "SWING")
        a.scan.enabled = False
        for _ in range(350):
            a.step()
        self.assertEqual(a.guard.intent, "BRAKE")
        self.assertEqual(np.linalg.norm(a.command), 0)
        self.assertGreater(a.min_brake, 0)

    def test_replay_three_original_mouse_paths_at_new_speed(self):
        # Identical three inputs, including the two where the fixed human misses.
        for offset in (0, -30, 15):
            with self.subTest(offset=offset):
                s = Session()
                a = s.a
                s.event(
                    pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=screen(*a.human))
                )
                s.advance(300)
                s.event(pg.event.Event(pg.MOUSEMOTION, pos=(381, 354 - offset)))
                s.advance(250)
                s.event(pg.event.Event(pg.MOUSEMOTION, pos=screen(-0.52, 0)))
                s.advance(4450)
                events = [e[1] for e in a.events]
                self.assertLess(
                    events.index("human_contact"), events.index("robot_contact")
                )
                self.assertLess(
                    events.index("robot_contact"), events.index("valid_return")
                )
                self.assertGreater(a.min_brake, 0)
                self.assertEqual(a.wall_steps, 0)
                self.assertEqual(a.valid_returns, 1)
                if offset == 0:
                    self.assertEqual(a.rallies, 1)
                elif offset == -30:
                    self.assertIn("bank_contact", events)
                else:
                    self.assertEqual(
                        (a.board.player_score, a.board.robot_score), (0, 1)
                    )

    def test_mallet_material(self):
        for classic, expected in ((False, 0.18), (True, 0.32)):
            a = Match(classic=classic)
            for geom in ("player", "mallet"):
                self.assertAlmostEqual(a.m.geom(geom).solref[1], expected)

    def test_challenge_restarts(self):
        for name in ("slow", "retry"):
            s = Session(challenge=name)
            a = s.a
            self.assertFalse(s.playing)
            s.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=screen(*a.human)))
            for i in range(19):
                s.advance(100)
                s.draw(self.img)
            self.assertEqual(a.valid_returns, 1)
            self.assertEqual(a.robot_hits, 1 if name == "slow" else 2)
            s.restart()
            self.assertEqual(s.a.fixture, a.fixture)
            self.assertFalse(s.playing)
