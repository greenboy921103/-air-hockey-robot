import unittest
from airhockey.decision.match import Match
from airhockey.safety.rescue import begin
from airhockey.safety.incident import reconcile, Evidence
from airhockey.run import pg, Session, screen, Display
from airhockey import run as play
import mujoco as mj


def advance(a, limit, stop=lambda a: False):
    for _ in range(limit):
        if a.finished or a.emergency or stop(a):
            break
        a.step()


class Extra(unittest.TestCase):
    def test_unlock_needs_valid_click(self):
        pg.display.init()
        pg.font.init()
        img = pg.display.set_mode((1280, 720))
        s = Session()
        d = Display(s, play, low=True)
        try:
            for k in [pg.K_F8, pg.K_F9]:
                d.event(pg.event.Event(pg.KEYDOWN, key=k))
            a = s.a
            for _ in range(3):
                d.draw(img)
            self.assertFalse(s.playing)
            self.assertEqual(a.fsm.state, 10)
            d.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=(640, 360)))
            self.assertEqual(a.fsm.state, 10)
            d.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=d.pixel(a.human)))
            self.assertTrue(s.playing)
            self.assertEqual(a.fsm.state, 2)
        finally:
            d.close()

    def test_partial_hold_default(self):
        a = Match(fixture=(0.61, 0, 0, 0))
        self.assertFalse(begin(a, trial=True))
        advance(a, 2000)
        self.assertEqual(a.reason, "stalled_goal")
        self.assertFalse(a.retry() or a.manual_restart())
        self.assertEqual(a.max_travel, 0)

    def test_controlled_clear(self):
        a = Match(shape="round", fixture=(0.61, 0.075, 0, 0))
        a.board.robot_score = a.board.player_score = 2
        advance(a, 2000)
        self.assertTrue(begin(a, trial=True))
        advance(a, 12000, lambda a: a.robot_serves)
        self.assertEqual(
            (a.rescues, a.robot_serves, a.board.robot_score, a.board.player_score),
            (1, 1, 2, 2),
        )
        self.assertFalse(a.goal_side or a.monitor.manual)

    def test_stop_during_recovery(self):
        a = Match(fixture=(-0.61, 0, 0, 0))
        advance(a, 2000)
        self.assertTrue(begin(a, trial=True))
        advance(a, 5000, lambda a: a.push > 0.05)
        self.assertGreater(a.push, 0.05)
        a.can_see = False
        t = a.d.time
        a.step()
        self.assertEqual(a.state, "HOLD")
        self.assertFalse(a.retry())
        self.assertEqual(t, a.d.time)
        self.assertFalse(any(a.d.ctrl))
        self.assertEqual(a.board.next_server, "player")

    def test_missing_permission(self):
        a = Match(fixture=(0.61, 0, 0, 0))
        advance(a, 2000)
        for key in ["healthy", "clear", "can_see", "axis_ok", "protection_ok"]:
            setattr(a, key, False)
            self.assertFalse(begin(a, trial=True))
            setattr(a, key, True)
        a.scan.enabled = False
        self.assertFalse(begin(a, trial=True))
        a.scan.enabled = True
        a.signal_override = (True, True)
        self.assertFalse(begin(a, trial=True))
        a.signal_override = None
        a.board.next_server = "player"
        self.assertFalse(begin(a, trial=True))
        a.board.next_server = "robot"
        a.board.robot_score = 3
        self.assertFalse(begin(a, trial=True))

    def test_resolved_placement(self):
        for side in (-1, 1):
            a = Match(fixture=(side * 0.45, 0, 0, 0))
            a.monitor.last_server = "robot" if side == 1 else "player"
            a.signal_override = (True, True)
            a.step()
            a.signal_override = None
            self.assertTrue(reconcile(a, Evidence(0, exhausted=True)))
            self.assertTrue(a.retry())
            self.assertTrue(a.first if side < 0 else a.state == "COUNTDOWN")
            self.assertEqual(
                (a.max_travel, a.board.next_server), (0, a.monitor.last_server)
            )

    def test_no_false_goal(self):
        a = Match(fixture=(0.61, 0, 0, 0))
        a.signal_override = (True, True)
        a.step()
        a.signal_override = None
        self.assertFalse(reconcile(a, Evidence(0, float("nan"), 1)))
        self.assertFalse(reconcile(a, Evidence(0, None, 1, exhausted=True)))
        self.assertFalse(reconcile(a, Evidence(0, 0, 1, float("nan"))))
        self.assertEqual(a.board.player_score, 0)

    def test_compact(self):
        pg.font.init()
        for s in [-1, 1]:
            base = Session(
                shape="round", shield=True, length_mm=50, bridge="damped", strategy="D"
            )
            self.assertEqual(base.a.c.drag, 0.18)
            a = Match(fixture=(s * 0.581, -s * 0.079, 2.4 * s, 0), **base.settings)
            advance(a, 15000, lambda a: a.first or a.robot_serves)
            self.assertTrue(a.first if s < 0 else a.robot_serves)
            self.assertEqual(
                (a.board.player_score, a.board.robot_score), (1, 0) if s > 0 else (0, 1)
            )
            self.assertFalse(a.emergency or a.monitor.interruptions)

    def test_recheck_stationary_scored(self):
        # Fault injection at a held goal edge, not a continuous shot.
        for sign in (-1, 1):
            a = Match(fixture=(sign * 0.619, 0, sign * 0.4, 0))
            advance(a, 20, lambda a: a.goal_t is not None)
            self.assertIsNotNone(a.goal_t)
            a.pos[:] = (sign * 0.617, 0, 0.009)
            a.vel[:] = 0
            mj.mj_forward(a.m, a.d)
            a.step()
            self.assertEqual(a.reason, "reflux_or_edge")
            self.assertTrue(a.retry())
            advance(a, 11000, lambda a: a.first or a.robot_serves)
            self.assertEqual(a.rescues, 1)
            self.assertTrue(a.first if sign < 0 else a.robot_serves)
            self.assertEqual(a.board.robot_score + a.board.player_score, 1)

    def test_fixture_click(self):
        pg.font.init()
        s = Session(
            challenge="edge-check",
            source="fixture",
            shape="round",
            shield=True,
            bridge="damped",
        )
        s.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=screen(*s.a.human)))
        s.advance(2100)
        self.assertEqual(s.a.reason, "stalled_goal")
        self.assertEqual(s.a.max_travel, 0)
        s.event(pg.event.Event(pg.KEYDOWN, key=pg.K_t))
        self.assertTrue(s.playing)
        s.advance(11000)
        # The operator must regain the human grip before a robot restart.
        self.assertEqual(
            (s.a.state, s.playing, s.a.robot_serves), ("COUNTDOWN", False, 0)
        )
        s.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=screen(*s.a.human)))
        s.advance(1300)
        self.assertEqual((s.a.robot_serves, s.a.rescues, s.a.monitor.manual), (1, 1, 0))
        self.assertFalse(s.a.stats()["unassisted_finish"])


class LinkedEvents(unittest.TestCase):
    """Injected external events. Don't count as autonomous match coverage."""

    def test_while_exit_pending(self):
        for winner in (False, True):
            a = Match(fixture=(0.2, 0, 0, 0))
            a.board.robot_score = 2 if winner else 1
            advance(a, 20)
            a.pos[1] = 0.31
            a.observe_goal()
            self.assertEqual(a.fsm.state, 11)
            self.assertFalse(reconcile(a, Evidence(0, a.d.time, 1)))
            self.assertTrue(reconcile(a, Evidence(0, 0.010, -1)))
            self.assertEqual(a.board.robot_score, 3 if winner else 2)
            self.assertFalse(reconcile(a, Evidence(0, 0.010, -1)))
            self.assertEqual(a.max_travel, 0)
            if winner:
                self.assertEqual(a.state, "END")
            else:
                a.step()
                self.assertEqual(a.state, "HOLD")
                self.assertFalse(a.started)

    def test_captured_without_goal(self):
        a = Match(fixture=(0.2, 0, 0, 0))
        advance(a, 20)
        a.pos[1] = 0.32
        a.observe_goal()
        self.assertTrue(reconcile(a, Evidence(0, captured=True)))
        self.assertEqual(
            (a.board.next_server, a.state, a.reason),
            ("robot", "HOLD", "placement_required"),
        )
        self.assertFalse(a.retry())

    def test_protection_interrupts(self):
        for phase in (
            "attack",
            "hit",
            "lost",
            "exit",
            "hold",
            "active",
            "serve",
            "end",
            "return",
            "wait",
        ):
            a = Match() if phase == "wait" else Match(fixture=(0.2, 0, 0, 0))
            if phase == "attack":
                a.log("guard_BLOCK")
            elif phase == "hit":
                a.log("robot_contact")
            elif phase == "lost":
                a.log("guard_BRAKE")
            elif phase == "exit":
                a.pos[1] = 0.31
                a.observe_goal()
            elif phase == "hold":
                a.goal_signals(True, True)
            elif phase in ("end", "return", "serve"):
                a = Match(fixture=(0.619, 0, 0.3, 0))
                if phase == "end":
                    a.board.player_score = 2
                advance(
                    a,
                    10000 if phase == "serve" else 30,
                    lambda m: m.state == "COUNTDOWN",
                )
            a.emergency_stop()
            self.assertEqual(a.fsm.state, 9)
            now = a.d.time
            a.step()
            self.assertEqual(now, a.d.time)
            self.assertFalse(any(a.d.ctrl))

    def test_serve_shift(self):
        a = Match(fixture=(0.619, 0, 0.3, 0))
        advance(a, 11000, lambda m: m.state == "STRIKE")
        self.assertEqual(a.state, "STRIKE")
        a.pos[1] = 0.01
        a.step()
        self.assertEqual(a.reason, "serve_unstable")
        self.assertEqual(a.board.next_server, "robot")
        self.assertIn("T41", [r[2] for r in a.transitions])

    def test_fault_signal_order(self):
        for mode in ("hit", "lost", "approach"):
            for event in ("exit", "conflict", "goal", "win", "stall"):
                if event == "stall" and mode == "lost":
                    continue
                a = Match(fixture=(0.2, 0, 0.1, 0))
                a.log(
                    {
                        "hit": "robot_contact",
                        "lost": "guard_BRAKE",
                        "approach": "guard_BLOCK",
                    }[mode]
                )
                if event == "conflict":
                    a.goal_signals(True, True)
                    self.assertEqual(a.fsm.state, 10)
                    self.assertFalse(a.board.winner)
                elif event == "exit":
                    a.pos[1] = 0.31
                    a.observe_goal()
                    self.assertEqual(a.fsm.state, 11)
                elif event == "stall":
                    a.monitor.stop(a, "stalled_field", "robot")
                    self.assertEqual(a.board.next_server, "robot")
                else:
                    if event == "win":
                        a.board.player_score = 2
                    a.pos[0] = 0.59
                    a.observe_goal()
                    a.pos[0] = 0.621
                    a.observe_goal()
                    self.assertEqual(a.fsm.state, 8 if event == "win" else 1)
                    self.assertEqual(a.goal_side, 1)
                self.assertEqual(a.max_travel, 0)

    def test_reacquire_and_goal(self):
        a = Match(fixture=(-0.18, 0, 0, 0))
        a.log("robot_contact")
        a.log("guard_BRAKE")
        self.assertEqual(a.fsm.state, 7)
        advance(a, 80)
        self.assertEqual(a.fsm.state, 4)
        a = Match(fixture=(0.59, 0, 0.6, 0))
        advance(a, 80, lambda m: m.pos[0] > 0.620001)
        a.signal_override = (True, True)
        a.step()
        self.assertEqual(a.fsm.state, 10)
        a.signal_override = None
        self.assertTrue(a.retry())
        self.assertEqual(a.board.player_score, 1)
        self.assertEqual(a.state, "SETTLE")

    def test_replay_new(self):
        pg.font.init()
        s = Session(challenge="post")
        s.a.board.player_score = 2
        advance(s.a, 800)
        self.assertTrue(s.a.board.winner)
        s.restart()
        self.assertIsNone(s.a.board.winner)
        self.assertEqual(s.a.transitions[0][2], "T08")


class AutomaticMouth(unittest.TestCase):
    def test_real_session_both_sides(self):
        pg.font.init()
        for side in (-1, 1):
            s = Session(
                shape="round", shield=True, bridge="damped", source="simulation"
            )
            a = s.a
            self.assertTrue(a.auto_edge)
            # Simulate a prior legal service, then inject only the stopped puck.
            a.first = False
            self.assertTrue(a.board.serve("player"))
            a.log("player_serve_contact")
            a.board.player_score = 2
            a.board.robot_score = 2
            a.pos[:] = (side * 0.61, 0.075, 0.009)
            mj.mj_forward(a.m, a.d)
            s.playing = True
            s.advance(1400)
            self.assertFalse(a.rescues or a.max_travel)
            s.advance(9500)
            self.assertEqual((a.board.player_score, a.board.robot_score), (2, 2))
            self.assertTrue(a.first if side < 0 else a.robot_serves == 1)
            self.assertEqual(
                (a.rescues, a.auto_edge_count, a.monitor.manual), (1, 1, 0)
            )
            self.assertEqual(a.monitor.interruptions, 0)
            self.assertLess(abs(a.push), 0.001)
            ev = [r[1] for r in a.events]
            self.assertLess(
                ev.index("dead_rally_confirmed"), ev.index("no_point_recovery_start")
            )
            self.assertLess(ev.index("RETRACT"), ev.index("READY"))
            if side < 0:
                self.assertFalse(s.playing)
                self.assertEqual(a.board.next_server, "player")

    def test_path_denied(self):
        for flag in ("can_see", "healthy", "clear"):
            a = Match(fixture=(0.61, 0, 0, 0), auto_edge=True)
            setattr(a, flag, False)
            advance(a, 2400)
            self.assertFalse(a.rescues or a.max_travel or a.retry())
            self.assertEqual(a.state, "HOLD")
            setattr(a, flag, True)
            self.assertTrue(a.retry())
            self.assertFalse(a.auto_edge_count)

    def test_moving_not_dead(self):
        a = Match(fixture=(0.61, 0, 0.001, 0), auto_edge=True)
        advance(a, 2000)
        self.assertTrue(a.board.rally_active)
        self.assertFalse(a.max_travel or a.rescues)

    def test_auto_fixture(self):
        pg.font.init()
        s = Session(
            challenge="edge-auto",
            source="fixture",
            shape="round",
            shield=True,
            bridge="damped",
        )
        s.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=screen(*s.a.human)))
        s.advance(11000)
        self.assertEqual((s.a.robot_serves, s.a.rescues, s.a.monitor.manual), (1, 1, 0))
