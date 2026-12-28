"""Check the live path, preserving the original single-goal fixture tests."""

import unittest
from airhockey import run as play
from airhockey.run import Display, Session, pg
from airhockey.decision.match import Match
from serve_check import FIX
from view_check import key, click, frame


class Serve(unittest.TestCase):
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

    def ready(self, a):
        for i in range(13000):
            a.step()
            if a.state == "COUNTDOWN" or a.finished:
                break
        self.assertEqual(a.state, "COUNTDOWN")
        self.assertFalse(a.board.rally_active)
        self.assertEqual(a.board.next_server, "robot")
        self.assertTrue(a.serve_safe())
        self.assertEqual(a.robot_serves, 0)

    def test_real_contact(self):
        a = Match(fixture=FIX)
        self.ready(a)
        data = a.d
        for i in range(4200):
            a.step()
            if i < 980:
                self.assertFalse(a.board.rally_active)
            if a.player_hits:
                break
        self.assertIs(data, a.d)
        self.assertEqual(a.robot_serves, 1)
        self.assertEqual(a.serve_crossings, 1)
        self.assertEqual(a.player_hits, 1)
        self.assertEqual(a.valid_returns, 0)
        self.assertEqual(a.state, "SHOT")
        self.assertTrue(a.board.rally_active)
        self.assertEqual(a.board.player_score, 1)
        self.assertIsNone(a.board.next_server)

    def test_failure_stays_stopped(self):
        a = Match(fixture=FIX)
        self.ready(a)
        a.clear = False
        a.step()
        self.assertTrue(a.finished)
        self.assertEqual(a.state, "HOLD")
        t = a.d.time
        a.step()
        self.assertEqual(a.d.time, t)
        self.assertEqual(a.robot_serves, 0)
        self.assertEqual(a.board.player_score, 1)
        self.assertEqual(a.board.next_server, "robot")

    def test_forbidden_states(self):
        for attr, value in [("can_see", False), ("healthy", False), ("btarget", 0.002)]:
            a = Match(fixture=FIX)
            for i in range(100):
                a.step()
            a.change("COUNTDOWN")
            setattr(a, attr, value)
            a.step()
            self.assertEqual(a.state, "HOLD")
            self.assertEqual(a.robot_serves, 0)
        a = Match(fixture=FIX)
        for i in range(100):
            a.step()
        a.change("COUNTDOWN")
        a.board.next_server = "player"
        a.step()
        self.assertEqual(a.state, "HOLD")
        self.assertEqual(a.robot_serves, 0)

    def test_slow_frame_and_focus(self):
        s = Session(serve_test=True)
        s.playing = True
        s.advance(3439)
        self.assertEqual(s.a.state, "PUSH")
        s.frame_time(400, True)
        self.assertTrue(s.playing)
        self.assertAlmostEqual(s.a.d.time, 3.489)
        s.event(pg.event.Event(pg.WINDOWFOCUSLOST))
        s.frame_time(400, True)
        self.assertFalse(s.playing)
        self.assertAlmostEqual(s.a.d.time, 3.489)
        s.restart()
        s.playing = True
        s.frame_time(400, True)
        self.assertFalse(s.playing)
        self.assertEqual(s.a.d.time, 0.0)

    def test_game_point(self):
        a = Match(fixture=FIX)
        a.board.player_score = 2
        a.board.robot_score = 2
        for i in range(500):
            a.step()
        self.assertEqual(a.state, "END")
        self.assertEqual(a.board.winner, "player")
        self.assertIsNone(a.board.next_server)
        self.assertEqual(a.robot_serves, 0)
        self.assertFalse(a.started)

    def test_rebind_after_camera(self):
        s = Session(serve_test=True)
        self.assertIsInstance(s.a, Match)
        self.assertEqual(s.a.fixture, FIX)
        d = Display(s, play, low=True)
        try:
            frame(d, self.img)
            click(d, d.pixel(s.a.human))
            s.advance(1500)
            key(d, pg.K_3)
            s.advance(10000)
            self.assertTrue(s.paused)
            self.assertEqual(s.a.state, "COUNTDOWN")
            t = s.a.d.time
            s.advance(3000)
            self.assertEqual(s.a.d.time, t)
            frame(d, self.img)
            click(d, d.pixel(s.a.human))
            s.advance(1500)
            self.assertEqual(s.a.state, "SHOT")
            self.assertTrue(s.playing)
            self.assertEqual(s.a.robot_serves, 1)
            self.assertIsNotNone(d.grab)
        finally:
            d.close()

    def test_both_goals_then_regrip(self):
        from view_check import move

        for mode, view in zip("ABC", ("dual", "2d", "3d")):
            with self.subTest(mode=mode, view=view):
                s = Session(mode, serve_test=True)
                d = Display(s, play, mode=view, low=True)
                a = s.a
                try:
                    d.draw(self.img)
                    click(d, d.pixel(a.human))
                    move(d, d.pixel((-0.52, 0.15)))
                    s.advance(12700)
                    self.assertTrue(a.left_return)
                    self.assertEqual(
                        (a.board.player_score, a.board.robot_score), (1, 1)
                    )
                    key(d, pg.K_SPACE)
                    d.draw(self.img)
                    click(d, d.pixel(a.human))
                    before = a.mouse.copy()
                    move(d, d.pixel((-0.04, 0.24)))
                    self.assertEqual(tuple(a.mouse), tuple(before))
                    s.advance(11000)
                    self.assertFalse(s.playing)
                    self.assertTrue(s.rebind)
                    self.assertTrue(a.first)
                    self.assertEqual(a.player_hits, 0)
                    self.assertEqual(a.robot_serves, 1)
                    self.assertEqual(a.valid_returns, 0)
                    self.assertFalse(a.board.rally_active)
                    self.assertEqual(a.board.next_server, "player")
                    t = a.d.time
                    d.draw(self.img)
                    self.assertFalse(d.err)
                    move(d, d.pixel((-0.2, 0.04)))
                    click(d, d.pixel((-0.2, 0.04)))
                    s.advance(500)
                    self.assertEqual(a.d.time, t)
                    click(d, d.pixel(a.human))
                    self.assertTrue(s.playing)
                    s.advance(300)
                    self.assertEqual(a.player_serves, 0)
                    move(d, d.pixel((-0.36, 0)))
                    s.advance(250)
                    self.assertEqual(a.player_serves, 1)
                    self.assertTrue(a.board.rally_active)
                    self.assertEqual(
                        (a.board.player_score, a.board.robot_score), (1, 1)
                    )
                finally:
                    d.close()
