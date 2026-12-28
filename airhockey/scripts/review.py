"""Read local game records. Never sends or uploads anything."""

import csv, json, sys
from pathlib import Path


def review(folder):
    a = json.loads((folder / "result.json").read_text(encoding="utf-8"))
    with (folder / "events.csv").open(encoding="utf-8-sig") as f:
        events = [e["event"] for e in csv.DictReader(f)]
    video = folder / "play.avi"
    intact = False
    if video.is_file():
        with video.open("rb") as f:
            head = f.read(12)
            intact = (
                head[:4] == b"RIFF"
                and int.from_bytes(head[4:8], "little") + 8 == video.stat().st_size
                and head[8:] == b"AVI "
            )
    checks = {
        "일반 조작 모드": a.get("source") == "interactive" and a.get("fixture") is None,
        "사람 선공": "human_serve" in events and "player_serve_contact" in events,
        "3점 선승": a["state"] == "END"
        and a["winner"] in ("player", "robot")
        and max(a["points_robot"], a["points_player"]) == 3
        and not a["next_server"],
        "보류·재배치 없음": not (
            a["manual_repositions"]
            or a["hold_count"]
            or a.get("emergency_count", 0)
            or "safety_lock" in events
        ),
        "경계 침범·벽 접촉·물리 경고 없음": min(
            a["human_margin_mm"], a["robot_margin_mm"]
        )
        >= 0
        and not a["wall_contact_steps"]
        and not a["warnings"],
        "영상 파일 닫힘": intact and "recording_error" not in events,
        "궤적 기록": (folder / "trace.csv").stat().st_size > 1000,
    }
    print(folder)
    print(
        a.get("shape"),
        a.get("strategy"),
        a.get("style"),
        a.get("level"),
        a.get("bridge_mm"),
        "mm",
        a.get("drag", 0),
        "N·s/m",
    )
    print(
        "사람",
        a["points_player"],
        "–",
        a["points_robot"],
        "로봇 / 반구",
        a["valid_returns"],
        "회 / 재타격",
        a["rehits"],
        "회",
    )
    for k, ok in checks.items():
        print("  " + ("확인  " if ok else "점검  ") + k)
    print(
        "영상과 실제 조작자 확인 필요"
        if all(checks.values())
        else "완주 증거 조건 미충족"
    )
    return all(checks.values())


if __name__ == "__main__":
    paths = [Path(p) for p in sys.argv[1:]] or sorted(
        (p.parent for p in Path("runs/play").glob("*/result.json")), reverse=True
    )[:5]
    if not paths:
        print("일반 경기 종료 후 실행해 주세요.")
    for p in paths:
        review(p)
