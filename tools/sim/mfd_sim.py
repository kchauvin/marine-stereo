#!/usr/bin/env python3
# Copyright 2026 Open Marine Stereo Project
# SPDX-License-Identifier: Apache-2.0
"""
Virtual MFD / Signal K test client for Open Marine Stereo over Linux SocketCAN (vcan0).
Sends canboat-accurate Fusion-Link PGN 126720 commands and decodes PGN 130820 broadcasts.

Requires Python 3.8+ on Linux (uses raw AF_CAN sockets; zero extra dependencies).
Examples:
  ./mfd_sim.py listen --iface vcan0
  ./mfd_sim.py power on --dst 38
  ./mfd_sim.py source fm --dst 38
  ./mfd_sim.py vol 0 18 --dst 38
  ./mfd_sim.py mute on --dst 38
  ./mfd_sim.py tune 98500 --dst 38
  ./mfd_sim.py status --dst 38
"""

import argparse
import socket
import struct
import sys
import time

CAN_EFF_FLAG = 0x80000000
CAN_FRAME_FMT = "=IB3x8s"

PGN_ADDRESS_CLAIM = 60928
PGN_FUSION_CMD = 126720
PGN_FUSION_STATUS = 130820

FUSION_HDR = bytes([0xA3, 0x99])

SRC_MAP = {"fm": 0, "bt": 1, "aux": 2}
MSG_NAMES = {
    32770: "Source",
    32771: "SourceCount",
    32772: "Media",
    32773: "TrackTitle",
    32774: "Artist",
    32775: "Album",
    32779: "Tuner",
    32791: "Mute",
    32796: "VolumeLimits",
    32797: "Volumes",
    32800: "PowerState",
    32801: "DeviceName",
    32813: "ZoneName",
    32850: "RDS",
}


def pack_can_id(prio: int, pgn: int, src: int, dst: int) -> int:
    pf = (pgn >> 8) & 0xFF
    rdp = (pgn >> 16) & 0x03
    cid = ((prio & 0x7) << 26) | (rdp << 24) | (pf << 16) | (src & 0xFF)
    if pf < 240:
        cid |= (dst & 0xFF) << 8
    else:
        cid |= (pgn & 0xFF) << 8
    return cid | CAN_EFF_FLAG


def unpack_can_id(raw_id: int):
    cid = raw_id & 0x1FFFFFFF
    prio = (cid >> 26) & 0x7
    rdp = (cid >> 24) & 0x3
    pf = (cid >> 16) & 0xFF
    ps = (cid >> 8) & 0xFF
    src = cid & 0xFF
    if pf < 240:
        return prio, (rdp << 16) | (pf << 8), src, ps
    return prio, (rdp << 16) | (pf << 8) | ps, src, 0xFF


def send_fast_packet(sock, pgn: int, src: int, dst: int, payload: bytes, seq: int = 0):
    cid = pack_can_id(3, pgn, src, dst)
    off = 0
    idx = 0
    while off < len(payload):
        buf = bytearray(b"\xFF" * 8)
        if idx == 0:
            buf[0] = (seq & 7) << 5
            buf[1] = len(payload)
            n = min(6, len(payload) - off)
            buf[2 : 2 + n] = payload[off : off + n]
        else:
            buf[0] = ((seq & 7) << 5) | (idx & 0x1F)
            n = min(7, len(payload) - off)
            buf[1 : 1 + n] = payload[off : off + n]
        sock.send(struct.pack(CAN_FRAME_FMT, cid, 8, bytes(buf)))
        off += n
        idx += 1
        time.sleep(0.002)


def decode_string_lz(buf: bytes) -> str:
    if not buf:
        return ""
    slen = buf[0]
    return buf[1 : 1 + slen].decode("utf-8", errors="replace")


def decode_fusion_status(src: int, data: bytes):
    if len(data) < 4 or data[:2] != FUSION_HDR:
        return
    msg_id = struct.unpack_from("<H", data, 2)[0]
    name = MSG_NAMES.get(msg_id, f"0x{msg_id:04x}")
    detail = data[4:].hex()
    if msg_id == 32800 and len(data) >= 5:
        detail = "ON" if data[4] == 1 else "OFF"
    elif msg_id == 32791 and len(data) >= 5:
        detail = "MUTED" if data[4] == 1 else "UNMUTED"
    elif msg_id == 32797 and len(data) >= 6:
        detail = f"Z1={data[4]} Z2={data[5]}"
    elif msg_id == 32770 and len(data) >= 9:
        detail = f"id={data[4]} cur={data[5]} type={data[6]} name='{decode_string_lz(data[8:])}'"
    elif msg_id == 32801 and len(data) >= 5:
        detail = f"'{decode_string_lz(data[4:])}'"
    elif msg_id == 32813 and len(data) >= 6:
        detail = f"Z{data[4]}='{decode_string_lz(data[5:])}'"
    elif msg_id == 32779 and len(data) >= 12:
        freq = struct.unpack_from("<I", data, 6)[0]
        detail = f"{freq/1000:.1f} MHz RSSI={data[10]} PS='{decode_string_lz(data[11:])}'"
    elif msg_id == 32850 and len(data) >= 8:
        detail = f"RT='{decode_string_lz(data[7:])}'"
    elif msg_id in (32773, 32774, 32775) and len(data) >= 10:
        detail = f"'{decode_string_lz(data[9:])}'"
    print(f"[SA={src:3d}] PGN 130820 {name:12s}: {detail}")


def listen(sock):
    slots = {}
    print("Listening for NMEA 2000 / Fusion-Link frames... (Ctrl+C to stop)")
    while True:
        pkt = sock.recv(16)
        raw_id, dlc, data = struct.unpack(CAN_FRAME_FMT, pkt)
        if not (raw_id & CAN_EFF_FLAG):
            continue
        _prio, pgn, src, _dst = unpack_can_id(raw_id)
        data = data[:dlc]
        if pgn == PGN_ADDRESS_CLAIM and dlc == 8:
            iso_name = struct.unpack("<Q", data)[0]
            print(f"[SA={src:3d}] PGN 60928  AddrClaim   : NAME=0x{iso_name:016x}")
        elif pgn == PGN_FUSION_STATUS and dlc >= 2:
            seq = (data[0] >> 5) & 7
            idx = data[0] & 0x1F
            key = (src, pgn)
            if idx == 0:
                total = data[1]
                slots[key] = [seq, total, bytearray(data[2 : 2 + min(6, total)]), 1]
            elif key in slots and slots[key][0] == seq and slots[key][3] == idx:
                slots[key][2].extend(data[1 : 1 + min(7, slots[key][1] - len(slots[key][2]))])
                slots[key][3] += 1
            if key in slots and len(slots[key][2]) >= slots[key][1]:
                payload = bytes(slots.pop(key)[2])
                decode_fusion_status(src, payload)


def main():
    ap = argparse.ArgumentParser(description="Virtual MFD SocketCAN client for Marine Stereo")
    ap.add_argument("--iface", default="vcan0")
    ap.add_argument("--src", type=int, default=10, help="MFD source address")
    ap.add_argument("--dst", type=int, default=38, help="Stereo destination address")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("listen")
    sub.add_parser("status")
    p_pwr = sub.add_parser("power")
    p_pwr.add_argument("state", choices=["on", "off"])
    p_src = sub.add_parser("source")
    p_src.add_argument("name", choices=["fm", "bt", "aux"])
    p_vol = sub.add_parser("vol")
    p_vol.add_argument("zone", type=int)
    p_vol.add_argument("level", type=int)
    p_mute = sub.add_parser("mute")
    p_mute.add_argument("state", choices=["on", "off"])
    p_tune = sub.add_parser("tune")
    p_tune.add_argument("freq_khz", type=int)
    p_media = sub.add_parser("media")
    p_media.add_argument("action", choices=["play", "pause", "next", "prev"])
    args = ap.parse_args()

    sock = socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW)
    sock.bind((args.iface,))

    if args.cmd == "listen":
        listen(sock)
        return
    if args.cmd == "status":
        payload = FUSION_HDR + struct.pack("<H", 1)
    elif args.cmd == "power":
        payload = FUSION_HDR + struct.pack("<HB", 28, 1 if args.state == "on" else 2)
    elif args.cmd == "source":
        payload = FUSION_HDR + struct.pack("<HB", 2, SRC_MAP[args.name])
    elif args.cmd == "vol":
        payload = FUSION_HDR + struct.pack("<HBB", 24, args.zone, args.level)
    elif args.cmd == "mute":
        payload = FUSION_HDR + struct.pack("<HB", 17, 1 if args.state == "on" else 2)
    elif args.cmd == "tune":
        payload = FUSION_HDR + struct.pack("<HBBI", 5, 0, 5, args.freq_khz)
    elif args.cmd == "media":
        act = {"play": 1, "pause": 2, "next": 4, "prev": 6}[args.action]
        payload = FUSION_HDR + struct.pack("<HBB", 3, 1, act)
    else:
        sys.exit(2)

    send_fast_packet(sock, PGN_FUSION_CMD, args.src, args.dst, payload)
    print(f"Sent PGN 126720 ({args.cmd}) -> SA={args.dst} on {args.iface}")


if __name__ == "__main__":
    main()
