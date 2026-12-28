"""Read selected local game folders. No upload, deletion or game dependency."""

import csv, datetime, io, json, re, sys, zipfile
from pathlib import Path

FILES = ("result.json", "events.csv", "trace.csv", "signals.csv", "transitions.csv")
RUN = re.compile(r"[0-9]{8}-[0-9]{6}-[0-9]{6}")


def linked(p):
    return p.is_symlink() or getattr(p, "is_junction", lambda: False)()


def locate(path):
    for rel in ("runs/play", "play", "."):
        folder = Path(path) / rel
        if folder.is_dir() and not linked(folder) and not linked(folder.parent):
            rows = sorted(
                (
                    p
                    for p in folder.iterdir()
                    if RUN.fullmatch(p.name)
                    and not linked(p)
                    and p.is_dir()
                    and any((p / n).is_file() and not linked(p / n) for n in FILES)
                ),
                reverse=True,
            )
            if rows:
                return rows
    return []


def summary(p):
    safe = {
        n: p / n
        for n in (*FILES, "play.avi")
        if not linked(p / n) and (p / n).is_file()
    }
    issues = [n for n in FILES if n not in safe or not safe[n].stat().st_size]
    data = {}
    if "result.json" in safe:
        try:
            raw = json.loads(safe["result.json"].read_text(encoding="utf-8-sig"))
            if not isinstance(raw, dict) or "state" not in raw:
                raise ValueError
            data = raw
        except (ValueError, OSError):
            issues.append("result_unreadable")
    last = cause = ""
    if "events.csv" in safe:
        try:
            with safe["events.csv"].open(encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f):
                    last = row["event"] or ""
                    if last.startswith("pause_cause_"):
                        cause = last[12:]
                if not last:
                    issues.append("no_events")
        except (KeyError, ValueError, OSError, csv.Error):
            issues.append("events_unreadable")
    state = data.get("state", "?")
    kind = (
        "incomplete"
        if issues
        else "fixture"
        if data.get("fixture") is not None or data.get("source") != "interactive"
        else "held"
        if state == "HOLD"
        else "ended"
        if state == "END"
        else "unfinished"
    )
    return dict(
        run=p.name,
        category=kind,
        profile=data.get("profile", ""),
        shape=data.get("shape", ""),
        strategy=data.get("strategy", ""),
        style=data.get("style", ""),
        level=data.get("level", ""),
        state=state,
        player=data.get("points_player", "?"),
        robot=data.get("points_robot", "?"),
        reason=data.get("reason", ""),
        last_event=last,
        last_pause_cause=cause,
        video_present=int("play.avi" in safe),
        missing_or_invalid=" ".join(issues),
    ), safe


def choose(text, size):
    if not text.strip():
        return list(range(size))
    indexes = sorted({int(x) for x in text.replace(",", " ").split()})
    if not indexes or min(indexes) < 0 or max(indexes) >= size:
        raise ValueError("목록 범위를 확인해 주세요.")
    return indexes


def build(folders, out, video=False):
    selected = {p.name: p for p in folders}
    if not selected:
        raise ValueError("선택한 경기가 없습니다.")
    if any(not RUN.fullmatch(name) or linked(p) for name, p in selected.items()):
        raise ValueError("경기 폴더를 확인해 주세요.")
    buf = io.StringIO(newline="")
    writer = None
    with zipfile.ZipFile(out, "x", zipfile.ZIP_DEFLATED, compresslevel=3) as z:
        for p in selected.values():
            row, files = summary(p)
            row["video_included"] = int(video and "play.avi" in files)
            if writer is None:
                writer = csv.DictWriter(buf, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(
                {
                    k: (
                        "'" + v
                        if isinstance(v, str)
                        and v.lstrip().startswith(("=", "-", "+", "@"))
                        else v
                    )
                    for k, v in row.items()
                }
            )
            for n, file in files.items():
                if n == "play.avi" and not video:
                    continue
                z.write(
                    file,
                    p.name + "/" + n,
                    compress_type=zipfile.ZIP_STORED
                    if n == "play.avi"
                    else zipfile.ZIP_DEFLATED,
                )
        z.writestr("index.csv", buf.getvalue().encode("utf-8-sig"))
    with zipfile.ZipFile(out) as z:
        if z.testzip():
            raise OSError("압축 검사 실패")
    return len(selected)


def main():
    path = (
        sys.argv[1]
        if len(sys.argv) > 1
        else input("경기 기록이 있는 AirHockey 폴더를 끌어 넣거나 이 버전이면 Enter > ")
        .strip()
        .strip('"')
    )
    rows = locate(path or Path(__file__).parent)
    if not rows:
        raise ValueError(
            "일반 경기 기록을 찾지 못했습니다. 이전 실행본의 AirHockey 폴더를 지정해 주세요."
        )
    print(
        "게임을 닫은 상태에서 진행하세요. 원본은 그대로 유지되며 업로드하지 않습니다."
    )
    for i, p in enumerate(rows):
        a, _ = summary(p)
        print(
            i,
            p.name,
            a["shape"],
            a["state"],
            a["player"],
            "-",
            a["robot"],
            a["reason"],
            a["category"],
        )
    indexes = choose(
        input("번호를 띄어쓰기로 구분해 입력하세요. 모두 선택은 Enter > "), len(rows)
    )
    video = (
        input("게임 영상도 포함하려면 Y, 기록만 담으려면 Enter > ").strip().lower()
        == "y"
    )
    dest = Path(__file__).parent / datetime.datetime.now().strftime(
        "games-%Y%m%d-%H%M%S-%f.zip"
    )
    count = build([rows[i] for i in indexes], dest, video)
    print("압축 검사 완료", count, "경기", dest)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, zipfile.BadZipFile, EOFError) as exc:
        sys.exit(str(exc))
