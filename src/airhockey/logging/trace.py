"""Local per-game event and motion records."""
import csv, json, sys
from pathlib import Path
import numpy as np
import mujoco as mj
class Log:
    def __init__(self, a, folder, detailed=False):
        self.a = a
        self.p = Path(folder)
        self.p.mkdir(parents=True, exist_ok=False)
        self.f = (self.p / "trace.csv").open("w", encoding="utf-8-sig", newline="")
        a.trace = csv.writer(self.f)
        a.detailed = detailed
        a.trace.writerow(
            (
                "t state intent observed_at est_x est_y est_vx est_vy eta predicted_y bounces raw_x raw_y "
                "target_x target_y wish_vx wish_vy cmd_vx cmd_vy cmd_acc actual_x actual_y actual_vx actual_vy stop_x stop_y "
                "mouse_x mouse_y player_target_x player_target_y player_x player_y human_margin robot_margin puck_x puck_y puck_z "
                "vx vy vz force_x force_y force_blade force_hx force_hy force_left_blade right_travel left_travel previous_applied_x previous_applied_y ncon contacts returns sample_time outlook forecast_s predicted_bounces brake_curve brake_human"
            ).split()
        )

    def close(self):
        if self.f.closed:
            return
        self.f.close()
        self.a.trace = None
        self.snapshot()

    def snapshot(self):
        if not self.f.closed:
            self.f.flush()
        a = self.a
        if hasattr(a, "transitions"):
            for name, fields, rows in [
                (
                    "transitions",
                    "t rally rule previous event next player robot server manual",
                    a.transitions,
                ),
                (
                    "signals",
                    "t rally player_end robot_end player robot server kind recorded_at",
                    a.raw_signals,
                ),
            ]:
                with (self.p / (name + ".csv")).open(
                    "w", encoding="utf-8-sig", newline=""
                ) as out:
                    writer = csv.writer(out)
                    writer.writerow(fields.split())
                    writer.writerows(rows)
        with (self.p / "events.csv").open("w", encoding="utf-8-sig", newline="") as f:
            out = csv.writer(f)
            out.writerow("t event state x y z blade".split())
            out.writerows(a.events)
        (self.p / "result.json").write_text(
            json.dumps(
                dict(
                    **a.stats(),
                    mode=a.c.mode,
                    fixture=a.fixture,
                    mujoco=mj.__version__,
                    python=sys.version,
                    numpy=np.__version__,
                ),
                indent=2,
            ),
            encoding="utf-8",
        )
