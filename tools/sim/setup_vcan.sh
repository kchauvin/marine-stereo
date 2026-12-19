#!/usr/bin/env bash
# Copyright 2026 Open Marine Stereo Project
# SPDX-License-Identifier: Apache-2.0
# Sets up a virtual SocketCAN interface (vcan0) for live NMEA 2000 testing.

set -euo pipefail
IFACE="${1:-vcan0}"

if ! sudo modprobe vcan 2>/dev/null; then
  echo "ERROR: This Linux kernel ($(uname -r)) does not provide the 'vcan' module." >&2
  echo "Run on a standard Linux host/VM with CONFIG_CAN_VCAN=m/y, or use default can_loopback0." >&2
  exit 1
fi

if ! ip link show "$IFACE" >/dev/null 2>&1; then
  sudo ip link add dev "$IFACE" type vcan
fi
sudo ip link set up "$IFACE"
ip -details link show "$IFACE"
echo "Ready: $IFACE is UP (29-bit NMEA 2000 virtual CAN bus)."
