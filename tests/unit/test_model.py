import math
import unittest
import numpy as np
from airhockey.io.model import Config, build
from airhockey.control.lab import Lab, projection, permit


class Checks(unittest.TestCase):
    def test_modes(self):
        self.assertEqual(
            [round(Config(mode=s).rise(0.1), 4) for s in "ABC"], [0, 0.004, 0.004]
        )
        self.assertEqual(Config(mode="C").rise(0.025), 0)
        self.assertGreater(Config(mode="B").rise(0.025), 0)
        for s in "ABC":
            self.assertEqual(Config(mode=s).rise(-0.071), Config(mode=s).rise(0.071))

    def test_static(self):
        for s in "ABC":
            a = Lab(Config(mode=s), x=0, y=0, vx=0)
            self.assertEqual(a.m.joint("puck_free").type[0], 0)
            for _ in range(1000):
                a.step()
            self.assertLess(abs(a.pos[2] - 0.009), 0.0002)
            self.assertLess(np.linalg.norm(a.pos[:2]), 0.0005)
            a.air = False
            for _ in range(120):
                a.step()
            self.assertLess(a.pos[2], 0.0085)

    def test_reflect(self):
        a = Lab(Config(), x=0, y=0.2, vx=0, vy=0.5)
        for _ in range(280):
            a.step()
        self.assertLess(a.vel[1], 0)
        self.assertLess(a.pos[1], 0.30)

    def test_pitch(self):
        self.assertAlmostEqual(projection(0), 0.02)
        self.assertAlmostEqual(projection(1), 0.008)
        self.assertAlmostEqual(projection(2**-0.5), 0.028 / math.sqrt(2))

    def test_guard(self):
        self.assertTrue(permit(*([True] * 7)))
        for i in range(7):
            args = [True] * 7
            args[i] = False
            self.assertFalse(permit(*args))

    def test_no_winner_motion(self):
        a = Lab(Config(), score=(2, 2))
        for _ in range(1900):
            a.step()
        self.assertEqual(a.board.winner, "player")
        self.assertEqual(a.state, "END")
        self.assertEqual(a.push, 0)

    def test_cycle(self):
        a = Lab(Config())
        a.run()
        self.assertEqual(a.state, "READY")
        self.assertLessEqual(np.linalg.norm(a.pos[:2] - [0.45, 0]), 0.005)
        self.assertLessEqual(abs(a.push), 0.001)
        self.assertEqual(a.board.player_score, 1)
        self.assertLessEqual(np.linalg.norm(a.pad - [0.52, 0]), 0.002)

    def test_virtual_aperture(self):
        for s in (-1, 1):
            a = Lab(x=s * 0.595, vx=s * 0.5)
            for x in (0.595, 0.620, 0.62001, 0.64, 0.59):
                a.pos[0] = s * x  # Sensor-only unit inputs. No physical replay.
                a.observe_goal()
                if x == 0.620:
                    self.assertEqual(a.goal_side, 0)
            self.assertEqual(a.goal_side, s)
            self.assertEqual(
                (a.board.player_score, a.board.robot_score), (1, 0) if s > 0 else (0, 1)
            )
            for y, z in ((0.085, 0.009), (0, 0.07)):
                b = Lab(x=s * 0.60, y=y, z=z, vx=s * 0.5)
                b.observe_goal()
                b.pos[0] = s * 0.625
                b.observe_goal()
                self.assertEqual(b.state, "HOLD")
                self.assertEqual(b.goal_side, 0)

    def test_conflicting_inputs(self):
        a = Lab()
        with self.assertRaises(ValueError):
            a.board.observe_goals(in_player_goal=True, in_robot_goal=True)
        self.assertEqual((a.board.player_score, a.board.robot_score), (0, 0))

    def test_interlocks(self):
        for flag in ("can_see", "clear", "healthy"):
            a = Lab(x=0.55)
            setattr(a, flag, False)
            self.assertEqual(a.run(), "HOLD")
            self.assertFalse(a.started)
            self.assertEqual(a.board.player_score, 1)
            self.assertEqual(a.board.next_server, "robot")

    def test_tilt_and_partial_coverage(self):
        a = Lab(x=0.645, vx=0)
        a.step()
        self.assertTrue(0 < a.air_total < 0.24525)
        self.assertGreater(abs(a.d.qvel[a.vi + 4]), 0.01)
        b = Lab(x=0, pitch=0.04, vx=0)
        b.step()
        self.assertLess(b.d.qvel[b.vi + 4], 0)

    def test_robot_wins(self):
        a = Lab(x=-0.15, vx=-0.5, score=(2, 2))
        self.assertEqual(a.run(), "END")
        self.assertEqual(a.board.winner, "robot")
        self.assertIsNone(a.board.next_server)
        self.assertFalse(a.started)

    def test_mirror(self):
        for s in ("A", "B", "C"):
            a = Lab(Config(s), x=-0.15, y=0.06, vx=-0.5)
            self.assertEqual(a.run(), "HUMAN")
            self.assertEqual(a.board.next_server, "player")
            self.assertEqual(a.board.robot_score, 1)
            self.assertFalse(a.started)
            self.assertEqual(a.push, 0)

    def test_exports(self):
        import mujoco as mj
        from pathlib import Path
        from airhockey.io.model import xml

        for s in "ABC":
            p = Path(__file__).resolve().parents[2] / "models" / ("court_" + s + ".xml")
            self.assertEqual(p.read_text(encoding="utf-8"), xml(Config(s)))
            model = mj.MjModel.from_xml_path(str(p))
            self.assertEqual(model.nq, 13)  # Added the left slide.
            self.assertEqual(model.nu, 6)
            self.assertEqual(model.joint("player_return").axis[0], 1)
            self.assertEqual(model.joint("return").axis[0], -1)
