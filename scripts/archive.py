"""Build a local evidence packet. Never uploads, deletes or alters original runs."""

import sys, datetime, zipfile, csv, json, io, struct
from pathlib import Path
from review import review


def video_check(path):
    import pygame as pg

    with path.open("rb") as f:
        head = f.read(256)
        if b"movi" not in head or b"avih" not in head:
            return 0
        n = struct.unpack_from("<I", head, head.index(b"avih") + 24)[0]
        start = head.index(b"movi")
        if not n or n > path.stat().st_size // 16:
            return 0
        f.seek(-8 - 16 * n, 2)
        if f.read(8) != struct.pack("<4sI", b"idx1", 16 * n):
            return 0
        entries = f.read(16 * n)
        expected = 4
        for tag, flag, offset, size in struct.iter_unpack("<4sIII", entries):
            if tag != b"00dc" or offset != expected or size > 8000000:
                return 0
            f.seek(start + offset)
            if f.read(8) != struct.pack("<4sI", tag, size):
                return 0
            if min(pg.image.load(io.BytesIO(f.read(size)), "frame.jpg").get_size()) < 1:
                return 0
            expected += 8 + size + size % 2
        return n if start + expected + 8 + n * 16 == path.stat().st_size else 0


def make(folder, out, ratings):
    passed = review(folder)
    video = folder / "play.avi"
    try:
        frames = video_check(video) if video.is_file() else 0
    except Exception as exc:
        print("영상 점검 실패", exc)
        frames = 0
    a = json.loads((folder / "result.json").read_text(encoding="utf8"))
    records = list(csv.DictReader((folder / "events.csv").open(encoding="utf-8-sig")))
    t = [float(r["t"]) for r in records]
    ordered = t == sorted(t) and "END" in [r["event"] for r in records]
    summary = {
        "candidate_only": bool(
            passed and frames and ordered and a.get("unassisted_finish")
        ),
        "frames_decoded": frames,
        "ordered_end": ordered,
        "ratings": ratings,
        "operator_verification": "수동 영상 대조 필요",
    }
    with zipfile.ZipFile(
        out, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=4
    ) as z:
        for name in (
            "events.csv",
            "trace.csv",
            "signals.csv",
            "transitions.csv",
            "result.json",
            "play.avi",
        ):
            p = folder / name
            if p.is_file():
                z.write(p, name)
        z.writestr("review.json", json.dumps(summary, ensure_ascii=False, indent=2))
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
    print(out, summary)
    return summary


if __name__ == "__main__":
    paths = (
        [Path(sys.argv[1])]
        if len(sys.argv) > 1
        else sorted(
            (p.parent for p in Path("runs/play").glob("*/result.json")), reverse=True
        )
    )
    if not paths:
        sys.exit("저장된 일반 경기가 없습니다.")
    for i, p in enumerate(paths[:10]):
        a = json.loads((p / "result.json").read_text())
        print(
            i,
            p.name,
            a["shape"],
            a["strategy"],
            a["style"],
            a["level"],
            a["state"],
            a["points_player"],
            "-",
            a["points_robot"],
        )
    i = int(input("묶을 경기 번호 (기본 0) > ") or 0)
    if not 0 <= i < min(len(paths), 10):
        sys.exit("목록 번호를 확인하세요.")
    ratings = {}
    for key in ("재미", "상대 난이도", "패들 조작 만족도"):
        v = input(key + "  1 낮음 ~ 5 높음 (Enter 생략) > ")
        if v in ("1", "2", "3", "4", "5"):
            ratings[key] = int(v)
    make(
        paths[i],
        Path("record-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + ".zip"),
        ratings,
    )
