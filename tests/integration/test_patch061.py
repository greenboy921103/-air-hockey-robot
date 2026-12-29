import unittest
from airhockey.decision.match import Match
from tests.integration.test_recovery import advance


class CornerAndMouth(unittest.TestCase):
    def test_drift_on_both_sides(self):
        for sign in (-1, 1):
            a = Match(fixture=(0.578, sign * 0.279, -0.01, 0))
            advance(a, 1200, lambda a: a.robot_hits)
            self.assertGreater(a.robot_hits, 0)
            self.assertGreater(min(*a.min_margin, a.min_brake), 0.0)
            self.assertEqual((a.wall_steps, a.max_travel), (0, 0))

    def test_observation_loss_cancels(self):
        a = Match(fixture=(0.58, 0.28, 0, 0))
        advance(a, 480)
        self.assertEqual(a.guard.intent, "DETOUR")
        a.scan.enabled = False
        advance(a, 25)
        self.assertEqual(a.guard.intent, "BRAKE")
        self.assertIsNone(a.guard.phase)

    def test_extreme_corner(self):
        a = Match(fixture=(0.58, -0.28, 0, 0))
        advance(a, 6000, lambda a: a.valid_returns)
        self.assertEqual((a.valid_returns, a.wall_steps, a.goal_side), (1, 0, 0))
        self.assertGreater(min(*a.min_margin, a.min_brake), 0.0)

    def test_post_complete_and_no_early_point(self):
        for s in (1, -1):
            for sy in (1, -1):
                a = Match(fixture=(s * 0.58, sy * 0.075, s * 0.4, sy * 0.12))
                a.board.player_score = a.board.robot_score = 1
                advance(a, 80)
                self.assertTrue(a.post_touch)
                self.assertTrue(a.board.rally_active)
                self.assertEqual((a.goal_side, a.max_travel), (0, 0))
                advance(a, 200)
                self.assertEqual(a.goal_side, s)
                self.assertEqual(a.board.robot_score + a.board.player_score, 3)
                self.assertIn("post_cleared", [e[1] for e in a.events])

    def test_sensor_only_outside_cannot_be_forgiven(self):
        a = Match(fixture=(0.58, 0.075, 0.4, 0.12))
        a.observe_goal()
        a.pos[:2] = (0.60, 0.0802)
        a.observe_goal()
        a.pos[:2] = (0.621, 0.079)
        a.observe_goal()
        self.assertEqual(
            (a.reason, a.goal_side, a.max_travel), ("uncertified_entry", 0, 0)
        )

    def test_bridge_drift_one_recovery(self):
        a = Match(fixture=(0.619, 0, 0.001, -0.07))
        a.board.player_score = a.board.robot_score = 1
        advance(a, 14000, lambda a: a.robot_serves)
        self.assertEqual(
            (a.board.player_score, a.board.robot_score, a.robot_serves), (2, 1, 1)
        )
        self.assertIn("tracked_bridge_drift", [e[1] for e in a.events])
        self.assertEqual((a.monitor.interruptions, a.monitor.manual), (0, 0))

    def test_retry_only_checks_sensors(self):
        a = Match(fixture=(0.58, 0.05, 0.5, 0))
        advance(a, 170)
        a.hold("not_settled")
        a.healthy = False
        self.assertFalse(a.retry())
        a.healthy = True
        self.assertTrue(a.retry())
        self.assertEqual(a.state, "SETTLE")
        self.assertEqual(a.max_travel, 0)
        self.assertFalse(a.started)

    def test_reflux_locks_blade(self):
        a = Match(fixture=(0.619, 0.075, 0.022, -0.07))
        advance(a, 5000)
        self.assertEqual((a.state, a.reason), ("HOLD", "reflux_or_edge"))
        self.assertEqual(
            (a.board.player_score, a.board.next_server, a.max_travel), (1, "robot", 0)
        )
        self.assertFalse(a.retry())

    def test_no_regression_behind_post(self):
        for y in (0.20, -0.20):
            a = Match(fixture=(0.56, y, 0, 0))
            advance(a, 6000, lambda a: a.goal_side or a.valid_returns)
            self.assertEqual((a.goal_side, a.valid_returns), (0, 1))

    def test_hold_ui_remains_responsive(self):
        from airhockey import run as play
        from view_check import click, key, frame, pg

        pg.display.init()
        pg.font.init()
        play.face.cache_clear()
        img = pg.display.set_mode((1280, 720))
        s = play.Session(challenge="edge")
        d = play.Display(s, play, low=True)
        try:
            frame(d, img)
            click(d, d.pixel(s.a.human))
            s.advance(2000)
            self.assertEqual(s.a.reason, "stalled_goal")
            frame(d, img)
            key(d, pg.K_2)
            frame(d, img)
            key(d, pg.K_m)
            self.assertEqual(s.a.state, "HOLD")
            key(d, pg.K_r)
            self.assertEqual(s.a.state, "SHOT")
            key(d, pg.K_ESCAPE)
            self.assertTrue(s.quit)
        finally:
            d.close()
            play.face.cache_clear()
            pg.font.quit()
            pg.display.quit()
