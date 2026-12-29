from unittest import TestCase
from airhockey.decision.match import Match
from airhockey.io.model import Config, xml
from airhockey.safety.court import RADII
import mujoco as mj


class Channel(TestCase):
    def test_stops(self):
        for s in (-1, 1):
            a = Match(
                shape="round",
                shield=True,
                drag=0.15,
                fixture=(s * 0.581, 0, 2.4 * s, 0),
            )
            peak = 0
            for i in range(13000):
                a.step()
                peak = max(peak, -a.push)
                if a.finished or a.first or a.state == "COUNTDOWN":
                    break
            self.assertTrue(a.first if s < 0 else a.state == "COUNTDOWN")
            self.assertLess(peak, 0.001)
            self.assertFalse(a.emergency or a.monitor.interruptions)

    def test_xml(self):
        from pathlib import Path

        for k in RADII:
            m = xml(Config("C", shape=k, shield=True, drag=0.15))
            self.assertEqual(Path("scenes/" + k + ".xml").read_text(), m)
            self.assertEqual(m.count("solreflimit="), 2)
            self.assertEqual(mj.MjModel.from_xml_string(m).nu, 6)
