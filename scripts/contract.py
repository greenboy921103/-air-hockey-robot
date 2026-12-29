"""Compare day-eight oracle against the operational rule table."""

import csv, json, sys
from pathlib import Path
from airhockey.decision.fsm import EDGES, Referee


def audit():
    expected = json.loads(Path("config/transitions.json").read_text(encoding="utf8"))
    rows = []
    assert len(expected) == 42
    for r in expected:
        for src in r["from"]:
            i = int(src[1:])
            (ev,) = [
                event
                for (s, event), (j, _) in EDGES.items()
                if i == s and r["id"] == f"T{j:02}"
            ]
            f = Referee(i)
            assert f.dispatch([ev]) == r["id"] and f"S{f.state}" == r["to"], r
            rows.append((r["id"], src, ev, r["to"], r["trigger"], r["effect"]))
    assert len(rows) == len(EDGES) == 67
    return rows


if __name__ == "__main__":
    root = Path(sys.argv[1])
    counts = {}
    for p in root.glob("verified/*/transitions.csv"):
        for v in csv.DictReader(p.open(encoding="utf-8-sig")):
            k = v["rule"], "S" + v["previous"]
            counts[k] = counts.get(k, 0) + 1
    with (root / "rules.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            "rule from event to trigger expected contract verified_observations".split()
        )
        for row in audit():
            w.writerow((*row, "PASS", counts.get(row[:2], 0)))
