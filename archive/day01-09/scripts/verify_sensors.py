"""Audit day-7 CSV measurements independently of the renderer. Standard library only."""

import csv
from collections import defaultdict
from math import hypot
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "results" / "sensors"
FILES = [
    "top30",
    "top60",
    "top120",
    "low60",
    "high60",
    "end60",
    "dual60",
    "tuned60",
    "range-control",
]
SWEEPS = ["blind", "near", "moving"]
CASES = (
    SWEEPS
    + ["pass", "primary_loss", "all_loss"]
    + [f"r10_{v}_{y}" for v in (0.5, 1.0, 1.5) for y in (-60, 0, 60)]
)


def read(name):
    with (OUT / (name + ".csv")).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def verify():
    data = {}
    rows = []
    positions = {}
    for file in FILES:
        trace = defaultdict(list)
        for r in read(file + "-frames"):
            trace[r["config"], r["case"]].append(r)
        for row in read(file):
            config = row["config"]
            case = row["case"]
            key = config, case
            assert key not in data
            f = trace.pop(key)
            assert len(f) == int(row["frames"]) and f
            fps = int(row["fps"])
            drop = longest = errors20 = fallback = 0
            err = []
            for i, r in enumerate(f):
                assert (
                    int(r["frame"]) == i
                    and abs(float(r["time_s"]) - i / fps) <= 0.001001
                )
                assert abs(float(r["due_s"]) - float(r["time_s"]) - 1 / 60) < 0.002001
                assert bool(int(r["injected"])) == (
                    case in ("primary_loss", "all_loss")
                    and 0.2 <= float(r["time_s"]) < 0.4
                )
                if r["injected"] == "1":
                    if case == "all_loss" or int(row["cameras"]) < 2:
                        assert not r["source"]
                    elif r["source"]:
                        assert r["source"] == "end"
                if r["rgb_x_mm"]:
                    drop = 0
                    err.append(
                        hypot(
                            *[
                                float(r[f"true_{k}_mm"]) - float(r[f"rgb_{k}_mm"])
                                for k in "xy"
                            ]
                        )
                    )
                    errors20 += int(err[-1] > 20)
                    if r["source"] == "end" and int(row["cameras"]) == 2:
                        fallback += 1
                else:
                    drop += 1
                    longest = max(longest, drop)
                if case in SWEEPS:
                    t = (case, r["time_s"])
                    state = [
                        r[k] for k in ("true_x_mm", "true_y_mm", "pad_x_mm", "pad_y_mm")
                    ]
                    assert positions.setdefault(t, state) == state, (key, t)
            assert longest == int(row["max_gap_frames"]) and len(err) == int(
                row["used"]
            )
            assert errors20 == int(row["over20_mm"]) and fallback == int(
                row["fallback_used"]
            )
            if err:
                assert abs(sum(err) / len(err) - float(row["mean_mm"])) < 0.002
                assert abs(max(err) - float(row["max_mm"])) < 0.002
            if row["cross_s"]:
                assert 0 < float(row["contact_s"]) < float(row["cross_s"])
            assert float(row["max_cmd_mps"]) <= 1 and float(row["max_cmd_mps2"]) <= 3
            missed = worst = 0
            for r in f:
                valid = (
                    bool(r["rgb_x_mm"])
                    and hypot(
                        *[
                            float(r[f"true_{k}_mm"]) - float(r[f"rgb_{k}_mm"])
                            for k in "xy"
                        ]
                    )
                    <= 20
                )
                missed = 0 if valid else missed + 1
                worst = max(missed, worst)
            row["valid_gap_ms"] = round(worst * 1000 / fps, 2)
            data[key] = row
        assert not trace
    configs = list(dict.fromkeys(k[0] for k in data))
    assert len(configs) == 11 and len(data) == 165
    for c in configs:
        cases = [data[c, k] for k in CASES]
        s = cases[:3]
        shots = cases[6:]
        frames = sum(int(r["frames"]) for r in s)
        used = sum(int(r["used"]) for r in s)
        error = sum(float(r["mean_mm"] or 0) * int(r["used"]) for r in s)
        p = cases[4]
        a = cases[5]
        counts = []
        for speed in range(3):
            subset = shots[3 * speed : 3 * speed + 3]
            counts.extend(
                sum(bool(r[col]) for r in subset) for col in ("contact_s", "cross_s")
            )
        result = [
            c,
            used,
            frames,
            round(100 * used / frames, 2),
            max(float(i["max_gap_ms"]) for i in s),
            round(error / used, 3) if used else "",
            max(float(i["max_mm"] or 0) for i in s),
            p["contact_s"],
            p["cross_s"],
            a["cross_s"],
            *counts,
            sum(counts[::2]),
            sum(counts[1::2]),
            used - sum(int(r["over20_mm"]) for r in s),
            max(r["valid_gap_ms"] for r in s),
            sum(int(r["over20_mm"]) for r in s),
        ]
        rows.append(result)
        print(*result)
    with (OUT / "comparison.csv").open("w", newline="") as f:
        out = csv.writer(f)
        out.writerow(
            "config sweep_used sweep_frames sweep_pct sweep_max_gap_ms sweep_mean_mm sweep_max_mm primary_contact_s primary_cross_s all_cross_s contact_05 return_05 contact_10 return_10 contact_15 return_15 contact_total return_total sweep_in20 sweep_gap_in20_ms sweep_over20".split()
        )
        out.writerows(rows)
    # Distinguish a complete data gap from failure of the top camera alone.
    dual = read("tuned60-frames")
    common = [r for r in dual if r["case"] == "all_loss"]
    modes = [
        r["mode"]
        for i, r in enumerate(common)
        if i == 0 or r["mode"] != common[i - 1]["mode"]
    ]
    assert modes[:5] == ["defend", "track", "predict", "defend", "track"]
    for r in common:
        if r["mode"] == "defend":
            assert [float(r[k]) for k in ("target_x_mm", "target_y_mm")] == [520.0, 0.0]
    assert all(
        r["source"] == "end"
        for r in dual
        if r["case"] == "primary_loss" and r["injected"] == "1"
    )
    assert (
        data["tuned60", "primary_loss"]["cross_s"]
        and not data["tuned60", "all_loss"]["cross_s"]
    )
    assert data["tuned60", "all_loss"]["contact_s"]
    for group in (
        "top60",
        "dual60",
        "tuned60",
        "top30",
        "top120",
        "low60",
        "high60",
        "end60",
    ):
        for case in SWEEPS:
            assert data[group, case]["contact_s"] == ""
    bytime = {}
    for camera in ("top30", "top60", "top120"):
        for r in read(camera + "-frames"):
            if r["case"] in SWEEPS:
                key = r["case"], r["time_s"]
                measure = r["rgb_x_mm"], r["rgb_y_mm"]
                assert bytime.setdefault(key, measure) == measure
    holdout = read("holdout")
    assert len(holdout) == 124
    for k in ["grid", "side_block", "moving_player"]:
        part = [r for r in holdout if r["case"] == k]
        print(
            k,
            len(part),
            {
                field: sum(bool(r[field]) for r in part)
                for field in holdout[0]
                if field.endswith("_err")
            },
        )
    rays = read("rays")
    details = read("ray-frames")
    assert len(rays) == 16
    for r in rays:
        vals = [
            int(t["disc_first_hits"])
            for t in details
            if t["case"] == r["case"] and t["probe"] == r["probe"]
        ]
        assert len(vals) == int(r["frames"])
        assert sum(n > 0 for n in vals) == int(r["any_hit"])
        assert sum(n >= 3 for n in vals) == int(r["three_hits"])
    ablation = read("fill-test")
    assert len(ablation) == 507
    for width, cfg in [(320, "low60"), (640, "top60"), (960, "high60")]:
        matching = [r for r in ablation if int(r["width"]) == width]
        assert len(matching) == 169
        for name in SWEEPS:
            old = [
                float(r["original_error_mm"])
                for r in matching
                if r["case"] == name and r["original_error_mm"]
            ]
            assert len(old) == int(data[cfg, name]["used"])
            assert abs(max(old) - float(data[cfg, name]["max_mm"])) < 0.001
        for field in ("original_error_mm", "fill40_error_mm"):
            v = [float(r[field]) for r in matching if r[field]]
            print(
                width,
                field,
                "in20",
                sum(e <= 20 for e in v),
                "over20",
                sum(e > 20 for e in v),
                "missing",
                169 - len(v),
                "mean",
                round(sum(v) / len(v), 3),
            )
    versions = []
    for v in ("4.0.1", "3.17.0"):
        records = read("selected-" + v)
        assert len(records) == 8
        versions.append(
            [(r["case"], bool(r["contact_s"]), bool(r["cross_s"])) for r in records]
        )
        assert sum(int(r["frames"]) for r in records) == len(
            read("selected-" + v + "-frames")
        )
        if v == "4.0.1":
            for r in records:
                if r["case"] in CASES:
                    assert r.items() <= data["tuned60", r["case"]].items()
    assert versions[0] == versions[1]
    print("Two-version event outcomes agree.")
    print("Checked", len(data), "cases across", len(configs), "configurations.")


if __name__ == "__main__":
    verify()
