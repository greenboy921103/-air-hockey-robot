"""Visible input and rendering regression tests. Must run with a working GL backend."""

import unittest
from unittest.mock import patch
import contextlib, io
from view_check import play, pg, Display, Session, W, H, key, click, move, frame, np
from airhockey.control.rally import Rally


class Views(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pg.display.init()
        pg.font.init()
        play.face.cache_clear()
        cls.img = pg.display.set_mode((W, H))
        cls.s = Session()
        cls.d = Display(cls.s, play, low=True)

    @classmethod
    def tearDownClass(cls):
        cls.d.close()
        pg.display.quit()
        play.face.cache_clear()
        pg.font.quit()

    def setUp(self):
        self.d.set_mode("3d")
        key(self.d, pg.K_r)
        frame(self.d, self.img)
        self.d.view.visible = True

    def test_projection_and_rendered_surface(self):
        for i in range(3):
            if i:
                key(self.d, pg.K_c)
            frame(self.d, self.img)
            for p in ((-0.52, 0.0), (-0.55, 0.255), (-0.04, -0.255)):
                u = self.d.pixel(p)
                self.assertTrue(self.d.viewport.collidepoint(*u))
                np.testing.assert_allclose(self.d.point(u), p, atol=1e-7)
            x, y = map(round, self.d.pixel(self.s.a.human, 0.065))
            r, g, b, *_ = self.img.get_at((x, y))
            self.assertGreater(b, r + 30)

    def test_3d_click_and_strike(self):
        click(self.d, self.d.pixel(self.s.a.human))
        self.assertTrue(self.s.playing)
        self.s.advance(300)
        self.assertEqual(self.s.a.player_hits, 0)
        move(self.d, self.d.pixel((-0.36, 0.0)))
        self.s.advance(250)
        move(self.d, self.d.pixel((-0.52, 0.0)))
        self.s.advance(3200)
        self.assertGreaterEqual(self.s.a.rallies, 1)

    def test_camera_stops_motion(self):
        d = self.d
        click(d, d.pixel(self.s.a.human))
        self.s.advance(50)
        before = self.s.a.d.qpos.copy()
        for button in (3, 2):
            d.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=button, pos=(525, 330)))
            d.event(pg.event.Event(pg.MOUSEMOTION, rel=(54, 14), pos=(579, 344)))
            d.event(pg.event.Event(pg.MOUSEBUTTONUP, button=button, pos=(579, 344)))
        d.event(pg.event.Event(pg.MOUSEWHEEL, y=1))
        self.assertTrue(self.s.paused)
        self.s.advance(300)
        frame(d, self.img)
        np.testing.assert_array_equal(self.s.a.d.qpos, before)
        key(d, pg.K_f)
        frame(d, self.img)
        click(d, d.pixel(self.s.a.human))
        self.assertTrue(self.s.playing)
        d.event(pg.event.Event(pg.WINDOWFOCUSLOST))
        self.assertFalse(self.s.playing)

    def test_switch_keeps_state(self):
        d = self.d
        a = self.s.a
        click(d, d.pixel(a.human))
        self.s.advance(40)
        for k in [pg.K_3, pg.K_2, pg.K_1]:
            key(d, k)
            frame(d, self.img)
            self.assertIs(self.s.a, a)
            self.assertTrue(self.s.paused)
            click(d, d.pixel(a.human))
            self.assertTrue(self.s.playing)
        self.assertAlmostEqual(a.d.time, 0.04)
        key(d, pg.K_g)
        self.assertFalse(d.view.visible)
        frame(d, self.img)
        self.assertEqual(d.view.opt.geomgroup[3], 0)
        self.assertEqual(a.m.geom("beam").group[0], 3)
        key(d, pg.K_g)
        key(d, pg.K_r)
        self.assertIsNot(a, self.s.a)
        frame(d, self.img)

    def test_split_return(self):
        self.s.a = Rally(fixture=(0.58, 0.05, 0.50, 0.0))
        self.d.set_mode("dual")
        frame(self.d, self.img)
        click(self.d, self.d.pixel(self.s.a.human))
        for i in range(14):
            self.s.advance(1000)
            frame(self.d, self.img)
            if self.s.a.finished:
                break
        self.assertEqual(self.s.a.state, "READY")
        self.assertEqual(self.s.a.board.player_score, 1)

    def test_fallback(self):
        with patch("airhockey.io.live.View", side_effect=RuntimeError("mock unavailable")):
            d = Display(Session(), play)
            with contextlib.redirect_stderr(io.StringIO()):
                d.draw(self.img)
            self.assertTrue(d.err)
            self.assertEqual(d.mode, "2d")
            click(d, d.pixel(d.s.a.human))
            self.assertTrue(d.s.playing)
            d.close()
