"""Integrated model regression checks. Synthetic inputs never certify R-09."""

import tempfile, unittest, math
from pathlib import Path
from airhockey import run as play
from airhockey.run import pg
from airhockey.safety import court
from airhockey.decision import opponent
from airhockey.decision.match import Match
from airhockey.io.lobby import Lobby
from airhockey.logging.recording import Recorder
from tests.integration.test_recovery import advance


class Integrated(unittest.TestCase):
    def test_shapes(self):
        for k in court.RADII:
            a = Match(shape=k)
            self.assertAlmostEqual(
                a.c.line, math.sqrt(0.08) + 0.3 if k == "capsule" else 0.6
            )
            for side in (-1, 1):
                for x, y in court.points(k):
                    self.assertIn((side * x, -y), court.outline(k))
            self.assertEqual(a.board.next_server, "player")
            self.assertEqual(a.d.ncon, 0)

    def test_mirror_and_boundary(self):
        for k in court.RADII:
            a = Match(shape=k, fixture=(0.2, 0, 0, 0))
            for p in [(-1, 1), (-1, -1), (1, 1), (-0.95, 0.87), (-0.3, -0.03)]:
                a.aim(*p)
                advance(a, 400)
            self.assertGreater(min(a.min_margin), 0, k)
            self.assertEqual(a.wall_steps, 0, k)
            self.assertLess(math.dist(a.human, (-0.3, -0.03)), 0.025, k)

    def test_no_stick_on_arcs(self):
        for k in ("round", "capsule"):
            r = court.RADII[k]
            x = 0.6 - r + (r - 0.022) * math.cos(math.radians(75))
            y = 0.3 - r + (r - 0.022) * math.sin(math.radians(75))
            a = Match(shape=k, fixture=(x, y, 0, 0))
            advance(a, 8000, lambda a: a.valid_returns)
            self.assertTrue(a.valid_returns)
            self.assertGreater(min(a.min_brake, *a.min_margin), 0)
            self.assertEqual(a.wall_steps, 0)

    def test_conflict(self):
        a = Match(fixture=(0.59, 0, 0.1, 0))
        a.board.robot_score = a.board.player_score = 2
        a.signal_override = (True, True)
        advance(a, 200)
        self.assertEqual(
            (a.reason, a.max_travel, a.board.robot_score, a.board.player_score),
            ("goal_conflict", 0, 2, 2),
        )
        self.assertFalse(a.manual_restart())

    def test_goal_edge_and_final_lock(self):
        for k in court.RADII:
            for s in (-1, 1):
                a = Match(shape=k, fixture=(s * (court.line(k) - 0.01), 0, s * 0.15, 0))
                a.board.robot_score = a.board.player_score = 2
                for dx in (-0.01, 0.01, 0.02):
                    a.pos[0] = s * (a.c.line + dx)
                    a.observe_goal()
                    self.assertIsNone(a.board.winner)
                a.pos[0] = s * (a.c.line + 0.020001)
                a.observe_goal()
                a.observe_goal()
                advance(a, 100)
                self.assertEqual(a.board.winner, "player" if s > 0 else "robot")
                self.assertEqual(
                    (a.state, a.max_travel, a.board.robot_score + a.board.player_score),
                    ("END", 0, 5),
                )
                self.assertFalse(a.stats()["unassisted_finish"])

    def test_forecast(self):
        for k in court.RADII:
            self.assertEqual(opponent.forecast(k, (0.1, 0), (0.5, 0))[0], "goal")
        self.assertEqual(opponent.forecast("rect", (0.12, 0.2), (0.9, 0))[0], "return")
        a = Match(strategy="D", fixture=(0.12, 0.2, 0.9, 0))
        advance(a, 130)
        self.assertGreater(a.watch_ticks, 0)
        a.scan.enabled = False
        advance(a, 25)
        self.assertEqual(a.guard.intent, "BRAKE")

    def test_lag(self):
        a = Match(level="relaxed", fixture=(0.1, 0, 0.5, 0))
        advance(a, 40)
        self.assertIsNone(a.guard.seen)
        advance(a, 70)
        self.assertGreater(a.last_obs - a.sample_time, 0.043)

    def test_dissipation(self):
        a = Match(drag=0.15, fixture=(0.619, 0.075, 0.022, -0.07))
        advance(a, 13000, lambda a: a.robot_serves)
        self.assertEqual(
            (
                a.board.player_score,
                a.robot_serves,
                a.monitor.manual,
                a.monitor.interruptions,
            ),
            (1, 1, 0, 0),
        )
        self.assertLess(abs(a.push), 0.001)

    def test_menu_and_record(self):
        pg.display.init()
        pg.font.init()
        play.face.cache_clear()
        try:
            b = pg.display.set_mode((1280, 720))
            l = Lobby(
                play,
                dict(
                    shape="rect",
                    level="standard",
                    bridge=48,
                    style="adaptive",
                    strategy="A",
                ),
            )
            l.draw(b)
            for r, i, key, value in l.options:
                if value in ("capsule", "D", "damped", "quick"):
                    l.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=r.center))
            self.assertEqual(
                l.event(pg.event.Event(pg.KEYDOWN, key=pg.K_RETURN)), "play"
            )
            s = play.Session(**l.data)
            a = s.a
            self.assertEqual(
                (a.c.shape, a.c.drag, a.strategy, a.level),
                ("capsule", 0.15, "D", "quick"),
            )
            s.draw(b)
            with tempfile.TemporaryDirectory() as path:
                rec = Recorder()
                rec.capture(b, Path(path), a)
                rec.close()
                raw = (Path(path) / "play.avi").read_bytes()
                self.assertEqual(raw[:4], b"RIFF")
                self.assertEqual(int.from_bytes(raw[4:8], "little"), len(raw) - 8)
                self.assertIn(b"idx1", raw)
        finally:
            play.face.cache_clear()
            pg.font.quit()
            pg.display.quit()
