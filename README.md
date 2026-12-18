# Marine Stereo

Open-source `7–36 V` NMEA 2000 headless marine black-box receiver and `4x50 W` Class-D amplifier, designed for 2-wire hard-switched boat DC breaker panels with PCB-level protection for a V2 local MIPI-DSI display and physical helm controls.

## Hardware & Firmware Highlights

- **Compute & RTOS:** **NXP i.MX RT1170** (**Locked:** `MIMXRT1176CVM8A`) crossover MCU running **Zephyr RTOS** (`400 MHz` Cortex-M4 for deterministic NMEA 2000 + `1 GHz` Cortex-M7 with hardware ASRC and DSP matrix), read-only `16 MB` QSPI NOR Flash XIP (`< 250 ms` cold boot), and **`FM24CL16B`** `I2C` FRAM for corruption-proof settings storage on abrupt breaker shutoff.
- **Amplification & Pre-Outs:** **`TI TAS6584QPHDRQ1`** (`HTQFP-64`) `4.5–45 V` `4x50 W` `2.1 MHz` Class-D speaker stage (Zone 1 & Zone 2) paired with **`TI PCM5102A-Q1`** capless `2.1 Vrms` ground-centered Stereo RCA Pre-Out (Zone 3 / Subwoofer) and **`TI TPS7B7702-Q1`** short-protected `12 V` remote amplifier trigger (`REM_OUT`) + switched active FM antenna feed (`12V_ANT_PWR`).
- **Audio Sources:** **`NXP TEF6686`** FM tuner with RDS (`I2S` + `I2C`) fed by a sealed **Motorola `DIN 41585` female pigtail**, **`Microchip BM83`** pre-certified Bluetooth Classic (`A2DP` + `AVRCP` over `I2S`/`UART` with IP67 RP-SMA antenna), and 1x Stereo RCA Line-In via pseudo-differential **`OPA1678-Q1`** ground-loop rejection into **`TI PCM1862`** 24-bit ADC.
- **Power Protection & Anti-Pop:** **`TI LM74800-Q1`** active ideal diode + `38 V` surge stopper (`-60 V` reverse polarity protection and 24 V LiFePO4 BMS load-dump clamping) with upstream **`TI TLV840-Q1`** fast power-fail detector asserting `/HW_MUTE` in microseconds to eliminate speaker pops on hard breaker cuts.
- **NMEA 2000 & MFD Interop:** Galvanically isolated **`TI ISO1042-Q1`** (`5 kVrms`, `1 LEN` bus draw from `NET-S`) on `CAN3` implementing both Fusion-Link emulation (`PGN 130820` / `PGN 126720`) and standard NMEA 2000 Entertainment PGNs for native Garmin, Navico, Raymarine, Furuno, and Signal K control.
- **Sealed Housing & Expansion:** **`Hammond 1550Z120FBK`** IP68 flanged die-cast aluminum enclosure (`ePTFE` breather vent, TE Deutsch `DTP`/`DT` bulkhead connectors), unpopulated (DNP) `10/100` RMII Ethernet PHY (`DP83825I` + RJ45 MagJack footprints), and internal `22-pin` `2-lane MIPI-DSI` + `8-pin` rotary encoder/keypad headers ready for a V2 dash display.

## Documentation

- [V1 System Architecture & Hardware Specification](docs/marine_stereo_v1_spec.md)
- [MIMXRT1176CVM8A Pinmux, Power Strapping & Interconnect Netlist](docs/pinmux_and_netlist.md)
- [Sealed Marine Enclosure, Motorola FM Pigtail & Connector BOM](docs/enclosure_and_connector_bom.md)
