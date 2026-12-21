# Open Marine Stereo V1 — Full Electrical & Orderable PCBA BOM

100% netlist-synchronized Bill of Materials exported directly from [`hardware/kicad/outputs/marine_stereo_v1.xml`](../hardware/kicad/outputs/marine_stereo_v1.xml) by [`hardware/kicad/scripts/generate_bom.py`](../hardware/kicad/scripts/generate_bom.py). Every Reference Designator, Value, Footprint, Manufacturer, MPN, and DNP attribute matches the 7-sheet KiCad 10 schematic capture.

- **Orderable CSV Export:** [`hardware/bom/marine_stereo_v1_pcb_bom.csv`](../hardware/bom/marine_stereo_v1_pcb_bom.csv)
- **Populated V1 Electronic Parts:** `441` placements across `128` unique consolidated line items
- **V1 DNP Parts (Protected Footprints):** `26` placements across `15` consolidated line items (`U16`, `J13`, Ethernet passives, split N2K termination, optional `0 Ω` straps)
- **PCB Artwork Features (No Component):** `12` non-BOM features (`H1..H4` chassis mounting pads, `TP1..TP8` SMD test points)
- **Total Placed/DNP Schematic Symbols (excl. `#PWR*`/`#FLG*`):** `479` (`467` purchased BOM parts)

---

## 1. Executive BOM & System Cost Rollup (100-Unit Estimates, USD)

> [!NOTE]
> Electronic unit prices below are 100-unit distributor planning estimates. Mechanical enclosure, marine bulkhead connectors, internal flying-lead harnesses, and external mating pigtails come directly from [`docs/enclosure_and_connector_bom.md`](./enclosure_and_connector_bom.md).

| Cost Bucket | Line Items | Qty / Board | Est. Subtotal (100-Unit) | Source |
|---|---:|---:|---:|---|
| Populated PCBA — ICs & Modules | 17 | 17 | \$56.78 | `marine_stereo_v1_pcb_bom.csv` |
| Populated PCBA — Crystals & Oscillators | 3 | 3 | \$1.32 | `marine_stereo_v1_pcb_bom.csv` |
| Populated PCBA — Power Inductors, Chokes & Ferrites | 11 | 30 | \$21.81 | `marine_stereo_v1_pcb_bom.csv` |
| Populated PCBA — Discrete Semiconductors, MOSFETs, TVS & ESD | 13 | 19 | \$6.82 | `marine_stereo_v1_pcb_bom.csv` |
| Populated PCBA — Fuses | 2 | 2 | \$0.46 | `marine_stereo_v1_pcb_bom.csv` |
| Populated PCBA — Connectors & Headers | 13 | 13 | \$19.35 | `marine_stereo_v1_pcb_bom.csv` |
| Populated PCBA — Capacitors | 32 | 201 | \$15.94 | `marine_stereo_v1_pcb_bom.csv` |
| Populated PCBA — Resistors | 36 | 155 | \$2.73 | `marine_stereo_v1_pcb_bom.csv` |
| Populated PCBA — Thermistors | 1 | 1 | \$0.12 | `marine_stereo_v1_pcb_bom.csv` |
| **Populated V1 Electronic Components Subtotal** | **128** | **441** | **\$125.33** | **XML Netlist Exact Match** |
| 4-Layer Marine Bare PCB Fabrication (2 oz outer / 1 oz inner, ENIG) | — | 1 | \$18.50 | Fab estimate (~110 x 150 mm) |
| **Assembled V1 Electronics + Bare PCB** | **128** | **442** | **\$143.83** | *(Excl. SMT/THT labor)* |
| Sealed Die-Cast Enclosure & Bulkhead Connectors | 13 | 17 | \$108.09 | [`enclosure_and_connector_bom.md`](./enclosure_and_connector_bom.md) |
| Internal Sealed Harness Assemblies (`J1`, `J2`, `J3`, `J_N2K`, `J_FM`) | 5 | 5 | \$13.85 | [`enclosure_and_connector_bom.md`](./enclosure_and_connector_bom.md) |
| **Sealed Black-Box Marine Unit (Enclosure + Harnesses + PCBA)** | — | — | **\$265.77** | **V1 Headless Shipped Box** |
| External Boat-Side Mating Pigtails (Deutsch DT + Motorola FM + RCA) | 5 | 5 | \$28.50 | [`enclosure_and_connector_bom.md`](./enclosure_and_connector_bom.md) |
| **Complete Boat-Ready Kit (Sealed Unit + Boat-Side Pigtails)** | — | — | **\$294.27** | **Full Retail/DIY Kit** |
| *Optional Delta: Populate All V1 DNP Ethernet & Service Straps* | *15* | *26* | *+\$5.20* | *Populates `U16` + `J13` RJ45* |

---

## 2. Design Refinements Locked During Schematic Capture

| RefDes | Schematic / Datasheet Verification Update | Rationale |
|---|---|---|
| `U5` | Updated from `TPS7A1633DGNR` (`3V3_N2K`) to **`TPS7A1650DGNR` (`5V0_N2K`)** | `U4` (`ISO1042DWVR` pin 8 `VCC2`) requires `4.5–5.5 V` recommended operating voltage on the isolated bus side. |
| `U9` | Selected exact adjustable VQFN-9 **`TPS62903QRYTRQ1`** with `R22 = 11.0 kΩ` on `MODE/S-CONF` | Sets `1.0 MHz` Auto-PFM external feedback mode with `45.3 kΩ / 10.0 kΩ` dividing `3V3_DIG` to `3.318 V`. |
| `U10` | Exact X2SON-4 pinout **`TPS7A2033PDQNR`** (`1:OUT, 2:GND, 3:EN, 4:IN, 5:EP`) | Sequenced from `5V_PG` (`U8.5`), filtered via `FB1` (`120 Ω`) into ultra-low-noise `3V3_AVDD`. |
| `U11` | **`TPS7B7702QPWPRQ1`** with `SENSE_EN/SENSE_SEL = GND` & `SENSE2` `750 Ω / 750 Ω` divider | Caps `ADC_ANT_ISENSE` at `<= 1.65 V` (safe for `1.8 V` `LPADC1`), protects `12V_REM_OUT` / `12V_ANT_PWR` at `295 mA` (`887 Ω`). |
| `U12` | **`TAS6584QPHDRQ1`** (`I2C_ADDR = GND -> 0x60`), `9:GPIO_1`=`/WARN`, `59:PD_N`, `60:STBY_N`, `61:FAULT_N` + 8x `SLOA337` LC | Dual-stage `10 µH (12 A) / 1 µF (100 V)` + `1.0 µH (7.5 A) / 220 nF (100 V)` + `10 Ω / 330 pF` snubbers feeding `J2 [J_SPK_INT]`. |
| `J1`, `CMC1` | **`172065-0304`** Mega-Fit Slim (`23 A/pin`) + **`PH9455.105NL`** (`22 A`, `1.0 mH`, `30×19 mm` vertical toroid, pins `1/4` & `2/3`) + `J3.6` `PRE_OUT_RET` ground lift (`10 Ω || 100 nF`) | Matches stock `L_CommonMode_PulseElectronics_PH9455x105NL_1` (`Ø 2.1 mm` drills, 70% smaller area; RTV retention); `R174 || C208` prevents external-amp DC return from bypassing `CMC1`. |
| `U6`, `U7`, `D2` | **`LM393LVQDGKRQ1`** (`VSSOP-8`, `600 ns` open-drain) + **`BAS21HT1G`** + **`R173 = 1.0 MΩ`** hysteresis (`PF_FAST` ↔ `/HW_MUTE`), **`R10 = 133 kΩ`**, **`R169 = 48.7 kΩ`**, **`R7 = 24.9 kΩ`** | Adds `~27 mV` (`~0.30 V` input) snap hysteresis, widens fast-droop threshold to `~23%` (`> 200 mΩ` bass margin at `15 A`), and sets floor to `6.49 V` fall / `6.79 V` rise (`> 0.68 V` above `LM74800` max UVLO-falling `5.81 V`). |
| `U14`, `U17` | **`U14` (`PCM1862DBTR`, `0x4A`)** + **`U17` (`OPA1678QDGKRQ1`, `VSSOP-8`, `5V_AVDD`)** as **`0.357×` (`-8.94 dB`, `28 kΩ / 10 kΩ`) diff stage** on **`2.15 V` `OPA_VBIAS`** (`13.3 kΩ / 10 kΩ`) with **`22 µF 25 V` `105 °C` bi-polar AC-coupling** (`UUP1E220MCL1GS`) | Satisfies both guaranteed `OPA1678` `V_CM` (`[0.50, 3.00] V`) and `V_OUT` (`[0.80, 4.20] V`) at full `2.1 Vrms` (`2.29 Vrms` max), lowers HPF corners to `0.19–0.26 Hz` (`> 56 dB` 50/60 Hz CMRR), upgrades to `105 °C` caps (`+9 dB` PGA restores unity). |
| `U15`, `Y3` | **`TEF6686HN/V205`** (`SOT617-3` `5x5 mm` QFN-32, `0x64`) clocked by **`Y3` `9.216 MHz` fundamental `5.0×3.2 mm` SMD crystal** (`ABM3B-9.216MHZ-16-D4Y-T`, `-40 to +85 °C`, `ESR <= 100 Ω`) | Wired `32:XTAL_IN ↔ 1:VDDA_IFADC` per NXP `TEF668X` Rev. 4 Fig. 4 & Table 14, isolated onto **`TEF_VDDA_3V3`** via **`FB7` (`BLM18PG121SN1D`) + `C207` (`10 µF`) + `C152` (`100 nF`)** to block shared `3V3_AVDD` audio rail noise. |
| `MOD1` | **`BM83SM1-00AA`** 52-pad Bluetooth 5.0 module with onboard `U.FL` RF jack (Pin 25 `VDD_IO` left `NC` per DS70005402) | Hosts HCI UART2 (`CTS/RTS`), PCM I2S (`3:BCLK, 2:LRCK, 4:DR0`), `RST_N`, `MFB`, and `P0_0` status indicator. |
| `U16`, `J13` | **`DP83825IRMQR`** + **`ARJP11A-MASA-B-A-EMU2`** (DNP in V1); `R133..R136` (`47 kΩ` PDs) populated | Always populates `BT_CFG08..11` strap pull-downs on `GPIO_DISP_B2_02..05` while leaving Ethernet zero-cost in V1. |

---

## 3. Populated V1 PCBA BOM Tables (Grouped by Subsystem Category)

### 3.1 ICs & Modules (17 Lines / 17 Parts — \$56.78)

| Line | Qty | Designators | Value | Footprint | Manufacturer | MPN | Description | Unit | Ext |
|---:|---:|---|---|---|---|---|---|---:|---:|
| 1 | 1 | `MOD1` | `BM83SM1-00AA` | `Microchip_BM83SM1` | Microchip Technology | `BM83SM1-00AA` | Bluetooth 5.0 Dual-Mode Audio Module (On-Module U.FL) | \$7.95 | \$7.95 |
| 2 | 1 | `U1` | `MIMXRT1176CVM8A` | `NXP_MAPBGA-289_14x14mm_Layout17x17_P0.8mm` | NXP Semiconductors | `MIMXRT1176CVM8A` | i.MX RT1176 Crossover MCU (1 GHz CM7 + 400 MHz CM4, MAPBGA-289) | \$12.40 | \$12.40 |
| 3 | 1 | `U2` | `IS25LP128F-JBLE` | `SOIC-8_5.23x5.23mm_P1.27mm` | ISSI | `IS25LP128F-JBLE` | 128 Mbit (16 MB) 166 MHz QSPI NOR Flash (XIP) | \$1.45 | \$1.45 |
| 4 | 1 | `U3` | `FM24CL16B-GTR` | `SOIC-8_3.9x4.9mm_P1.27mm` | Infineon Technologies | `FM24CL16B-GTR` | 16 Kbit 1 MHz I2C FRAM (Non-Volatile Settings) | \$1.65 | \$1.65 |
| 5 | 1 | `U4` | `ISO1042DWVR` | `SOIC-8_7.5x5.85mm_P1.27mm` | Texas Instruments | `ISO1042DWVR` | 5 kVrms Galvanically Isolated CAN FD Transceiver (SOIC-8W) | \$2.45 | \$2.45 |
| 6 | 1 | `U5` | `TPS7A1650DGNR` | `MSOP-8-1EP_3x3mm_P0.65mm_EP1.68x1.88mm` | Texas Instruments | `TPS7A1650DGNR` | 60 V Ultra-Low-Iq 5.0 V LDO for Isolated NMEA 2000 CAN | \$1.35 | \$1.35 |
| 7 | 1 | `U6` | `LM74800QDRRRQ1` | `WSON-12-1EP_3x3mm_P0.5mm_EP1.65x2.4mm` | Texas Instruments | `LM74800QDRRRQ1` | Ideal Diode Controller with Load Dump / Overvoltage Cutoff | \$1.65 | \$1.65 |
| 8 | 1 | `U7` | `LM393LVQDGKRQ1` | `VSSOP-8_3x3mm_P0.65mm` | Texas Instruments | `LM393LVQDGKRQ1` | Automotive Dual Rail-to-Rail Open-Drain Comparator (600 ns, 1.65-5.5 V, VSSOP-8) | \$0.48 | \$0.48 |
| 9 | 1 | `U8` | `LM61460AASQRJRRQ1` | `VQFN-14_3.5x4mm_P0.5mm` | Texas Instruments | `LM61460AASQRJRRQ1` | 3-36 V (42 V Max) 6 A Synchronous Buck Converter (5V_SYS @ 400 kHz) | \$3.85 | \$3.85 |
| 10 | 1 | `U9` | `TPS62903QRYTRQ1` | `VQFN-9_1.5x2mm_P0.5mm` | Texas Instruments | `TPS62903QRYTRQ1` | 17 V 3 A High-Efficiency Synchronous Buck (3V3_DIG @ 1.0 MHz) | \$1.45 | \$1.45 |
| 11 | 1 | `U10` | `TPS7A2033PDQNR` | `DFN-4-1EP_1x1mm_P0.65mm_EP0.48x0.48mm` | Texas Instruments | `TPS7A2033PDQNR` | 300 mA 7 uVrms Ultra-Low-Noise Analog LDO (3V3_AVDD, X2SON-4) | \$0.38 | \$0.38 |
| 12 | 1 | `U11` | `TPS7B7702QPWPRQ1` | `HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm` | Texas Instruments | `TPS7B7702QPWPRQ1` | Dual 300 mA Protected 12 V Antenna & Remote LDO w/ Current Sense | \$2.15 | \$2.15 |
| 13 | 1 | `U12` | `TAS6584QPHDRQ1` | `HTQFP-64-1EP_14x14mm_P0.8mm_EP8x8mm_TopEP` | Texas Instruments | `TAS6584QPHDRQ1` | 4.5-45 V 4x50 W Digital TDM Class-D Amplifier (Top PowerPAD) | \$9.80 | \$9.80 |
| 14 | 1 | `U13` | `PCM5102AQPWRQ1` | `TSSOP-20_4.4x6.5mm_P0.65mm` | Texas Instruments | `PCM5102AQPWRQ1` | 2.1 Vrms Capless Ground-Centered Stereo I2S DAC (Pre-Out) | \$2.85 | \$2.85 |
| 15 | 1 | `U14` | `PCM1862DBTR` | `TSSOP-30_4.4x7.8mm_P0.5mm` | Texas Instruments | `PCM1862DBTR` | 24-Bit 192 kHz Stereo Audio I2S ADC w/ I2C Control | \$2.75 | \$2.75 |
| 16 | 1 | `U15` | `TEF6686HN/V205` | `QFN-32-1EP_5x5mm_P0.5mm_EP3.6x3.6mm` | NXP Semiconductors | `TEF6686HN/V205` | DSP Marine/Automotive FM + RDS Tuner IC (HVQFN-32) | \$3.25 | \$3.25 |
| 17 | 1 | `U17` | `OPA1678QDGKRQ1` | `VSSOP-8_3x3mm_P0.65mm` | Texas Instruments | `OPA1678QDGKRQ1` | Automotive Low-Noise Rail-to-Rail Dual Op-Amp (Aux Diff RX) | \$0.92 | \$0.92 |

### 3.2 Crystals & Oscillators (3 Lines / 3 Parts — \$1.32)

| Line | Qty | Designators | Value | Footprint | Manufacturer | MPN | Description | Unit | Ext |
|---:|---:|---|---|---|---|---|---|---:|---:|
| 18 | 1 | `Y1` | `24.000MHz` | `Crystal_SMD_3225-4Pin_3.2x2.5mm` | Abracon | `ABM8-24.000MHZ-B2-T` | 24.000 MHz +/-20 ppm 8 pF Fundamental Crystal | \$0.38 | \$0.38 |
| 19 | 1 | `Y2` | `32.768kHz` | `Crystal_SMD_3215-2Pin_3.2x1.5mm` | ECS Inc. | `ECS-.327-9-34B-TR` | 32.768 kHz +/-20 ppm 9 pF Tuning-Fork RTC Crystal | \$0.42 | \$0.42 |
| 20 | 1 | `Y3` | `9.216MHz` | `Crystal_SMD_5032-4Pin_5.0x3.2mm` | Abracon | `ABM3B-9.216MHZ-16-D4Y-T` | 9.216 MHz +/-20 ppm 16 pF -40 to +85 C Fundamental 5.0x3.2mm 4-Pad SMD Crystal (ESR <= 100 Ohm) | \$0.52 | \$0.52 |

### 3.3 Power Inductors, Chokes & Ferrites (11 Lines / 30 Parts — \$21.81)

| Line | Qty | Designators | Value | Footprint | Manufacturer | MPN | Description | Unit | Ext |
|---:|---:|---|---|---|---|---|---|---:|---:|
| 21 | 1 | `CMC1` | `PH9455.105NL` | `L_CommonMode_PulseElectronics_PH9455x105NL_1` | Pulse Electronics | `PH9455.105NL` | 1.0 mH 22 A 2.1 mOhm Compact Vertical Common-Mode Power Line Choke (30x19 mm; secure with RTV adhesive) | \$4.85 | \$4.85 |
| 22 | 6 | `FB1, FB2, FB3, FB4, FB5, FB7` | `120R` | `L_0603_1608Metric` | Murata Electronics | `BLM18PG121SN1D` | 120 Ohm @ 100MHz Analog Supply Ferrite Bead (FB_AVDD) (+5 usage roles) | \$0.06 | \$0.36 |
| 23 | 1 | `FB6` | `600R` | `L_0603_1608Metric` | Murata Electronics | `BLM18AG601SN1D` | 600 Ohm @ 100MHz TEF6686 RF Supply Bead (FB_TEF_RF) | \$0.06 | \$0.06 |
| 24 | 1 | `L1` | `4.7uH 6.5A` | `L_Coilcraft_XAL6060` | Coilcraft | `XAL6060-472MEB` | 4.7 uH 6.5 A Shielded Power Inductor (L_5V / 5V_SYS) | \$1.85 | \$1.85 |
| 25 | 1 | `L2` | `1.5uH 5.5A` | `L_1008_2520Metric` | Murata Electronics | `DFE252012F-1R5M=P2` | 1.5 uH 5.5 A Power Inductor (L_3V3 / 3V3_DIG) | \$0.45 | \$0.45 |
| 26 | 1 | `L3` | `4.7uH 2.6A` | `L_Coilcraft_XFL4020` | Coilcraft | `XFL4020-472MEB` | 4.7 uH 2.6 A Shielded DCDC Inductor (L_DCDC) | \$1.15 | \$1.15 |
| 27 | 1 | `L4` | `ACT45B-510` | `L_CommonMode_TDK_ACT45` | TDK | `ACT45B-510-2P-TL003` | 51 uH 100 V Automotive CAN Common-Mode Choke | \$0.55 | \$0.55 |
| 28 | 8 | `L5, L7, L9, L11, L13, L15, L17, L19` | `10uH 12A` | `L_10x10_Shielded` | Cyntec | `VAMV1009AA-100MM2` | 10 uH 12 A Class-D Output Inductor Stage 1 (SLOA337) | \$1.15 | \$9.20 |
| 29 | 8 | `L6, L8, L10, L12, L14, L16, L18, L20` | `1.0uH 7.5A` | `L_1210_3225Metric` | Murata Electronics | `DFE322520FD-1R0M=P2` | 1.0 uH 7.5 A Class-D Output Inductor Stage 2 (SLOA337) | \$0.38 | \$3.04 |
| 30 | 1 | `L21` | `4.7uH` | `L_0805_2012Metric` | Murata Electronics | `LQM21PN4R7MGRD` | 4.7 uH Active FM Antenna Phantom Bias Choke (L_FM_CHOKE) | \$0.18 | \$0.18 |
| 31 | 1 | `L22` | `120nH` | `L_0402_1005Metric` | Murata Electronics | `LQW15ANR12J00D` | 120 nH FM 75-Ohm RF Input Match Inductor (L_FM_MATCH) | \$0.12 | \$0.12 |

### 3.4 Discrete Semiconductors, MOSFETs, TVS & ESD (13 Lines / 19 Parts — \$6.82)

| Line | Qty | Designators | Value | Footprint | Manufacturer | MPN | Description | Unit | Ext |
|---:|---:|---|---|---|---|---|---|---:|---:|
| 32 | 1 | `D1` | `5.0SMDJ36A` | `D_DO-214AB` | Littelfuse | `5.0SMDJ36A` | 5000 W 36 V Automotive Load-Dump TVS Diode (D_TVS_MAIN) | \$1.35 | \$1.35 |
| 33 | 1 | `D2` | `BAS21HT1G` | `D_SOD-323` | onsemi | `BAS21HT1G` | 250 V 200 mA High-Voltage Switching Diode (Reverse-Battery Block) | \$0.07 | \$0.07 |
| 34 | 2 | `D4, D5` | `SMBJ18A` | `D_SMB` | Littelfuse | `SMBJ18A` | 18 V 600 W Output Protection TVS | \$0.22 | \$0.44 |
| 35 | 1 | `D6` | `RB521S-30` | `D_SOD-523` | ROHM | `RB521S-30TE61` | 1.8V SNVS Isolation Schottky for POR_B (D_RST) | \$0.08 | \$0.08 |
| 36 | 1 | `D7` | `TPD2E2U06DRLR` | `SOT-5X3` | Texas Instruments | `TPD2E2U06DRLR` | Low-Capacitance Dual USB 2.0 ESD Protection Array | \$0.24 | \$0.24 |
| 37 | 1 | `D8` | `LTST-C191KGKT` | `LED_0603_1608Metric` | Lite-On | `LTST-C191KGKT` | Green 0603 Internal Heartbeat Status LED (D_STATUS) | \$0.09 | \$0.09 |
| 38 | 1 | `D9` | `S1M-E3/61T` | `D_SMA` | Vishay | `S1M-E3/61T` | 1000 V 1 A Reverse Polarity Blocking Diode (D_N2K_REV) | \$0.11 | \$0.11 |
| 39 | 1 | `D10` | `SMBJ36A` | `D_SMB` | Littelfuse | `SMBJ36A` | 36 V 600 W NMEA 2000 Bus Surge TVS (D_N2K_TVS) | \$0.22 | \$0.22 |
| 40 | 1 | `D11` | `PESD2CAN` | `SOT-23` | Nexperia | `PESD2CAN,215` | CAN Bus Dual Bidirectional ESD Protection Diode (24 V) | \$0.28 | \$0.28 |
| 41 | 1 | `D12` | `PESD5V0U1BL` | `D_DFN1006-2` | Nexperia | `PESD5V0U1BL,315` | 0.4 pF Ultra-Low-Cap FM Antenna ESD Diode (D_FM_ESD) | \$0.18 | \$0.18 |
| 42 | 2 | `D13, D14` | `PESD5V0S1BL` | `D_SOD-882` | Nexperia | `PESD5V0S1BL,315` | Aux RCA Line-In Bidir ESD Clamp | \$0.14 | \$0.28 |
| 43 | 4 | `D15, D16, D17, D18` | `TPD4E05U06DQAR` | `USON-10_2.5x1.0mm_P0.5mm` | Texas Instruments | `TPD4E05U06DQAR` | 4-Channel Ultra-Low-C (0.4 pF) MIPI-DSI / UI ESD Array | \$0.32 | \$1.28 |
| 44 | 2 | `Q1, Q2` | `BUK7Y7R6-100E` | `LFPAK56` | Nexperia | `BUK7Y7R6-100E,115` | 100 V 7.6 mOhm N-Channel Automotive Power MOSFET | \$1.10 | \$2.20 |

### 3.5 Fuses (2 Lines / 2 Parts — \$0.46)

| Line | Qty | Designators | Value | Footprint | Manufacturer | MPN | Description | Unit | Ext |
|---:|---:|---|---|---|---|---|---|---:|---:|
| 45 | 1 | `F1` | `300mA_PTC` | `Fuse_0805_2012Metric` | Bourns | `MF-FSMF030X-2` | 300 mA 6 V Resettable PTC Polyfuse (DSI 3V3) | \$0.22 | \$0.22 |
| 46 | 1 | `F2` | `1.5A_PTC` | `Fuse_1206_3216Metric` | Bourns | `MF-NSMF150-2` | 1.5 A 6 V Resettable PTC Polyfuse (DSI Backlight 5V) | \$0.24 | \$0.24 |

### 3.6 Connectors & Headers (13 Lines / 13 Parts — \$19.35)

| Line | Qty | Designators | Value | Footprint | Manufacturer | MPN | Description | Unit | Ext |
|---:|---:|---|---|---|---|---|---|---:|---:|
| 47 | 1 | `J1` | `J_PWR_INT_MegaFit4p` | `Molex_Mega-Fit_76829-0104_2x02_P5.70mm_Vertical` | Molex | `172065-0304` | J1 [J_PWR_INT] — Internal 4-Pin Mega-Fit Power / Trigger Harness Header (23 A/pin) | \$1.65 | \$1.65 |
| 48 | 1 | `J2` | `J_SPK_INT_MiniFit8p` | `Molex_Mini-Fit_Jr_5566-08A_2x04_P4.20mm_Vertical` | Molex | `0039281083` | J2 [J_SPK_INT] — Internal 8-Pin Speaker BTL Output Header | \$0.95 | \$0.95 |
| 49 | 1 | `J3` | `J_AUX_INT_JST-XH_6p` | `JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical` | JST | `B6B-XH-A(LF)(SN)` | J3 [J_AUX_INT] — Internal 6-Pin RCA Aux Line-In & Pre-Out Header | \$0.28 | \$0.28 |
| 50 | 1 | `J4` | `J_N2K_M12_5p` | `M12_Amphenol_LTW_M12A-05PMMP-SF8001` | Amphenol LTW | `M12A-05PMMP-SF8001` | J4 [J_N2K] — IP68 M12 A-Coded 5-Pin NMEA 2000 Drop Connector | \$6.85 | \$6.85 |
| 51 | 1 | `J5` | `J_FM_SMA_132134` | `SMA_Amphenol_132134_Vertical` | Amphenol RF | `132134` | J5 [J_FM] — 50/75-Ohm PCB SMA Jack (mates W_FM Motorola Pigtail) | \$4.10 | \$4.10 |
| 52 | 1 | `J6` | `J_DBG_SWD_10p` | `PinHeader_2x05_P1.27mm_Vertical_SMD` | Samtec | `FTSH-105-01-L-DV-K` | J6 [J_DBG] — 10-Pin 1.27 mm ARM Cortex SWD Debug Header | \$1.65 | \$1.65 |
| 53 | 1 | `J7` | `J_DBG_UART_3p` | `PinHeader_1x03_P2.54mm_Vertical` | Wurth Elektronik | `61300311121` | J7 [J_DBG_UART] — 3-Pin Console UART Service Header | \$0.18 | \$0.18 |
| 54 | 1 | `J8` | `J_USB_USB4105` | `USB_C_Receptacle_GCT_USB4105-GF-A` | GCT | `USB4105-GF-A` | J8 [J_USB] — Internal USB-C 2.0 Service & SDP Recovery Port | \$0.85 | \$0.85 |
| 55 | 1 | `J9` | `J_SDP_Recovery_2x02` | `PinHeader_2x02_P2.54mm_Vertical` | Wurth Elektronik | `61300421121` | J9 [J_SDP] — 4-Pin 2x2 USB1 Serial Downloader Recovery Jumper | \$0.22 | \$0.22 |
| 56 | 1 | `J10` | `J_DSI_FPC22p` | `Hirose_FH12-22S-0.5SH_1x22-1MP_P0.50mm_Horizontal` | Amphenol ICC | `10051922-2210ELF` | J10 [J_DSI] — 22-Pin 0.5 mm Bottom-Contact FFC (RPi/Waveshare DSI V2) | \$1.15 | \$1.15 |
| 57 | 1 | `J11` | `J_DSI_PWR_PicoBlade6p` | `Molex_PicoBlade_53261-0671_1x06-1MP_P1.25mm_Horizontal` | Molex | `0532610671` | J11 [J_DSI_PWR] — 6-Pin 1.25 mm V2 Display Power & Touch Header | \$0.78 | \$0.78 |
| 58 | 1 | `J12` | `J_UI_JST-GH_8p` | `JST_GH_SM08B-GHS-TB_1x08-1MP_P1.25mm_Horizontal` | JST | `SM08B-GHS-TB(LF)(SN)` | J12 [J_UI] — 8-Pin 1.25 mm V2 Front-Helm Encoder & Button Header | \$0.55 | \$0.55 |
| 59 | 1 | `JP1` | `JP_ANT_BIAS` | `PinHeader_1x02_P2.54mm_Vertical` | Wurth Elektronik | `61300211121` | JP1 [JP_ANT_BIAS] — 2-Pin 2.54 mm Configuration Header / Jumper | \$0.14 | \$0.14 |

### 3.7 Capacitors (32 Lines / 201 Parts — \$15.94)

| Line | Qty | Designators | Value | Footprint | Manufacturer | MPN | Description | Unit | Ext |
|---:|---:|---|---|---|---|---|---|---:|---:|
| 60 | 2 | `C1, C88` | `10nF 2kV` | `C_1206_3216Metric` | KEMET | `C1206C103KGRAC7800` | 10 nF 2 kV X7R Shield-to-Chassis Isolation Cap | \$0.18 | \$0.36 |
| 61 | 11 | `C2, C4, C5, C6, C11, C30, C85, C100, C102, C104, C106` | `100nF 100V` | `C_0603_1608Metric` | Murata Electronics | `GCM188R72A104KA64D` | 100 nF 100 V X7R Automotive Bypass Cap | \$0.04 | \$0.44 |
| 62 | 4 | `C3, C9, C10, C29` | `10uF 50V` | `C_1210_3225Metric` | TDK | `C3225X7R1H106M250AC` | 10 uF 50 V X7R Buck Input Cap | \$0.42 | \$1.68 |
| 63 | 1 | `C7` | `10nF 50V` | `C_0603_1608Metric` | Murata | `GRM1885C1H103JA01D` | 10 nF 50 V C0G 0603 MLCC (Fast Sense Glitch Filter) | \$0.03 | \$0.03 |
| 64 | 8 | `C8, C191, C192, C193, C194, C195, C196, C197` | `10nF 50V` | `C_0603_1608Metric` | Murata Electronics | `GRM1885C1H103JA01D` | 10 nF 50 V C0G Filter / Debounce Cap | \$0.03 | \$0.24 |
| 65 | 9 | `C12, C31, C34, C80, C89, C90, C91, C92, C178` | `1uF 16V` | `C_0603_1608Metric` | Murata Electronics | `GRM188R71C105KA12D` | 1 uF 16 V X7R Bypass Cap | \$0.04 | \$0.36 |
| 66 | 14 | `C13, C16, C19, C23, C26, C28, C35, C83, C96, C107, C144, C166, C169, C208` | `100nF 16V` | `C_0603_1608Metric` | Murata Electronics | `GRM188R71C104KA01D` | 100 nF 16 V X7R 0603 Decoupling Cap (+1 usage roles) | \$0.02 | \$0.28 |
| 67 | 2 | `C14, C15` | `47uF 16V` | `C_1210_3225Metric` | Murata Electronics | `GRM32ER61C476KE15L` | 47 uF 16 V X5R 5V_SYS Output Bulk Cap | \$0.38 | \$0.76 |
| 68 | 1 | `C17` | `22pF 50V` | `C_0402_1005Metric` | Murata Electronics | `GRM1555C1H220JA01D` | 22 pF 50 V C0G Feedforward Cap | \$0.02 | \$0.02 |
| 69 | 15 | `C18, C24, C25, C27, C32, C33, C95, C143, C154, C161, C165, C180, C182, C184, C207` | `10uF 25V` | `C_0805_2012Metric` | Murata Electronics | `GRM21BR61E106KA73L` | 10 uF 25 V X5R Rail Filter Cap (+1 usage roles) | \$0.12 | \$1.80 |
| 70 | 1 | `C20` | `4.7nF 50V` | `C_0603_1608Metric` | Murata Electronics | `GCM188R71H472KA37D` | 4.7 nF 50 V X7R Soft-Start / Split Term Cap | \$0.03 | \$0.03 |
| 71 | 8 | `C21, C22, C37, C38, C39, C45, C46, C163` | `22uF 10V` | `C_0603_1608Metric` | Murata Electronics | `GRM188R61A226ME15D` | 22 uF 10 V X5R 0603 Core/Buck Cap | \$0.11 | \$0.88 |
| 72 | 40 | `C36, C43, C44, C48, C54, C57, C58, C59, C60, C61, C62, C63, C64, C66, C68, C70, C72, C78, C79, C81, C140, C142, C152, C155, C156, C157, C159, C160, C162, C164, C172, C173, C174, C175, C176, C177, C179, C181, C183, C185` | `100nF` | `C_0402_1005Metric` | Murata Electronics | `GRM155R71C104KA88D` | 100 nF 16 V X7R 0402 Logic Decoupling Cap | \$0.01 | \$0.40 |
| 73 | 6 | `C40, C47, C55, C77, C82, C86` | `4.7uF` | `C_0603_1608Metric` | Murata Electronics | `GRM188R61C475KAAJD` | 4.7 uF 16 V X5R Bulk Cap | \$0.06 | \$0.36 |
| 74 | 2 | `C41, C42` | `220nF` | `C_0402_1005Metric` | Murata Electronics | `GRM155R71C224KA12D` | 220 nF 16 V X7R SoC Array Cap | \$0.02 | \$0.04 |
| 75 | 9 | `C49, C50, C51, C52, C53, C65, C67, C69, C71` | `1uF` | `C_0402_1005Metric` | Murata Electronics | `GRM155R61A105KE15D` | 1 uF 10 V X5R 0402 LDO Decoupling Cap | \$0.02 | \$0.18 |
| 76 | 2 | `C56, C141` | `2.2uF` | `C_0402_1005Metric` | Murata Electronics | `GRM155R61A225KE95D` | 2.2 uF 10 V X5R 0402 Bulk Cap | \$0.03 | \$0.06 |
| 77 | 4 | `C73, C74, C75, C76` | `12pF` | `C_0402_1005Metric` | Murata Electronics | `GRM1555C1H120JA01D` | 12 pF 50 V C0G Crystal Load Cap | \$0.02 | \$0.08 |
| 78 | 9 | `C84, C109, C113, C117, C121, C125, C129, C133, C137` | `1uF 100V` | `C_1206_3216Metric` | Murata Electronics | `GCJ31CR72A105KA01L` | 1 uF 100 V X7S Soft-Term SLOA337 LC Stage-1 Cap | \$0.16 | \$1.44 |
| 79 | 3 | `C93, C145, C146` | `2.2uF` | `C_0603_1608Metric` | Murata Electronics | `GRM188R61E225KA12D` | 2.2 uF 25 V X5R Charge-Pump / GVDD Cap | \$0.05 | \$0.15 |
| 80 | 1 | `C94` | `1uF 50V` | `C_0805_2012Metric` | Murata Electronics | `GCM21BR71H105KA03L` | 1 uF 50 V X7R Automotive Input Cap | \$0.09 | \$0.09 |
| 81 | 2 | `C97, C98` | `470uF 50V` | `CP_Radial_D12.5mm_P5.00mm` | Panasonic | `EEU-FR1H471` | 470 uF 50 V Low-ESR Radial Electrolytic Holdup Cap | \$0.68 | \$1.36 |
| 82 | 4 | `C99, C101, C103, C105` | `2.2uF 50V` | `C_1206_3216Metric` | Murata Electronics | `GCM31CR71H225KA55L` | 2.2 uF 50 V X7R TAS6584 PVDD High-Freq Cap | \$0.18 | \$0.72 |
| 83 | 8 | `C108, C112, C116, C120, C124, C128, C132, C136` | `220nF` | `C_0603_1608Metric` | Murata Electronics | `GCM188R71H224KA64D` | 220 nF 50 V X7R TAS6584 Bootstrap Cap | \$0.05 | \$0.40 |
| 84 | 8 | `C110, C114, C118, C122, C126, C130, C134, C138` | `220nF 100V` | `C_0805_2012Metric` | Murata Electronics | `GCM21BR72A224KA37L` | 220 nF 100 V X7R SLOA337 LC Stage-2 Cap | \$0.11 | \$0.88 |
| 85 | 8 | `C111, C115, C119, C123, C127, C131, C135, C139` | `330pF` | `C_0603_1608Metric` | Murata Electronics | `GRM1885C2A331JA01D` | 330 pF 100 V C0G Class-D Snubber Cap | \$0.04 | \$0.32 |
| 86 | 4 | `C147, C148, C170, C171` | `2.2nF` | `C_0603_1608Metric` | Murata Electronics | `GRM1885C1H222JA01D` | 2.2 nF 50 V C0G Audio RC Filter Cap | \$0.03 | \$0.12 |
| 87 | 2 | `C149, C158` | `1nF 100V C0G` | `C_0603_1608Metric` | Murata Electronics | `GCM1885C2A102JA16D` | 1 nF 100 V C0G AEC-Q200 RF DC-Block Cap | \$0.04 | \$0.08 |
| 88 | 2 | `C150, C151` | `33pF` | `C_0402_1005Metric` | Murata Electronics | `GRM1555C1H330JA01D` | 33 pF 50 V C0G FM Match Cap | \$0.02 | \$0.04 |
| 89 | 6 | `C167, C168, C201, C202, C205, C206` | `22uF 25V BP` | `CP_Elec_6.3x5.9` | Nichicon | `UUP1E220MCL1GS` | 22 uF 25 V -55 to +105 C Bi-Polar SMD Audio Electrolytic Capacitor (6.3x6.1 mm, Aux Hot L DC Block) (+5 usage roles) | \$0.34 | \$2.04 |
| 90 | 2 | `C198, C203` | `10uF 25V` | `C_0805_2012Metric` | Murata | `GRM21BR61E106KA73L` | 10 uF 25 V X5R 0805 MLCC (92 ms Droop Envelope Hold) (+1 usage roles) | \$0.12 | \$0.24 |
| 91 | 3 | `C199, C200, C204` | `100nF 16V` | `C_0603_1608Metric` | Murata | `GRM188R71C104KA01D` | 100 nF 16 V X7R 0603 MLCC (Floor Reference Bypass) (+2 usage roles) | \$0.02 | \$0.06 |

### 3.8 Resistors (36 Lines / 155 Parts — \$2.73)

| Line | Qty | Designators | Value | Footprint | Manufacturer | MPN | Description | Unit | Ext |
|---:|---:|---|---|---|---|---|---|---:|---:|
| 92 | 2 | `R1, R2` | `0R` | `R_0805_2012Metric` | Yageo | `RC0805JR-070RL` | Star Ground Tie PGND to Digital GND (Single Point) (+1 usage roles) | \$0.03 | \$0.06 |
| 93 | 2 | `R3, R94` | `1M0` | `R_1206_3216Metric` | Yageo | `RC1206FR-071ML` | Chassis ESD Static Bleed Resistor (+1 usage roles) | \$0.05 | \$0.10 |
| 94 | 1 | `R4` | `294k` | `R_0805_2012Metric` | Yageo | `RC0805FR-07294KL` | OVP Ladder Top (37.4V Rising Trip) | \$0.03 | \$0.03 |
| 95 | 23 | `R5, R9, R14, R21, R24, R25, R27, R28, R37, R41, R42, R79, R91, R97, R98, R103, R124, R125, R128, R129, R168, R170, R172` | `10k` | `R_0603_1608Metric` | Yageo | `RC0603FR-0710KL` | OVP Ladder Bottom (+22 usage roles) | \$0.02 | \$0.46 |
| 96 | 4 | `R6, R8, R15, R18` | `100k` | `R_0603_1608Metric` | Yageo | `RC0603FR-07100KL` | UVLO Ladder Top (6.8V Rise / 6.25V Fall) (+3 usage roles) | \$0.02 | \$0.08 |
| 97 | 2 | `R7, R20` | `24k9` | `R_0603_1608Metric` | Yageo | `RC0603FR-0724K9L` | 24.9 kOhm 1% 0.1 W 0603 Thick Film Resistor (LM74800 UVLO 6.22V Rise / 5.67V Fall) (+1 usage roles) | \$0.02 | \$0.04 |
| 98 | 1 | `R10` | `133k` | `R_0603_1608Metric` | Yageo | `RC0603FR-07133KL` | 133 kOhm 1% 0.1 W 0603 Thick Film Resistor (PF_ENV ~23% Fast-Droop Envelope, tau=93ms) | \$0.02 | \$0.02 |
| 99 | 2 | `R11, R96` | `47k` | `R_0603_1608Metric` | Yageo | `RC0603FR-0747KL` | 47 kOhm 1% 0.1 W 0603 Thick Film Resistor (/HW_MUTE Cold-Boot Pull-Down) (+1 usage roles) | \$0.02 | \$0.04 |
| 100 | 2 | `R12, R45` | `4k7` | `R_0603_1608Metric` | Yageo | `RC0603FR-074K7L` | 4.7 kOhm 1% 0.1 W 0603 Thick Film Resistor (MCU_UNMUTE Series) (+1 usage roles) | \$0.02 | \$0.04 |
| 101 | 1 | `R13` | `240k` | `R_0805_2012Metric` | Yageo | `RC0805FR-07240KL` | VBAT Monitor Divider Top (0-43.2V) | \$0.03 | \$0.03 |
| 102 | 1 | `R16` | `33k2` | `R_0603_1608Metric` | Yageo | `RC0603FR-0733K2L` | LM61460 405 kHz RT Resistor | \$0.02 | \$0.02 |
| 103 | 1 | `R17` | `0R` | `R_0603_1608Metric` | Yageo | `RC0603JR-070RL` | RBOOT 0R Bridge | \$0.02 | \$0.02 |
| 104 | 10 | `R19, R43, R44, R155, R157, R159, R161, R163, R165, R167` | `1k0` | `R_0603_1608Metric` | Yageo | `RC0603FR-071KL` | Feedforward Series R (+3 usage roles) | \$0.02 | \$0.20 |
| 105 | 1 | `R22` | `11k0` | `R_0603_1608Metric` | Yageo | `RC0603FR-0711KL` | TPS62903 1.0 MHz Ext-FB Auto-PFM Strap | \$0.02 | \$0.02 |
| 106 | 1 | `R23` | `45k3` | `R_0603_1608Metric` | Yageo | `RC0603FR-0745K3L` | 3V3_DIG Feedback Top | \$0.02 | \$0.02 |
| 107 | 2 | `R26, R101` | `10R` | `R_0603_1608Metric` | Yageo | `RC0603FR-0710RL` | Filtered 5V_AVDD Supply for OPA1678 (+1 usage roles) | \$0.02 | \$0.04 |
| 108 | 2 | `R29, R30` | `887R` | `R_0603_1608Metric` | Yageo | `RC0603FR-07887RL` | Ch1 Current Limit = 295 mA (+1 usage roles) | \$0.02 | \$0.04 |
| 109 | 2 | `R31, R33` | `88k7` | `R_0603_1608Metric` | Yageo | `RC0603FR-0788K7L` | Ch1 12.0V Feedback Top (+1 usage roles) | \$0.02 | \$0.04 |
| 110 | 2 | `R32, R34` | `10k2` | `R_0603_1608Metric` | Yageo | `RC0603FR-0710K2L` | Ch1 12.0V Feedback Bottom (+1 usage roles) | \$0.02 | \$0.04 |
| 111 | 2 | `R35, R36` | `750R` | `R_0603_1608Metric` | Yageo | `RC0603FR-07750RL` | SENSE2 2:1 Divider Top (0-1.65V Safe) (+1 usage roles) | \$0.02 | \$0.04 |
| 112 | 27 | `R38, R76, R77, R78, R81, R82, R84, R86, R99, R100, R116, R117, R118, R119, R120, R132, R148, R149, R150, R151, R154, R156, R158, R160, R162, R164, R166` | `10k` | `R_0402_1005Metric` | Yageo | `RC0402FR-0710KL` | Autonomous PWM/PFM Config (+20 usage roles) | \$0.01 | \$0.27 |
| 113 | 2 | `R39, R85` | `100k` | `R_0402_1005Metric` | Yageo | `RC0402FR-07100KL` | DCDC Startup RC PU (tau=10ms) (+1 usage roles) | \$0.01 | \$0.02 |
| 114 | 13 | `R46, R47, R48, R49, R50, R51, R52, R53, R75, R133, R134, R135, R136` | `47k` | `R_0402_1005Metric` | Yageo | `RC0402FR-0747KL` | BT_CFG00 FlexSPI Boot Strap PD (+12 usage roles) | \$0.01 | \$0.13 |
| 115 | 6 | `R54, R55, R56, R57, R58, R59` | `2k2` | `R_0603_1608Metric` | Yageo | `RC0603FR-072K2L` | I2C Bus Pull-Up | \$0.02 | \$0.12 |
| 116 | 14 | `R60, R61, R62, R63, R64, R65, R66, R67, R68, R69, R70, R71, R72, R73` | `33R` | `R_0402_1005Metric` | Yageo | `RC0402FR-0733RL` | SAI Series Source Termination | \$0.01 | \$0.14 |
| 117 | 2 | `R74, R83` | `22R` | `R_0402_1005Metric` | Yageo | `RC0402FR-0722RL` | QSPI Clock Series Damping (+1 usage roles) | \$0.01 | \$0.02 |
| 118 | 6 | `R80, R87, R102, R121, R130, R131` | `100R` | `R_0603_1608Metric` | Yageo | `RC0603FR-07100RL` | SWD VTref Protection R (+5 usage roles) | \$0.02 | \$0.12 |
| 119 | 2 | `R88, R89` | `5k1` | `R_0603_1608Metric` | Yageo | `RC0603FR-075K1L` | USB-C UFP Sink CC1 (+1 usage roles) | \$0.02 | \$0.04 |
| 120 | 1 | `R90` | `330R` | `R_0603_1608Metric` | Yageo | `RC0603FR-07330RL` | Status LED Current Limit | \$0.02 | \$0.02 |
| 121 | 8 | `R104, R105, R106, R107, R108, R109, R110, R111` | `10R` | `R_0805_2012Metric` | Yageo | `RC0805FR-0710RL` | Output RC Snubber R | \$0.03 | \$0.24 |
| 122 | 2 | `R112, R113` | `470R` | `R_0603_1608Metric` | Yageo | `RC0603FR-07470RL` | Pre-Out L EMI Series R (+1 usage roles) | \$0.02 | \$0.04 |
| 123 | 4 | `R122, R123, R126, R127` | `28k` | `R_0603_1608Metric` | Yageo | `RC0603FR-0728KL` | 28.0 kOhm 1% 0.1 W 0603 Thick Film Resistor (Aux -8.94 dB Diff Input) | \$0.02 | \$0.08 |
| 124 | 1 | `R169` | `48k7` | `R_0603_1608Metric` | Yageo | `RC0603FR-0748K7L` | 48.7 kOhm 1% 0.1 W 0603 Thick Film Resistor (U7B Floor 6.49V Fall / 6.79V Rise w/ 1M Hyst) | \$0.02 | \$0.02 |
| 125 | 1 | `R171` | `13k3` | `R_0603_1608Metric` | Yageo | `RC0603FR-0713K3L` | 13.3 kOhm 1% 0.1 W 0603 Thick Film Resistor (OPA1678 2.15V Bias Top) | \$0.02 | \$0.02 |
| 126 | 1 | `R173` | `1M` | `R_0603_1608Metric` | Yageo | `RC0603FR-071ML` | 1.0 MOhm 1% 0.1 W 0603 Thick Film Resistor (U7 ~27 mV / ~0.30 V Hysteresis Feedback) | \$0.02 | \$0.02 |
| 127 | 1 | `R174` | `10R` | `R_1206_3216Metric` | Yageo | `RC1206FR-0710RL` | 10 Ohm 1% 0.25 W 1206 Thick Film Resistor (Pre-Out Return Ground-Loop Lift, blocks CMC1 bypass) | \$0.05 | \$0.05 |

### 3.9 Thermistors (1 Lines / 1 Parts — \$0.12)

| Line | Qty | Designators | Value | Footprint | Manufacturer | MPN | Description | Unit | Ext |
|---:|---:|---|---|---|---|---|---|---:|---:|
| 128 | 1 | `NTC1` | `10k_NTC` | `R_0603_1608Metric` | Panasonic | `ERT-J1VG103FA` | 10 kOhm +/-1% B=3435 NTC Near TAS6584 | \$0.12 | \$0.12 |

---

## 4. V1 DNP (Do Not Populate) BOM & PCB Artwork Features

### 4.1 V1 DNP Protected Footprints (15 Lines / 26 Parts — Optional +\$5.20)

| Line | Qty | Designators | Value | Footprint | Manufacturer | MPN | Description | Unit | Ext |
|---:|---:|---|---|---|---|---|---|---:|---:|
| 129 | 1 | `U16` | `DP83825IRMQR` | `WQFN-24-1EP_3x3mm_P0.4mm_EP1.6x1.6mm` | Texas Instruments | `DP83825IRMQR` | Low-Power 10/100 Mbps RMII Ethernet PHY (V1 DNP) | \$1.55 | \$1.55 |
| 130 | 1 | `J13` | `J_ETH_ARJP11A_DNP` | `RJ45_Abracon_ARJP11A-MASA-B-A-EMU2` | Abracon | `ARJP11A-MASA-B-A-EMU2` | J13 [J_ETH] — RJ45 10/100 Integrated Magnetics Jack w/ LEDs (V1 DNP) | \$3.15 | \$3.15 |
| 131 | 1 | `C87` | `4.7nF` | `C_0603_1608Metric` | Murata Electronics | `GCM188R71H472KA37D` | 4.7 nF 50 V X7R Soft-Start / Split Term Cap | \$0.03 | \$0.03 |
| 132 | 2 | `C186, C187` | `100nF` | `C_0402_1005Metric` | Murata Electronics | `GRM155R71C104KA88D` | 100 nF 16 V X7R 0402 Logic Decoupling Cap | \$0.01 | \$0.02 |
| 133 | 1 | `C188` | `4.7uF` | `C_0603_1608Metric` | Murata Electronics | `GRM188R61C475KAAJD` | 4.7 uF 16 V X5R Bulk Cap | \$0.06 | \$0.06 |
| 134 | 2 | `C189, C190` | `100nF` | `C_0603_1608Metric` | Murata Electronics | `GRM188R71C104KA01D` | 100 nF 16 V X7R 0603 Decoupling Cap | \$0.02 | \$0.04 |
| 135 | 1 | `R40` | `1M0` | `R_1206_3216Metric` | Yageo | `RC1206FR-071ML` | DNP Crystal Feedback Bias | \$0.05 | \$0.05 |
| 136 | 2 | `R92, R93` | `60R4` | `R_0805_2012Metric` | Yageo | `RC0805FR-0760R4L` | Optional Bench Split Termination R1 (DNP) (+1 usage roles) | \$0.03 | \$0.06 |
| 137 | 5 | `R95, R115, R138, R152, R153` | `0R` | `R_0402_1005Metric` | Yageo | `RC0402JR-070RL` | Optional SDOUT Diagnostics Jumper (DNP) (+4 usage roles) | \$0.01 | \$0.05 |
| 138 | 1 | `R137` | `22R` | `R_0402_1005Metric` | Yageo | `RC0402FR-0722RL` | DNP 50MHz RMII Clock Series R | \$0.01 | \$0.01 |
| 139 | 1 | `R139` | `6k49` | `R_0603_1608Metric` | Yageo | `RC0603FR-076K49L` | DNP DP83825I RBIAS 1% Ref Resistor | \$0.02 | \$0.02 |
| 140 | 1 | `R140` | `1k5` | `R_0603_1608Metric` | Yageo | `RC0603FR-071K5L` | DNP MDIO Pull-Up | \$0.02 | \$0.02 |
| 141 | 2 | `R141, R142` | `10k` | `R_0603_1608Metric` | Yageo | `RC0603FR-0710KL` | DNP PHY Reset Pull-Down (+1 usage roles) | \$0.02 | \$0.04 |
| 142 | 1 | `R143` | `470R` | `R_0603_1608Metric` | Yageo | `RC0603FR-07470RL` | DNP Link LED Series R | \$0.02 | \$0.02 |
| 143 | 4 | `R144, R145, R146, R147` | `49R9` | `R_0603_1608Metric` | Yageo | `RC0603FR-0749R9L` | DNP MDI 49.9 Ohm Termination | \$0.02 | \$0.08 |

### 4.2 PCB Artwork / Non-BOM Features (12 Placements — \$0.00 Purchased)

| Qty | Designators | Footprint | MPN | Description |
|---:|---|---|---|---|
| 4 | `H1, H2, H3, H4` | `MountingHole_3.2mm_M3_Pad_Via` | `MH-M3-3.2MM` | 3.2 mm M3 Mounting Pad stitched to CHASSIS_GND (No Component) |
| 8 | `TP1, TP2, TP3, TP4, TP5, TP6, TP7, TP8` | `TestPoint_Pad_D1.0mm` | `TP-SMD-1.0MM` | 1.0 mm Test Point Copper Pad (No Component) |

---

## 5. PCB Fabrication, DFM & Marine Conformal Coating Rules

- **Stackup & Copper Weight:** 4-layer FR-4 (`Tg >= 170 °C`), ENIG surface finish, **`2 oz` outer / `1 oz` inner** copper weight (`L1` Signal/Power -> `L2` Split Ground `GND` / `PGND` / `AGND` -> `L3` Power Rails + Impedance Signals -> `L4` Secondary Signal/Thermal). `2 oz` outer copper limits Class-D BTL output trace heating and provides wide low-inductance high-current pours around `J1`, `Q1/Q2`, `U8`, and `U12` (`SLOA337` LC stages).
- **NMEA 2000 Galvanic Isolation Moat (`Sheet 03`):** Maintain **`>= 2.5 mm`** copper-free keepout across all 4 layers beneath `U4` (`ISO1042DWVR`, `SOIC-8 Wide` `8.0 mm` creepage) separating MCU `GND`/`3V3_DIG` from isolated bus `GND_ISO`/`5V0_N2K`. Only `U4` crosses the moat; `C1` (`10 nF 2 kV`) + `R3` (`1 MΩ`) and `C88` (`10 nF 2 kV`) + `R94` (`1 MΩ`) bridge `GND`/`N2K_SHIELD` to `CHASSIS_GND` with >= `2.0 mm` clearance.
- **BGA Escape (`U1` `MIMXRT1176CVM8A`, `0.8 mm` pitch `17x17` MAPBGA-289):** `0.35 mm` NSMD ball pads, `0.20 mm` finished drill / `0.40 mm` microvia/through-via capture pad, `0.10 mm` (`4 mil`) trace/space under BGA breakout; internal `DCDC_ANA` / `VDD_SOC` / `VDD_LPSR` decoupling caps on `L4` directly beneath the BGA courtyard.
- **Controlled Impedance Targets:** MIPI-DSI `100 Ω` differential (`J10`), USB 2.0 `90 Ω` differential (`J8`), NMEA 2000 `120 Ω` differential (`U4`–`L4`–`J4`), FM RF antenna `75 Ω` single-ended coplanar waveguide (`J5`–`L22`–`U15`), QSPI `50 Ω` single-ended length-matched within `±1.5 mm` (`U1`–`U2`, series `R74 = 22 Ω` close to `U1`).
- **Thermal Management & Marine Conformal Coating:** `U12` (`TAS6584QPHDRQ1`, `HTQFP-64` **Top-Side Exposed Pad**) couples directly upward via `Laird Tflex HD90000` (`1.5 mm`, `7.5 W/m·K`) gap pad to an internal aluminum boss milled onto the `Hammond 1550Z120FBK` lid (`RθJC_top` heat path). Mask `J1..J13`, `JP1`, and the top exposed copper pad of `U12`, then apply **MG Chemicals `419D` acrylic conformal coating** (MIL-I-46058C / IPC-CC-830B) across both sides of the PCBA for salt-fog corrosion immunity.
