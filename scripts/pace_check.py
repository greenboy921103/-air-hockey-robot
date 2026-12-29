"""Reproducible single-puck trials. All motion after setup uses motors and contacts."""

import csv, math, sys
from pathlib import Path
from airhockey.decision.match import Match
from airhockey.logging.trace import Log

CASES = {
    "mouse": None,
    "serve": None,
    "slow": (0.15, 0, 0.2, 0),
    "diagonal": (0.15, 0.045, 0.22, 0.08),
    "late": (0.435, 0, 0.26, 0),
    "late_soft": (0.45, 0, 0.14, 0),
    "drifting": (0.35, 0.02, -0.125, 0),
    "fast": (0.15, 0, 0.8, 0),
    "bank": (0.15, 0.20, 0.5, 0.35),
    "mirror": (0.15, -0.20, 0.5, -0.35),
    "still_center": (0.25, 0, 0, 0),
    "still_left": (0.19, -0.14, 0, 0),
    "still_right": (0.19, 0.14, 0, 0),
}


def trial(name, fx, folder=None, classic=False):
    a = Match(fixture=fx, **({"classic": True} if classic else {}))
    log = (
        Log(a, folder / name)
        if folder and name in ("slow", "late", "serve", "mouse")
        else None
    )
    if name == "mouse":
        a.aim(-0.52, 0.18)
    if name == "serve":
        a.aim(-0.36, 0)
    acts = {}
    maxx = 0.52
    cross = spd = respond = None
    contacts = []
    last_hit = -1
    try:
        for _ in range(6000):
            a.step()
            t = round(a.d.time, 4)
            k = a.guard.intent
            acts.setdefault(k, t)
            if "robot" in a.contacts:
                if t - last_hit > 0.035:
                    contacts.append(t)
                last_hit = t
            if not contacts:
                maxx = max(maxx, a.pad[0])
            if name == "mouse":
                if respond is None and a.human[1] >= 0.162:
                    respond = t
                if t >= 0.5:
                    break
            elif (name == "serve" and a.pos[0] > 0) or (contacts and a.pos[0] < 0):
                cross = t
                spd = round(math.hypot(*a.vel[:2]), 4)
                break
            if a.finished or a.goal_side:
                break
    finally:
        if log:
            log.close()
    return dict(
        case=name,
        mouse90_s=respond,
        back_mm=round((maxx - 0.52) * 1000, 2),
        strike_s=acts.get("SWING"),
        follow_s=acts.get("CHASE", acts.get("NUDGE")),
        contact_s=contacts[0] if contacts else None,
        again_s=contacts[1] if len(contacts) > 1 else None,
        across_s=cross,
        speed_mps=spd,
        brake_mm=round(1000 * a.min_brake, 3),
        margin_mm=round(1000 * min(a.min_margin), 3),
        wall=a.wall_steps,
        warnings=int(sum(a.d.warning.number)),
        state=a.state,
    )


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=False)
    with (folder / "summary.csv").open("w", encoding="utf-8-sig", newline="") as f:
        for i, (name, fx) in enumerate(CASES.items()):
            row = trial(name, fx, folder, "--classic" in sys.argv)
            if not i:
                out = csv.DictWriter(f, fieldnames=row)
                out.writeheader()
            out.writerow(row)
            f.flush()
            print(*row.values(), flush=True)
