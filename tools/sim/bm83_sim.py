#!/usr/bin/env python3
# Copyright 2026 Open Marine Stereo Project
# SPDX-License-Identifier: Apache-2.0
"""
BM83 (IS2083) Host-Mode binary UART simulator attaching to Zephyr native_sim UART1 PTY.

Packet format: [0xAA, len_hi, len_lo, opcode, params..., checksum]
  checksum = (0x100 - (sum(len_hi .. last_param) & 0xFF)) & 0xFF

Responds to:
  - 0x02 MMI_Action (0x32=PLAY, 0x33=PAUSE, 0x34=NEXT, 0x35=PREV)
  - 0x0B AVC_Vendor_Dependent_Cmd (PDU 0x30 GetPlayStatus, PDU 0x20 GetElementAttributes)

Usage:
  ./bm83_sim.py /dev/pts/4
"""

import argparse
import os
import select
import struct
import termios

SYNC_BYTE = 0xAA

CMD_MMI_ACTION = 0x02
CMD_AVC_VENDOR = 0x0B

MMI_PLAY = 0x32
MMI_PAUSE = 0x33
MMI_NEXT = 0x34
MMI_PREV = 0x35

AVRCP_GET_ELEM_ATTRS = 0x20
AVRCP_GET_PLAY_STATUS = 0x30

EVT_CMD_ACK = 0x00
EVT_BTM_STATUS = 0x01
EVT_AVC_VENDOR = 0x1A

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


def pack_pkt(payload: bytes) -> bytes:
    header = struct.pack(">H", len(payload))
    chk = (0x100 - (sum(header) + sum(payload)) % 256) & 0xFF
    return bytes([SYNC_BYTE]) + header + payload + bytes([chk])


def send_ack(fd: int, opcode: int, status: int = 0x00) -> None:
    os.write(fd, pack_pkt(bytes([EVT_CMD_ACK, opcode, status])))


def send_play_status(fd: int, idx: int, status: int, pos_s: int = 15) -> None:
    _, _, _, dur_s = TRACKS[idx % len(TRACKS)]
    payload = struct.pack(">BBBIIB", EVT_AVC_VENDOR, 0x00, AVRCP_GET_PLAY_STATUS,
                          dur_s * 1000, pos_s * 1000, status)
    os.write(fd, pack_pkt(payload))


def send_elem_attrs(fd: int, idx: int) -> None:
    title, artist, album, _ = TRACKS[idx % len(TRACKS)]
    body = bytearray([EVT_AVC_VENDOR, 0x00, AVRCP_GET_ELEM_ATTRS, 3])
    for attr_id, text in ((1, title), (2, artist), (3, album)):
        raw = text.encode("utf-8")
        body += struct.pack(">IHH", attr_id, 0x006A, len(raw)) + raw
    os.write(fd, pack_pkt(bytes(body)))
    print(f"TX -> AVRCP '{title}' - '{artist}' ({album})", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="BM83 IS2083 binary UART simulator for native_sim")
    ap.add_argument("pty_path", help="Path to native_sim UART1 PTY (e.g. /dev/pts/4)")
    args = ap.parse_args()

    fd = os.open(args.pty_path, os.O_RDWR | os.O_NOCTTY)
    configure_raw_pty(fd)
    idx = 0
    status = 1  # PLAYING

    os.write(fd, pack_pkt(bytes([EVT_BTM_STATUS, 0x01])))
    send_play_status(fd, idx, status)
    send_elem_attrs(fd, idx)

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
            while True:
                if len(buf) < 4:
                    break
                if buf[0] != SYNC_BYTE:
                    del buf[0]
                    continue
                plen = struct.unpack_from(">H", buf, 1)[0]
                total = 3 + plen + 1
                if len(buf) < total:
                    break
                pkt = bytes(buf[:total])
                del buf[:total]
                payload = pkt[3:-1]
                expected = (0x100 - sum(pkt[1:-1]) % 256) & 0xFF
                if pkt[-1] != expected or not payload:
                    continue
                opcode = payload[0]
                if opcode == CMD_MMI_ACTION and len(payload) >= 3:
                    action = payload[2]
                    if action == MMI_PLAY:
                        status = 1
                    elif action == MMI_PAUSE:
                        status = 2
                    elif action == MMI_NEXT:
                        idx = (idx + 1) % len(TRACKS)
                        status = 1
                    elif action == MMI_PREV:
                        idx = (idx - 1) % len(TRACKS)
                        status = 1
                    send_ack(fd, opcode)
                elif opcode == CMD_AVC_VENDOR and len(payload) >= 3:
                    pdu = payload[2]
                    send_ack(fd, opcode)
                    if pdu == AVRCP_GET_PLAY_STATUS:
                        send_play_status(fd, idx, status)
                    elif pdu == AVRCP_GET_ELEM_ATTRS:
                        send_elem_attrs(fd, idx)
    except KeyboardInterrupt:
        pass
    finally:
        os.close(fd)


if __name__ == "__main__":
    main()
