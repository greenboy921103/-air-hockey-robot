"""Reproduce screen-space shots, then compare controls at identical world targets."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import sys, csv, argparse, math
from pathlib import Path
import numpy as np
from airhockey import run as play
from airhockey.run import Session, Display, pg, W, H, world, screen


def key(d, k):
    d.event(pg.event.Event(pg.KEYDOWN, key=k))


def click(d, p):
    d.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=tuple(map(round, p))))


def move(d, p):
    d.event(pg.event.Event(pg.MOUSEMOTION, pos=tuple(map(round, p)), rel=(0, 0)))


def frame(d, img):
    a = d.s.a
    state = (
        a.d.time,
        a.d.qpos.copy(),
        a.d.qvel.copy(),
        a.d.ctrl.copy(),
        a.d.qacc_warmstart.copy(),
    )
    d.draw(img)
    assert not d.err and a.d.time == state[0]
    assert all(
        np.array_equal(x, y)
        for x, y in zip(state[1:], (a.d.qpos, a.d.qvel, a.d.ctrl, a.d.qacc_warmstart))
    )
    if d.mode != "2d":
        assert np.array_equal(d.view.d.qpos, a.d.qpos) and d.view.d.time == a.d.time


def shot(d, img, mode, off, exact):
    d.s.restart()
    d.set_mode(mode)
    frame(d, img)
    s = d.s
    p0 = d.pixel(s.a.human)
    click(d, p0)
    assert s.playing
    positions = []
    for t in range(0, 5000, 10):
        if t in (300, 550):
            pos = world((381, 354 - off)) if t == 300 else (-0.52, 0)
            if exact:
                s.a.aim(*pos)
            else:
                move(d, d.pixel(pos))
            if t == 300:
                target = s.a.mouse.copy()
        s.advance(10)
        if t % 200 == 0 or t == 4990:
            frame(d, img)
        positions.append(s.a.d.qpos.copy())
    events = {
        k: next((e[0] for e in s.a.events if e[1] == k), None)
        for k in (
            "human_contact",
            "bank_contact",
            "robot_contact",
            "valid_return",
            "human_rehit",
        )
    }
    row = dict(
        input="world" if exact else "pixel",
        mode=mode,
        shot="bank" if off else "straight",
        x_mm=target[0] * 1000,
        y_mm=target[1] * 1000,
        **events,
    )
    return row, np.array(positions), s.a.events


def run(out):
    pg.display.init()
    pg.font.init()
    img = pg.display.set_mode((W, H))
    d = Display(Session(), play)
    rows = []
    try:
        for exact in [False, True]:
            for off in (0, -30):
                for mode in ("2d", "3d", "dual"):
                    row, path, events = shot(d, img, mode, off, exact)
                    if mode == "2d":
                        ref, refevents = path, events
                    row["max_qpos_delta"] = abs(path - ref).max()
                    row["same_events"] = events == refevents
                    if exact:
                        assert row["max_qpos_delta"] == 0 and row["same_events"]
                    rows.append(row)
                    print(row, flush=True)
        with out.open("x", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    finally:
        d.close()
        pg.quit()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    run(p.parse_args().out)
