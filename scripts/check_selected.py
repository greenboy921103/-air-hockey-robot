"""Compare the selected two-view model with the day-7 reference scenarios."""

import csv

import mujoco as mj
from compare_sensors import HEADER, OUT, ROOT, SHOTS, SWEEPS, TRACE, one


def main():
    m = mj.MjModel.from_xml_path(str(ROOT / "models/air_hockey_v2_dual.xml"))
    cases = {
        "P1": (0.3, -0.15, 0.0, 2.5),
        "P2": (0.3, 0.0, 0.0, 2.5),
        "P3": (0.3, 0.15, 0.0, 2.5),
        "serve": (0.45, 0.0, 0.0, 2.5),
        "blind": SWEEPS["blind"],
        **{k: SHOTS[k] for k in ("pass", "primary_loss", "all_loss")},
    }
    with (
        mj.Renderer(m, 360, 640) as r,
        (OUT / f"selected-{mj.__version__}.csv").open("w", newline="") as f,
        (OUT / f"selected-{mj.__version__}-frames.csv").open("w", newline="") as frames,
    ):
        log = csv.writer(frames)
        log.writerow(TRACE)
        summary = csv.writer(f)
        summary.writerow(HEADER)
        for name, params in cases.items():
            row = one(m, r, "tuned60", name, params, log)
            summary.writerow(row)
            record = dict(zip(HEADER, row))
            print(
                name, record["used"], record["contact_s"], record["cross_s"], flush=True
            )
            if name in ("P1", "P2", "P3", "serve", "pass"):
                assert record["cross_s"] and record["contact_s"] < record["cross_s"]


if __name__ == "__main__":
    main()
