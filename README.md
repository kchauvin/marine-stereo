# Open Marine Stereo (`marine-stereo`)

Open-hardware, black-box marine stereo receiver & DSP amplifier built around an **NXP `i.MX RT1176` (`MIMXRT1176CVM8A`)** running **Zephyr RTOS v4.x (HWMv2)**, a **TI `TAS6584-Q1` (`4 x 50 W`) Class-D TDM amplifier**, galvanically isolated **NMEA 2000 (`ISO1042DWVR`) CAN**, **FM+RDS (`TEF6686`)**, **Bluetooth 5.0 (`BM83SM1-00AA`)**, **24-bit Aux Line-In & RCA Pre-Out**, and **switched marine DC-breaker resilience** (`7–36 V` surge/load-dump protection + zero-pop `/HW_MUTE`).

Designed for **V1 headless black-box operation** (controlled over NMEA 2000 / Bluetooth AVRCP) with protected **V2 MIPI-DSI (`22-pin FPC`) + Helm Rotary UI** expansion and **V1 DNP `10/100` RMII Ethernet**.

---

## Documentation & Specifications

- [**V1 Hardware & System Architecture Spec**](docs/marine_stereo_v1_spec.md) — Core SoC decision (`Zero SDRAM`, `16 MB QSPI NOR XIP`), power-fail `/HW_MUTE` circuit, switched-breaker power tree, audio signal chain, and IP68 thermal/mechanical design.
- [**`MIMXRT1176` Pinmux & Full Schematic Netlist**](docs/pinmux_and_netlist.md) — Complete 289-ball `MAPBGA-289` pin assignment, Zephyr `pinctrl` / `ALT5` IRQ mapping, boot straps (`BT_CFG00..11`), I²C bus map, and netlist.
- [**Full Electrical & Orderable PCBA BOM**](docs/full_electrical_bom.md) — 100% XML-netlist-synced BOM (`425` populated + `26` DNP parts across `135` consolidated lines) + DFM/stackup/conformal-coating rules.
- [**Sealed Enclosure & Connector BOM**](docs/enclosure_and_connector_bom.md) — `Hammond 1550Z120FBK` IP68 housing, TE Deutsch `DTP`/`DT` & `Amphenol LTW` M12 bulkhead connectors, Motorola (`DIN 41585`) FM antenna pigtail build, and mechanical cost breakdown.

---

## Zephyr RTOS v4.x HWMv2 Out-of-Tree Board Definition

- [**Zephyr Board Module (`boards/marine_stereo/marine_stereo_v1/`)**](boards/marine_stereo/marine_stereo_v1/README.md) — HWMv2 `CM7` (XIP primary audio/N2K controller) + `CM4` secondary core targets, custom FlexSPI NOR FCB (`IS25LP128F-JBLE`), complete `pinctrl`, and devicetree.
- **Standalone Hardware Variant & Bring-Up Overlays:**
  - [`boards/overlays/v1_dnp_ethernet.overlay`](boards/overlays/v1_dnp_ethernet.overlay) — Enables `ENET` + `DP83825I` RMII PHY when populated
  - [`boards/overlays/v2_local_dsi_ui.overlay`](boards/overlays/v2_local_dsi_ui.overlay) — Enables V2 `MIPI-DSI` LCD (`J10`), capacitive touch, PWM backlight (`J11`), and rotary/button helm UI (`J12`)
  - [`boards/overlays/mimxrt1170_evk_mimxrt1176_cm7_bench.overlay`](boards/overlays/mimxrt1170_evk_mimxrt1176_cm7_bench.overlay) — Off-the-shelf `MIMXRT1170-EVKB` bench bring-up overlay
- **Custom Audio/Tuner/BT Devicetree Bindings:** [`dts/bindings/audio/`](dts/bindings/vendor-prefixes.txt) (`ti,tas6584.yaml`, `ti,pcm1862.yaml`, `ti,pcm5102a.yaml`, `nxp,tef6686.yaml`, `microchip,bm83.yaml`)

---

## Emulator-First Firmware Workflow (`native_sim`)

Develop and test drivers, NMEA 2000 Fusion-Link protocol handling (`PGN 126720` / `130820`), FRAM persistence, fault handling, and shell UX locally on Linux without hardware using **Zephyr `v4.0.0`** + **SDK `0.17.0`** on **`native_sim/native/64`**:

### 1. Workspace Bootstrap (outside the git repo)

```bash
# Parent directory containing this cloned repository (e.g. ~/robmengel)
python3 -m venv ~/zephyr-venv
~/zephyr-venv/bin/pip install --upgrade pip west
~/zephyr-venv/bin/west init -l marine-stereo
~/zephyr-venv/bin/west update --narrow -o=--depth=1
~/zephyr-venv/bin/pip install -r zephyr/scripts/requirements-base.txt
~/zephyr-venv/bin/west zephyr-export
# Install Zephyr SDK 0.17.0 minimal + arm-zephyr-eabi toolchain and run setup.sh -t arm-zephyr-eabi -c
```

### 2. Pillar 1 — Automated Integration Tests (`ztest` + `I2C_EMUL` + `can_loopback0`)

```bash
~/zephyr-venv/bin/west build -p always -b native_sim/native/64 -d /tmp/build-test marine-stereo/tests/stereo_integration
/tmp/build-test/zephyr/zephyr.exe
```

Covers NMEA 2000 29-bit CAN ID packing, `PGN 126720` loopback into `TAS6584` / `TEF6686` emulators, FRAM CRC32 persistence/recovery, `/HW_MUTE` + overtemp fault injection, `LPADC` telemetry scaling, `PCM1862` gain, and `BM83` metadata broadcast (`5/5` passing).

### 3. Pillar 2 — Interactive Firmware Simulator (`app/` + Python tools)

```bash
# Default in-process can_loopback0 simulator (works in containers/VMs without kernel vcan)
~/zephyr-venv/bin/west build -p always -b native_sim/native/64 -d /tmp/build-sim marine-stereo/app
/tmp/build-sim/zephyr/zephyr.exe
# Connect to the printed UART0 PTY (e.g. screen /dev/pts/N) for the `stereo` shell:
#   stereo status | stereo fm tune 98500 | stereo vol 0 18 | stereo n2k vol 1 12 | stereo save
# Optional: attach BM83 Bluetooth simulator to the printed UART1 PTY:
python3 marine-stereo/tools/sim/bm83_sim.py /dev/pts/M
```

On a Linux host with kernel `vcan` support (for live `can-utils` / Signal K / `signalk-fusion-stereo` testing):

```bash
./marine-stereo/tools/sim/setup_vcan.sh
~/zephyr-venv/bin/west build -p always -b native_sim/native/64 -d /tmp/build-sim-vcan marine-stereo/app -- \
  -DEXTRA_DTC_OVERLAY_FILE="$PWD/marine-stereo/app/boards/native_sim_vcan.overlay" \
  -DEXTRA_CONF_FILE="$PWD/marine-stereo/app/boards/native_sim_vcan.conf"
/tmp/build-sim-vcan/zephyr/zephyr.exe &
python3 marine-stereo/tools/sim/mfd_sim.py vcan0
```

### 4. Pillar 3 — ARM Cross-Compile (`marine_stereo_v1/mimxrt1176/cm7`)

```bash
~/zephyr-venv/bin/west build -p always -b marine_stereo_v1/mimxrt1176/cm7 -d /tmp/build-cm7 marine-stereo/app
# Hardware variant overlays:
#   -DEXTRA_DTC_OVERLAY_FILE="$PWD/marine-stereo/boards/overlays/v1_dnp_ethernet.overlay"
#   -DEXTRA_DTC_OVERLAY_FILE="$PWD/marine-stereo/boards/overlays/v2_local_dsi_ui.overlay"
```

Automated in [`.github/workflows/zephyr-ci.yml`](.github/workflows/zephyr-ci.yml).

---

## KiCad 7 Schematics & Orderable PCBA BOM

- [**KiCad 7 Project (`hardware/kicad/`)**](hardware/kicad/README.md) — Procedural 7-sheet hierarchical capture ([`marine_stereo_v1.kicad_sch`](hardware/kicad/marine_stereo_v1.kicad_sch)) covering all `289` BGA balls, NMEA 2000 galvanic isolation moat, `4 x 50 W` `SLOA337` output filters, FM/BT/Aux-In, and V2 DSI/Ethernet expansion.
- **Verified Exports & Checks:**
  - [`hardware/kicad/outputs/marine_stereo_v1_schematics.pdf`](hardware/kicad/outputs/marine_stereo_v1_schematics.pdf) — Vector multi-page schematic PDF (7 sheets)
  - [`hardware/kicad/outputs/marine_stereo_v1.xml`](hardware/kicad/outputs/marine_stereo_v1.xml) — KiCad XML netlist (`0` errors in [`verify_netlist.py`](hardware/kicad/scripts/verify_netlist.py))
- **Orderable CM CSV BOM:** [`hardware/bom/marine_stereo_v1_pcb_bom.csv`](hardware/bom/marine_stereo_v1_pcb_bom.csv)
