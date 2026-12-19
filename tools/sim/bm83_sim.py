#!/usr/bin/env python3
# Copyright 2026 Open Marine Stereo Project
# SPDX-License-Identifier: Apache-2.0
"""
BM83 Bluetooth 5.0 module simulator attaching to Zephyr native_sim UART1 PTY (/dev/pts/X).
Responds to CMD:PLAY / PAUSE / NEXT / PREV lines and emits AVRCP metadata lines:
  META:<title>|<artist>|<album>|<status>|<dur_s>|<pos_s>

Requires pyserial (`pip install pyserial`) or opens the raw PTY fd directly using stdlib.
Usage:
  ./bm83_sim.py /dev/pts/4
"""

import argparse
import os
import select
import sys
import termios

TRACKS = [
    ("Harbor Lights", "Pacific Quartet", "Dockside Sessions", 218),
    ("Trade Winds", "Coastal Drift", "Bluewater EP", 194),
    ("Anchor Watch", "Salish Trio", "Night Passage", 242),
]


def configure_raw_pty(fd: int) -> None:
    attrs = termios.tcgetattr(fd)
    attrs[0] = 0
    attrs[1] = 0
    attrs[2] |= termios.CLOCAL | termios.CREAD
    attrs[3] = 0
    termios.tcsetattr(fd, termios.TCSANOW, attrs)


def emit_meta(fd: int, idx: int, status: int, pos_s: int = 15) -> None:
    title, artist, album, dur = TRACKS[idx % len(TRACKS)]
    line = f"META:{title}|{artist}|{album}|{status}|{dur}|{pos_s}\n"
    os.write(fd, line.encode("ascii"))
    print(f"TX -> {line.strip()}")


def main() -> None:
    ap = argparse.ArgumentParser(description="BM83 UART PTY simulator for native_sim")
    ap.add_argument("pty_path", help="Path to native_sim UART1 PTY (e.g. /dev/pts/4)")
    args = ap.parse_args()

    fd = os.open(args.pty_path, os.O_RDWR | os.O_NOCTTY)
    configure_raw_pty(fd)
    idx = 0
    status = 1  # PLAYING
    emit_meta(fd, idx, status)

    buf = bytearray()
    try:
        while True:
            r, _, _ = select.select([fd], [], [], 1.0)
            if fd not in r:
                continue
            chunk = os.read(fd, 256)
            if not chunk:
                break
            buf.extend(chunk)
            while b"\n" in buf:
                raw_line, _, rest = buf.partition(b"\n")
                buf = bytearray(rest)
                cmd = raw_line.decode("ascii", errors="replace").strip()
                print(f"RX <- {cmd}")
                if cmd == "CMD:PLAY":
                    status = 1
                elif cmd == "CMD:PAUSE":
                    status = 2
                elif cmd == "CMD:NEXT":
                    idx = (idx + 1) % len(TRACKS)
                    status = 1
                elif cmd == "CMD:PREV":
                    idx = (idx - 1) % len(TRACKS)
                    status = 1
                emit_meta(fd, idx, status)
    except KeyboardInterrupt:
        pass
    finally:
        os.close(fd)


if __name__ == "__main__":
    main()
