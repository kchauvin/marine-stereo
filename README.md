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

## KiCad 7 Schematics & Orderable PCBA BOM

- [**KiCad 7 Project (`hardware/kicad/`)**](hardware/kicad/README.md) — Procedural 7-sheet hierarchical capture ([`marine_stereo_v1.kicad_sch`](hardware/kicad/marine_stereo_v1.kicad_sch)) covering all `289` BGA balls, NMEA 2000 galvanic isolation moat, `4 x 50 W` `SLOA337` output filters, FM/BT/Aux-In, and V2 DSI/Ethernet expansion.
- **Verified Exports & Checks:**
  - [`hardware/kicad/outputs/marine_stereo_v1_schematics.pdf`](hardware/kicad/outputs/marine_stereo_v1_schematics.pdf) — Vector multi-page schematic PDF (7 sheets)
  - [`hardware/kicad/outputs/marine_stereo_v1.xml`](hardware/kicad/outputs/marine_stereo_v1.xml) — KiCad XML netlist (`0` errors in [`verify_netlist.py`](hardware/kicad/scripts/verify_netlist.py))
- **Orderable CM CSV BOM:** [`hardware/bom/marine_stereo_v1_pcb_bom.csv`](hardware/bom/marine_stereo_v1_pcb_bom.csv)
