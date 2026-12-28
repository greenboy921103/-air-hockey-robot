import unittest
from airhockey.decision.match import Match

LEFT = (-0.58, 0.05, -0.5, 0)


class Player(unittest.TestCase):
    def test_resupply(self):
        for mode in "ABC":
            with self.subTest(mode=mode):
                a = Match(mode, LEFT)
                data = a.d
                for _ in range(13000):
                    a.step()
                    if a.first or a.finished:
                        break
                self.assertTrue(a.first, (a.state, a.reason))
                self.assertIs(data, a.d)
                self.assertEqual(a.board.robot_score, 1)
                self.assertEqual(a.board.next_server, "player")
                self.assertFalse(a.board.rally_active)
                self.assertEqual(a.player_hits, 0)
                self.assertAlmostEqual(a.pos[0], -0.45, delta=0.005)
                self.assertAlmostEqual(a.human[0], -0.52, delta=0.002)
                self.assertLess(abs(a.left_blade[0]), 0.001)
                self.assertGreater(a.max_travel, 0.34)
                self.assertEqual(a.right_blade[0], 0)
                a.aim(-0.36, 0)
                for _ in range(300):
                    a.step()
                self.assertTrue(a.board.rally_active)
                self.assertEqual(a.player_serves, 1)
                self.assertEqual(a.valid_returns, 0)

    def test_interlock(self):
        a = Match(fixture=LEFT)
        for _ in range(200):
            a.step()
        self.assertEqual(a.state, "SETTLE")
        a.clear = False
        a.step()
        self.assertEqual(a.state, "HOLD")
        self.assertEqual(a.board.robot_score, 1)
        self.assertEqual(a.board.next_server, "player")
        self.assertFalse(a.started)

    def test_deciding_goal(self):
        a = Match(fixture=LEFT)
        a.board.player_score = a.board.robot_score = 2
        for _ in range(200):
            a.step()
        self.assertEqual(a.board.winner, "robot")
        self.assertEqual(a.state, "END")
        t = a.d.time
        a.step()
        self.assertEqual(a.d.time, t)
        self.assertFalse(a.started)
        self.assertIsNone(a.board.next_server)

    def test_aperture_chord(self):
        # Sensor inputs only, with a puck deeper in the mouth touching a post.
        from airhockey.control.lab import Lab

        for sign in (-1, 1):
            for y, valid in ((0.0801, True), (0.084, False)):
                a = Lab(x=0.600 * sign, y=0.079, vx=0.4 * sign)
                a.observe_goal()
                a.pos[:2] = 0.606 * sign, y
                a.observe_goal()
                a.pos[:2] = 0.620 * sign, 0.078
                a.observe_goal()
                self.assertEqual(a.goal_side, 0)
                a.pos[0] = 0.6201 * sign
                a.observe_goal()
                self.assertEqual(a.goal_side, sign if valid else 0)
                if not valid:
                    self.assertEqual(a.state, "HOLD")
