# Open Marine Stereo V1 (`marine_stereo_v1`) Zephyr Board

Zephyr RTOS Hardware Model v2 (HWMv2) out-of-tree board definition for **Open Marine Stereo V1** (`MIMXRT1176CVM8A`, `MAPBGA-289`, **zero external SDRAM**).

## Hardware Architecture Summary

- **MCU:** `NXP MIMXRT1176CVM8A` (`996 MHz` Cortex-M7 + `400 MHz` Cortex-M4)
- **Boot / Code Flash:** `ISSI IS25LP128F-JBLE` `16 MB` QSPI NOR (`FlexSPI1`, XIP at `0x30000000` with MCUboot `boot`/`slot0`/`slot1`/`storage` partitions)
- **Memory Model (No SDRAM):**
  - CM7 uses `512 KB` tightly coupled memory (`256 KB` `ITCM` + `256 KB` `DTCM`) and `512 KB` `OCRAM1` as system SRAM (`&ocram1`); `OCRAM` (`0x20200000`) hosts CM4 instructions
  - `SEMC` SDRAM controller is explicitly disabled
- **NMEA 2000 CAN:** `FlexCAN3` (`N6`/`R6`) -> galvanically isolated `TI ISO1042DWVR` (`U4`) + `TPS7A1650DGNR` (`U5`, `5.0 V` bus rail)
- **Audio & Tuner Subsystems:**
  - `SAI1` (`TX` TDM4 -> `TAS6584QPHDRQ1` `0x60`; `RX` I2S -> `PCM1862DBTR` `0x4A`, shared `12.288 MHz` `MCLK`)
  - `SAI2` (`RX` <- `BM83SM1-00AA` Bluetooth via ASRC Pair A; `TX` -> `PCM5102AQPWRQ1` RCA Pre-Out DAC)
  - `SAI3` (`RX` <- `TEF6686HN/V205` `0x64` FM + RDS tuner via ASRC Pair B)
  - `LPI2C1` -> `FM24CL16B-GTR` (`0x50`) configuration FRAM
  - `LPUART2` -> `BM83SM1-00AA` HCI/AVRCP UART with hardware CTS/RTS
- **GPIO Interrupt Mapping (`ALT5`):** All board GPIOs select `ALT5` (`&gpio2..&gpio5`, identical BGA balls to `ALT10` `gpio8..11`) so edge interrupts function on both Cortex-M7 and Cortex-M4.

## Build Targets & Overlays

Initialize a West workspace using [`west.yml`](../../../west.yml) as the manifest repository and pass `-DBOARD_ROOT` / `-DDTS_ROOT` (automatically exported via [`zephyr/module.yml`](../../../zephyr/module.yml)):

```bash
# 1. Primary Cortex-M7 firmware (headless V1 audio + N2K MVP)
west build -b marine_stereo_v1/mimxrt1176/cm7 samples/hello_world

# 2. Optional Cortex-M4 dedicated NMEA 2000 / watchdog co-processor
west build -b marine_stereo_v1/mimxrt1176/cm4 samples/synchronization

# 3. V1 with populated Ethernet option (DP83825IRMQR + RJ45)
west build -b marine_stereo_v1/mimxrt1176/cm7 samples/net/dhcpv4_client \
  -- -DDTC_OVERLAY_FILE=../../overlays/v1_dnp_ethernet.overlay

# 4. V2 with local 2-lane MIPI-DSI screen, touch I2C, QDEC knob & helm keys
west build -b marine_stereo_v1/mimxrt1176/cm7 app \
  -- -DDTC_OVERLAY_FILE=../../overlays/v2_local_dsi_ui.overlay

# 5. Pre-PCB bench bring-up on NXP MIMXRT1170-EVKB
west build -b mimxrt1170_evk/mimxrt1176/cm7/revB app \
  -- -DDTC_OVERLAY_FILE=boards/overlays/mimxrt1170_evk_mimxrt1176_cm7_bench.overlay

# Flash via 10-pin SWD header J_DBG (Segger J-Link or pyOCD)
west flash --runner jlink
```
