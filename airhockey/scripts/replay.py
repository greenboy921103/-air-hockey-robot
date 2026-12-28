"""Non-human, real mouse event handler. No score/puck/body writes, no silent recovery."""

from pathlib import Path
import sys, time, json, math
from airhockey.run import Session, screen, pg, CX, CY, S
from airhockey.logging.trace import Log



def move(s, x, y):
    # synthetic subpixel motion for identical input independent of viewport scale
    s.event(pg.event.Event(pg.MOUSEMOTION, pos=(CX + S * x, CY - S * y)))


def game(item):
    idx, k, st, style, level, folder, *assisted = item
    chasing = bool(assisted and assisted[0])
    extra = 0
    next_hit = 0
    phase = 0
    ty = 0
    s = Session(
        shape=k, strategy=st, style=style, level=level, bridge="damped", shield=True
    )
    a = s.a
    if folder:
        s.log = Log(a, Path(folder) / str(idx))
    begin = time.perf_counter()
    serving = 0
    evasive = False
    switches = 0
    last_robot = 0
    while a.d.time < (160 if chasing else 80) and not a.finished and not a.emergency:
        if not s.playing:
            if not a.first:
                break
            s.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=screen(*a.human)))
            if not s.playing:
                break
            serving += 1
            if serving == 1 and idx % 3 == 0:
                move(s, -0.558, 0)
                s.advance(300)
                move(s, -0.12, 0.03 if idx % 2 else -0.03)
            else:
                s.advance(300)
                s.event(pg.event.Event(pg.MOUSEMOTION, pos=(381, 354)))
            s.advance(250)
            evasive = idx % 3 != 1 or serving > 1
            move(s, -0.52, 0.18 if evasive else 0)
        if a.robot_serves != last_robot:
            last_robot = a.robot_serves
            move(s, -0.52, 0.18)
        if not evasive and a.rallies:
            evasive = True
            move(s, -0.52, 0.18)
        if not s.playing:
            continue
        if chasing:
            t = a.d.time
            x, y, _ = a.pos
            if a.state != "SHOT" or a.first:
                phase = 0
            elif t >= next_hit:
                if phase == 1:
                    move(s, -0.041, ty * 0.92)
                    phase = 2
                    next_hit = t + 0.5
                elif phase == 2:
                    move(s, -0.52, 0.18)
                    phase = 0
                    next_hit = t + 0.8
                elif x < -0.01 and math.hypot(*a.vel[:2]) < 0.10:
                    # synthetic player only, never passed to robot
                    ty = y
                    move(s, max(-0.54, x - 0.12), y)
                    extra += 1
                    phase = 1
                    next_hit = t + 0.65
        s.advance(50)
    elapsed = time.perf_counter() - begin
    if s.log:
        s.log.close()
    stt = a.stats()
    result = dict(
        trial=idx,
        extra=extra,
        shape=k,
        strategy=st,
        style=style,
        level=level,
        script=idx % 3,
        player=a.board.player_score,
        robot=a.board.robot_score,
        state=a.state,
        reason=a.reason,
        winner=a.board.winner,
        serves_h=a.player_serves,
        serves_r=a.robot_serves,
        returns=a.valid_returns,
        rehits=a.rallies,
        manual=a.monitor.manual,
        hold=a.monitor.interruptions,
        warnings=stt["warnings"],
        walls=a.wall_steps,
        clear_mm=min(stt["robot_margin_mm"], stt["human_margin_mm"]),
        stop_mm=stt["stop_margin_mm"],
        sim_s=round(a.d.time, 4),
        elapsed=round(elapsed, 4),
        source=a.source,
    )
    if a.finished:
        s.restart()
        assert (
            s.a.first
            and s.a.board.next_server == "player"
            and not (s.a.board.player_score + s.a.board.robot_score)
        )
    return result





def worker(item):
    if not pg.font.get_init():
        pg.display.init()
        pg.font.init()
        pg.display.set_mode((1280, 720))
    return game(item)
