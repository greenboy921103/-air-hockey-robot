from unittest import TestCase
import contract
from airhockey.decision.fsm import Referee
from airhockey.safety.incident import Evidence, reconcile
from airhockey.decision.match import Match
from airhockey.run import pg, Session, screen


class Full(TestCase):
    def test_all(self):
        self.assertEqual(len(contract.audit()), 67)
        self.assertEqual(Referee(4).dispatch(["goal", "stop", "exit"]), "T30")
        self.assertEqual(Referee(6).dispatch(["goal", "conflict"]), "T24")
        self.assertIsNone(Referee(8).dispatch(["goal", "serve"]))

    def test_lock(self):
        pg.font.init()
        s = Session(shape="round", shield=True)
        a = s.a

        def key(k):
            s.event(pg.event.Event(pg.KEYDOWN, key=k))

        key(pg.K_F8)
        key(pg.K_r)
        key(pg.K_F8)
        a.step()
        self.assertTrue(
            a is s.a and a.emergency and a.d.time == 0 and not any(a.d.ctrl)
        )
        self.assertFalse(a.retry() or a.manual_restart())
        a.axis_ok = False
        key(pg.K_F9)
        self.assertTrue(a.emergency)
        a.axis_ok = True
        key(pg.K_F9)
        self.assertFalse(a.emergency or s.playing)
        s.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=screen(*a.human)))
        self.assertTrue(s.playing)
        self.assertEqual(a.fsm.state, 2)
        a.protection_ok = False
        s.advance(50)
        self.assertTrue(a.emergency and not s.playing)

    def conflict(self, x=0.1):
        a = Match(fixture=(x, 0, 0.1, 0))
        a.board.player_score = a.board.robot_score = 2
        a.signal_override = (True, True)
        a.step()
        self.assertFalse(a.retry())
        a.signal_override = None
        self.assertEqual(a.fsm.state, 10)
        return a

    def test_recheck(self):
        a = self.conflict()
        self.assertTrue(a.retry())
        self.assertTrue(a.board.rally_active and a.state == "SHOT")
        a = self.conflict(0.59)
        self.assertFalse(a.retry())
        self.assertTrue(reconcile(a, Evidence(0, exhausted=True)))
        self.assertEqual(
            (a.board.next_server, a.state, a.max_travel), ("player", "HOLD", 0)
        )

    def test_confirmed(self):
        for s in (-1, 1):
            a = Match(fixture=(s * 0.59, 0, s * 0.5, 0))
            a.board.player_score = a.board.robot_score = 2
            for _ in range(200):
                if abs(a.pos[0]) > 0.62000001:
                    break
                a.step()
            a.signal_override = (True, True)
            a.step()
            self.assertFalse(a.retry())
            a.signal_override = None
            self.assertTrue(a.retry())
            self.assertEqual(a.board.winner, "player" if s > 0 else "robot")
            self.assertEqual(a.state, "END")
            self.assertFalse(a.retry())

    def test_delayed(self):
        for earlier in (True, False):
            a = self.conflict()
            a.d.time = 1.0
            a.monitor.side = "robot"
            a.monitor.escape = 0.5
            self.assertFalse(reconcile(a, Evidence(1, 0.2, 1)))
            self.assertFalse(reconcile(a, Evidence(0, 0.5, 1)))
            e = Evidence(0, 0.3 if earlier else 0.7, -1, captured=True)
            self.assertTrue(reconcile(a, e))
            self.assertFalse(reconcile(a, e))
            self.assertEqual(a.board.robot_score, 2 + earlier)
            self.assertEqual(a.board.next_server, None if earlier else "robot")
            self.assertFalse(a.started)

    def test_retry(self):
        a = Match(fixture=(0.45, 0, 0, 0))
        a.board.restart_stalled_rally("robot")
        a.fsm.state = 3
        a.manual_countdown = True
        a.change("STRIKE")
        a.since = -1
        a.manage()
        self.assertEqual(a.state, "REARM")
        a.manage()
        self.assertEqual(a.state, "COUNTDOWN")
        a.change("STRIKE")
        a.since = -1
        a.manage()
        self.assertEqual(a.state, "HOLD")
