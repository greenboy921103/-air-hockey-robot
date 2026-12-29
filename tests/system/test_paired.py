import unittest, tempfile, csv, json, zipfile, io
from pathlib import Path
from airhockey import run as play
from airhockey.run import pg, Session, screen, Display
from airhockey.logging.recording import Recorder
from archive import video_check
from collect_games import locate, choose, build, summary


class Paired(unittest.TestCase):
    def setUp(self):
        pg.font.init()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.s = Session(root=self.root / "runs/play", source="interactive")
        self.addCleanup(self.s.log.close)
        self.click = pg.event.Event(
            pg.MOUSEBUTTONDOWN, button=1, pos=screen(*self.s.a.human)
        )
        self.s.event(self.click)
        self.s.advance(12)

    def test_causes_and_resume(self):
        s = self.s
        for key, name in [
            (pg.WINDOWLEAVE, "cursor"),
            (pg.WINDOWFOCUSLOST, "focus"),
            (pg.WINDOWMINIMIZED, "minimize"),
            (pg.KEYDOWN, "space"),
        ]:
            s.event(pg.event.Event(key, key=pg.K_SPACE))
            self.assertEqual(s.pause_cause, name)
            self.assertFalse(s.playing)
            self.assertEqual(summary(s.log.p)[0]["last_pause_cause"], name)
            s.event(self.click)
            self.assertTrue(s.playing)
        s.frame_time(251, True)
        self.assertFalse(s.playing)
        self.assertEqual(s.pause_cause, "lag")
        self.assertEqual(s.a.board.player_score, 0)
        self.assertEqual(s.a.board.robot_score, 0)

    def test_view_change(self):
        d = Display(self.s, play, "2d")
        d.set_mode("dual")
        self.assertEqual(self.s.pause_cause, "view")
        self.assertFalse(self.s.playing)
        self.assertTrue(self.s.paused)

    def test_frame_on_paused_clock(self):
        s = self.s
        surface = pg.Surface((1280, 720))
        r = Recorder()
        try:
            for key in (True, False, False, False, True):
                r.capture(surface, s.log.p, s.a, ui_state=key)
        finally:
            r.close()
        self.assertEqual(video_check(s.log.p / "play.avi"), 3)

    def test_collect_mixed(self):
        s = self.s
        s.pause("space")
        s.log.close()
        files = s.log.p
        backup = (files / "events.csv").read_bytes()
        (files / "other.py").write_text("private")
        (files / "play.avi").write_bytes(b"video")
        other = files.parent / "20010101-010101-111111"
        other.mkdir()
        (other / "result.json").write_text("{")
        (other / "trace.csv").write_text("data")
        (other / "outside").mkdir()
        folders = locate(self.root)
        self.assertEqual(folders, locate(files.parent))
        self.assertEqual(len(folders), 2)
        dest = self.root / "z.zip"
        self.assertEqual(build(folders + [other], dest), 2)
        with zipfile.ZipFile(dest) as z:
            data = list(
                csv.DictReader(io.StringIO(z.read("index.csv").decode("utf-8-sig")))
            )
            self.assertEqual(
                [a["category"] for a in data], ["unfinished", "incomplete"]
            )
            self.assertFalse(any(n.endswith((".avi", ".py")) for n in z.namelist()))
            self.assertEqual(z.read(files.name + "/events.csv"), backup)
        with self.assertRaises(FileExistsError):
            build(folders, dest)
        build([files], self.root / "video.zip", True)
        with zipfile.ZipFile(self.root / "video.zip") as z:
            self.assertEqual(z.read(files.name + "/play.avi"), b"video")
        self.assertEqual((files / "events.csv").read_bytes(), backup)

    def test_choice(self):
        self.assertEqual(choose("1 2,0,1", 4), [0, 1, 2])
        self.assertEqual(choose("", 3), [0, 1, 2])
        for text in ["-1", "4", "abc", ","]:
            with self.assertRaises(ValueError):
                choose(text, 4)

    def test_old_record_kind(self):
        p = self.s.log.p
        self.s.log.close()
        for state, kind in [
            ("SETTLE", "unfinished"),
            ("PUSH", "unfinished"),
            ("HOLD", "held"),
            ("END", "ended"),
        ]:
            (p / "result.json").write_text(
                json.dumps(dict(state=state, source="interactive", profile="full-1.1"))
            )
            self.assertEqual(summary(p)[0]["category"], kind)
        (p / "result.json").write_text(
            json.dumps(dict(state="END", source="simulation"))
        )
        self.assertEqual(summary(p)[0]["category"], "fixture")
