"""Physical serve regression. No resetting a puck between a goal and its next rally."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import argparse, subprocess, csv
from pathlib import Path
from airhockey import run as play
from airhockey.run import pg, Display, Session
from airhockey.decision.match import Match
from airhockey.control.rally import Rally
from airhockey.logging.trace import Log

FIX = (0.58, 0.05, 0.5, 0.0)


def demo(out, movie=None):
    pg.font.init()
    pg.display.init()
    img = pg.display.set_mode((1280, 720))
    out.mkdir(parents=True, exist_ok=False)
    s = Session()
    s.a = Rally(fixture=FIX)
    s.playing = True
    s.advance(15000)
    before = s.a.d.time
    s.advance(5000)
    assert not s.playing and s.a.state == "READY" and before == s.a.d.time
    (out / "v03.txt").write_text(
        f"Reference Rally: READY, time={before:.3f}, after advance(5000)={s.a.d.time:.3f}, playing={s.playing}, {s.a.board}",
        encoding="utf-8",
    )
    rows = []
    for mode in ("C", "B", "A"):
        for defend in (True, False):
            label = mode + ("_receive" if defend else "_miss")
            s = Session(mode)
            a = s.a = Match(mode, fixture=FIX)
            d = Display(s, play)
            s.log = Log(a, out / label)
            s.playing = True
            if not defend:
                a.aim(-0.52, 0.15)
            enc = None
            if movie and label == "C_receive":
                enc = subprocess.Popen(
                    [
                        "ffmpeg",
                        "-n",
                        "-v",
                        "error",
                        "-f",
                        "rawvideo",
                        "-pix_fmt",
                        "rgb24",
                        "-s",
                        "1280x720",
                        "-r",
                        "25",
                        "-i",
                        "-",
                        "-c:v",
                        "libx264",
                        "-threads",
                        "3",
                        "-crf",
                        "16",
                        "-pix_fmt",
                        "yuv420p",
                        "-movflags",
                        "+faststart",
                        str(movie),
                    ],
                    stdin=subprocess.PIPE,
                )
            try:
                for i in range(325):
                    if enc:
                        d.draw(img, f"로봇 실점 시험    /    {a.d.time:.2f} s")
                        assert not d.err
                        enc.stdin.write(pg.image.tobytes(img, "RGB"))
                    s.advance(40)
                    if not s.playing:
                        break
            finally:
                if enc:
                    enc.stdin.close()
                    if enc.wait():
                        raise RuntimeError("Video export failed")
                d.close()
                s.log.close()
            row = {"case": label, **a.stats()}
            for ev in [
                "SETTLE",
                "READY",
                "COUNTDOWN",
                "STRIKE",
                "robot_serve_contact",
                "serve_crossed",
                "human_contact",
            ]:
                row[ev] = next((e[0] for e in a.events if e[1] == ev), None)
            assert (
                row["robot_serves"] == row["serve_crossings"] == 1
                and a.valid_returns == 0
            )
            assert row["points_player"] == 1 and row["points_robot"] == int(not defend)
            assert (
                row["READY"]
                < row["STRIKE"]
                < row["robot_serve_contact"]
                < row["serve_crossed"]
            )
            assert (a.player_hits > 0) == defend
            rows.append(row)
            print(
                label,
                row["state"],
                row["robot_serve_contact"],
                row["serve_crossed"],
                row["human_contact"],
                flush=True,
            )
    with (out / "summary.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    pg.quit()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    p.add_argument("--movie", type=Path)
    args = p.parse_args()
    demo(args.out, args.movie)
