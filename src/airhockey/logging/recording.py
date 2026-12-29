"""Optional in-process game-only MJPEG capture. Uses pygame's JPEG encoder."""

import pygame as pg
import io, struct
from pathlib import Path


def chunk(tag, data):
    return tag + struct.pack("<I", len(data)) + data + b"\0" * (len(data) % 2)


class Recorder:
    fps = 15
    w, h = 960, 540

    def __init__(self):
        self.file = None
        self.path = None
        self.state = None
        self.done = False

    def header(self, n, size):
        w, h, f = self.w, self.h, self.fps
        main = struct.pack(
            "<14I", round(1e6 / f), 0, 0, 16, n, 0, 1, w * h * 3, w, h, 0, 0, 0, 0
        )
        hdr = struct.pack(
            "<4s4sIHH8I4h",
            b"vids",
            b"MJPG",
            0,
            0,
            0,
            0,
            1,
            f,
            0,
            n,
            w * h * 3,
            0xFFFFFFFF,
            0,
            0,
            0,
            w,
            h,
        )
        fmt = struct.pack(
            "<IiiHH4sIiiII", 40, w, h, 1, 24, b"MJPG", w * h * 3, 0, 0, 0, 0
        )
        hdrl = chunk(
            b"LIST",
            b"hdrl"
            + chunk(b"avih", main)
            + chunk(b"LIST", b"strl" + chunk(b"strh", hdr) + chunk(b"strf", fmt)),
        )
        return (
            b"RIFF"
            + struct.pack("<I", 4 + len(hdrl) + 12 + size + 8 + 16 * n)
            + b"AVI "
            + hdrl
            + b"LIST"
            + struct.pack("<I", size + 4)
            + b"movi"
        )

    def capture(self, surface, folder, a, ui_state=None):
        if self.path != folder:
            self.close()
            self.done = False
            self.path = folder
            self.next = 0.0
        if self.done:
            return
        if not self.file:
            self.file = open(Path(folder) / "play.avi", "xb")
            self.file.write(self.header(0, 0))
            self.base = self.file.tell()
            self.entries = []
        final = a.state == "END"
        # A paused physics clock can still have one important new display frame.
        key = (a.state, ui_state)
        if a.d.time + 1e-9 < self.next and not final and key == self.state:
            return
        self.state = key
        self.next = (int(a.d.time * self.fps + 1e-6) + 1) / self.fps
        buf = io.BytesIO()
        pg.image.save(
            pg.transform.smoothscale(surface, (self.w, self.h)), buf, "frame.jpg"
        )
        data = buf.getvalue()
        if data[:2] != b"\xff\xd8":
            raise RuntimeError("JPEG encoder unavailable")
        for i in range(self.fps if final else 1):
            self.entries.append(
                struct.pack(
                    "<4sIII", b"00dc", 16, self.file.tell() - self.base + 4, len(data)
                )
            )
            self.file.write(chunk(b"00dc", data))
        if final or self.file.tell() > 1_950_000_000:
            self.close()

    def close(self):
        if not self.file:
            return
        size = self.file.tell() - self.base
        self.file.write(chunk(b"idx1", b"".join(self.entries)))
        self.file.seek(0)
        self.file.write(self.header(len(self.entries), size))
        self.file.close()
        self.done = True
        self.file = None
