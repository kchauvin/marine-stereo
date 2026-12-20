# Open-Source Marine NMEA 2000 Black-Box Stereo — V1 System Specification

> [!NOTE]
> This specification targets a **V1 headless marine black-box receiver/amplifier** engineered for hard-switched DC boat breaker panels (`7–36 V DC`), galvanic NMEA 2000 isolation, and full PCB-level protection for a **V2 local MIPI-DSI display** and physical helm controls.

---

## 1. System Overview & Design Goals

Unlike automotive head units (which require complex 3D GPUs for CarPlay/Android Auto, CAN ignition wake-up sequencing, and multi-gigabyte eMMC/LPDDR4 stacks), a dedicated marine black-box audio unit benefits from a **pure-RTOS crossover MCU executing directly from NOR Flash (XIP)**. This yields sub-250 ms cold-boot latency when a vessel's main breaker is flipped on, zero filesystem corruption risk on abrupt power loss, and deterministic single-chip handling of NMEA 2000 traffic and multi-zone DSP routing.

| Parameter | V1 Specification Target | Notes / Engineering Rationale |
| :--- | :--- | :--- |
| **Form Factor (V1)** | Headless Black Box (`IP67` / `IP68`) | `Hammond 1550Z120FBK` flanged die-cast aluminum housing + ePTFE breather vent + passive Class-D thermal bridge |
| **V2 Upgrade Path** | Local `2-lane MIPI-DSI` + Controls | Unpopulated internal FPC & UI headers on V1 PCB; zero mainboard redesign required |
| **Primary MCU / SoC** | **Locked: `MIMXRT1176CVM8A`** | 1 GHz Cortex-M7 + 400 MHz Cortex-M4 (`MAPBGA-289`), hardware ASRC, 2D GPU, FlexCAN, MIPI-DSI, RMII |
| **Operating System** | **Zephyr RTOS** (Apache-2.0) | Dual-core AMP (`M4` real-time N2K/safety + `M7` DSP/audio/UI); open-source GCC/CMake |
| **Supply Input** | `7.0 V – 36.0 V DC` continuous | Covers sagging 12 V cranking/windlass rails and 24 V LiFePO4/lead-acid equalization (`31–32 V`) |
| **Surge & Polarity** | Reverse to `-60 V`; Clamp at `38 V` | Active ideal diode + surge stopper protects against 24 V LiFePO4 BMS alternator load dump |
| **Power Management** | 2-Wire Hard-Switched Breaker Tolerant | No `ACC`/`IGN` wire; no CAN wake; FRAM config storage; `< 1 ms` fast `/HW_MUTE` before sag |
| **Vessel Control Bus** | Galvanically Isolated **NMEA 2000** | `M12` Micro-C (`CAN3`), `1 LEN` (`< 20 mA` bus draw), standard Entertainment + Fusion-Link PGNs |
| **Audio Inputs** | Bluetooth Classic, FM + RDS, 1x RCA In | `BM83` (`A2DP`/`AVRCP`), `TEF6686` FM (`I2S`, Motorola `DIN 41585` pigtail), pseudo-differential `PCM1862` RCA Line-In |
| **Speaker Outputs** | `4x50 W` Class-D (`TI TAS6584QPHDRQ1`) | **Zone 1** (Ch 1–2) & **Zone 2** (Ch 3–4); 2.1 MHz switching to protect Marine VHF Ch 16 |
| **Pre-Amp & Trigger** | 1x Stereo RCA Pre-Out + `12 V REM_OUT` | Capless `2.1 Vrms` ground-centered (`PCM5102A-Q1`, Zone 3 / Sub); short-protected `12 V` trigger |
| **Ethernet (V1 DNP)** | `10/100BASE-TX` RMII footprint | Unpopulated `DP83825I` PHY + MagJack footprints for future Signal K / MFD HTML5 apps |

---

## 2. System Block Diagram

```mermaid
flowchart LR
    subgraph PWR["Power Front-End (7-36V Switched Breaker)"]
        VBAT["7-36V DC Breaker Input"] --> CMC["Common-Mode Choke and Pi Filter"]
        CMC --> PROT["TI LM74800-Q1 Ideal Diode and 38V Surge Stopper"]
        CMC --> DETECT["TI LM393LV-Q1 Droop and 6.7V Floor Detector"]
        DETECT -->|"/HW_MUTE (Instant Pull-Low)"| AMP
        DETECT -->|"/HW_MUTE (XSMT)"| DAC
        PROT -->|"PVDD (7-38V Protected)"| AMP["TI TAS6584QPHDRQ1 (4x50W Class-D)"]
        PROT -->|"VIN_PROT"| BUCK5["TI LM61460-Q1 (5.0V 3A Buck)"]
        PROT -->|"VIN_PROT"| REMLDO["TI TPS7B7702-Q1 (Dual 12V Protected LDO)"]
        REMLDO -->|"Ch1: 12V REM_OUT"| EXTA["External Amp Remote Trigger"]
        REMLDO -->|"Ch2: 12V ANT_PWR"| FMANT["Active FM Antenna Feed"]
        BUCK5 --> BUCK33["TPS62903-Q1 (3.3V Digital Buck)"]
        BUCK5 --> AVDDLDO["TPS7A2033 (3.3V Ultra-Low-Noise AVDD)"]
    end

    subgraph CORE["Compute Core (NXP i.MX RT1176CVM8A Crossover MCU)"]
        MCU["MIMXRT1176CVM8A (1GHz M7 + 400MHz M4 + HW ASRC)"]
        NOR["16MB QSPI NOR Flash (Read-Only XIP)"] <-->|"FlexSPI1"| MCU
        FRAM["FM24CL16B 16Kb FRAM (Zero-Corrupt Config)"] <-->|"LPI2C1"| MCU
    end

    subgraph N2K["Isolated NMEA 2000 Interface"]
        M12["M12 Micro-C Backbone Drop"] -->|"NET-S (9-16V)"| N2KLDO["TPS7A1633-Q1 (3.3V Bus-Side LDO)"]
        M12 <-->|"CANH / CANL"| ISOCAN["TI ISO1042-Q1 (5kVrms Isolated CAN)"]
        N2KLDO --> ISOCAN
        ISOCAN <-->|"CAN3 TXD / RXD"| MCU
    end

    subgraph AUDIO_IN["Digital and Analog Audio Sources"]
        BT["Microchip BM83 (BT 5.0 A2DP / AVRCP)"] -->|"SAI2 RX + LPUART2"| MCU
        FM["NXP TEF6686 FM Tuner (RDS)"] -->|"SAI3 RX + LPI2C2"| MCU
        RCAIN["Stereo RCA Line-In"] --> DIFF["OPA1678-Q1 Pseudo-Diff Stage"]
        DIFF --> ADC["TI PCM1862 (24-bit ADC)"]
        ADC -->|"SAI1 RX (Sync)"| MCU
    end

    subgraph AUDIO_OUT["Audio Output Stages"]
        MCU -->|"SAI1 TX (TDM4) + LPI2C2"| AMP
        AMP -->|"LC Filter + CM Choke"| SPK["Zone 1 and Zone 2 Speakers"]
        MCU -->|"SAI2 TX (I2S)"| DAC["TI PCM5102A-Q1 (2.1Vrms Capless DAC)"]
        DAC --> RCAOUT["Zone 3 or Sub RCA Pre-Outs"]
    end

    subgraph EXP["V1 DNP and V2 Local Display Expansion"]
        MCU -.->|"RMII (DNP in V1)"| PHY["DP83825I PHY + RJ45 MagJack (DNP)"]
        MCU -->|"2-Lane MIPI-DSI + LPI2C3 + BL_PWM"| JDSI["J_DSI 22-Pin FPC (V2 Display)"]
        MCU <-->|"Quad Enc + 4x GPIOs"| JUI["J_UI 8-Pin Header (V2 Rotary/Keys)"]
    end
```

---

## 3. SoC / Crossover MCU Architecture

### 3.1 Locked Selection: NXP i.MX RT1170 (`MIMXRT1176CVM8A`, `MAPBGA-289`)

Because Video Projection (CarPlay/Android Auto) and Wi-Fi streaming are intentionally excluded, an applications processor with external LPDDR4, eMMC, and multi-channel PMICs introduces unnecessary failure modes and multi-second boot delays on a switched breaker. The **NXP i.MX RT1176 (`MIMXRT1176CVM8A`)** is locked as `U1` (see the full ball-level pinmux in [pinmux_and_netlist.md](pinmux_and_netlist.md)):

* **Built-In Hardware ASRC (Asynchronous Sample Rate Converter):** Every digital audio source has its own clock domain—the Bluetooth module (`BM83`) tracks the phone's Bluetooth link clock, the `TEF6686` FM tuner tracks its crystal/RF carrier, and the local `PCM1862` ADC + `TAS6584QPHDRQ1` + `PCM5102A-Q1` run off a local `48 kHz` master clock (`SAI1`/`SAI2 TX`). The RT1176's hardware ASRC pairs seamlessly resample incoming `SAI2 RX` (`BM83`) and `SAI3 RX` (`TEF6686`) streams to `48 kHz` with zero CPU overhead and zero periodic buffer slips or clicks, while `SAI1 RX` (`PCM1862`) locks synchronously to `SAI1 TX` with no ASRC needed.
* **Dual-Core Asymmetric Multiprocessing (AMP) Partitioning in Zephyr RTOS:**
  * **Cortex-M4 (400 MHz):** Dedicated to real-time deterministic bus and hardware supervision:
    * `FlexCAN3` (`CAN3` on `N6`/`R6` LPSR bank) NMEA 2000 stack (250 kbps CAN 2.0B, ISO 11783 address claiming, Fast-Packet assembly/tx, Fusion-Link PGN translation).
    * Continuous `LPI2C2` polling of `TAS6584QPHDRQ1` thermal warnings, DC offset, short/open speaker diagnostics, and clip flags.
    * `LPADC1` (`0–1.8 V`) monitoring of protected `VBAT` voltage, `ANT_PWR` load sense, and Class-D PCB NTC temperature, plus hardware watchdog servicing.
  * **Cortex-M7 (1 GHz, 512 KB TCM + 2D PXP/VG-Lite GPU):** Dedicated to audio processing and HMI:
    * 3-zone audio mixing matrix using CMSIS-DSP (independent Zone 1 / Zone 2 / Pre-Out gain, balance, 5-band parametric EQ, selectable `80 Hz`/`100 Hz`/`120 Hz` high-pass/low-pass subwoofer crossover on Pre-Out, and dynamic `VBAT`-aware RMS soft-limiting on 24 V vessels).
    * Bluetooth `AVRCP 1.6` UART state machine (`LPUART2` — now-playing title/artist/album, play/pause/skip) and `TEF6686` FM tuning + RDS PS/RT parsing (`LPI2C2`).
    * **V2 Ready:** Native 2-lane `MIPI-DSI` host controller + 2D vector/pixel GPU (`PXP`/`VGLite`) driving **LVGL** at 60 fps on a 480×272 or 800×480 IPS panel out of internal 2 MB SRAM (zero external SDRAM needed).
* **Hard-Switch Immunity & Memory Map:**
  * **Code Storage:** `16 MB` QSPI NOR Flash (`IS25LP128F-JBLE`) mapped read-only on `FlexSPI1` (`GPIO_SD_B2_05..11`) for eXecute-In-Place (XIP). Dual-bank **MCUboot** slots allow safe firmware updates over NMEA 2000, USB-C service port, or optional Ethernet without bricking on power cut.
  * **Persistent Settings:** `FM24CL16B` **16-Kbit I²C FRAM** (`LPI2C1`) stores active zone volumes, source selection, FM station presets, EQ profiles, and NMEA 2000 instance IDs. FRAM writes complete instantaneously at bus speed with no page-erase delay and 10¹⁴ endurance—completely immune to mid-write DC breaker shutoff.

### 3.2 Historical Trade Study Alternative (Not Selected for V1): Espressif ESP32-P4 (`ESP32-P4NRW32`)

For hobbyist builders optimizing purely for hand-solderable assembly and lowest BOM cost rather than automotive qualification:

| Attribute | NXP i.MX RT1170 (`MIMXRT1176`) — *Primary* | Espressif ESP32-P4 (`ESP32-P4NRW32`) — *Alt* |
| :--- | :--- | :--- |
| **Package** | `289-MAPBGA` (`0.8 mm` pitch, 4–6 layer PCB) | `104-pin QFN` (`32 MB` PSRAM stacked inside package) |
| **CPU / GPU** | 1 GHz M7 + 400 MHz M4, 2D GPU | Dual 400 MHz RISC-V, 2D Pixel Accelerator |
| **Clock Bridging** | **Hardware ASRC** (zero-jitter multi-source mixing) | Software `libsamplerate` / fixed-point polyphase SRC on Core 1 |
| **Temp / Qual** | Automotive/Industrial (`-40 °C` to `+105 °C` Ta) | Commercial/Industrial (`-40 °C` to `+85 °C`) |
| **RTOS Support** | First-class **Zephyr RTOS** + MCUXpresso | ESP-IDF + Upstream **Zephyr RTOS** |

---

## 4. All-Digital Audio Signal Chain (Including Simple RCA Pre-Outs)

Routing all sources into the MCU as digital `I2S` streams eliminates analog switching ICs, ground-coupled crosstalk, and mechanical pot noise, while enabling NMEA 2000 per-zone EQ and MFD volume synchronization.

### 4.1 Stereo RCA Pre-Out & `12 V REM_OUT` (Minimal Complexity Design)

Adding stereo RCA Pre-Outs adds only **two ICs** and requires no dual-rail (`±12 V`) analog power supply:

1. **Capless Line-Out DAC (`TI PCM5102A-Q1`, `TSSOP-20`):**
   * Powered from a single `3.3 V` rail (`3.3V_AVDD`); an internal charge pump generates `-3.3 V` to deliver a true **ground-centered `2.1 Vrms`** stereo output (`112 dB` SNR, `-93 dB` THD+N) capable of driving `< 1 kΩ` loads directly through simple `470 Ω` + `2.2 nF` RC EMI filters—**no bulky DC-blocking electrolytic capacitors** and no op-amp buffer stage needed.
   * **3-Wire `I2S` (`BCK`, `LRCK`, `DATA`):** Internal PLL synthesizes its own modulator clock from `BCK`, saving an `MCLK` trace. Configured via hardware strapping pins (zero I2C driver code required).
   * **Zero-Pop Hardware Mute:** The `XSMT` pin ties directly to the `/HW_MUTE` supervisor signal (see §5.2) for click-free `104`-sample soft-ramp mute before rails drop.
   * Software-configurable in the M7 DSP matrix as either **Zone 3 Full-Range Stereo** or **Summed LPF Subwoofer Output** (`50–120 Hz` 4th-order Linkwitz-Riley).
2. **Short-Protected `12 V REM_OUT` & Active Antenna Feed (`TI TPS7B7702-Q1`):**
   * Dual-channel automotive `4.5–40 V` LDO (`HTSSOP-16`) rated for `45 V` load dump, reverse-battery protection to `-40 V`, and **output short-to-battery / short-to-ground protection**.
   * **Channel 1 (`REM_OUT`):** Regulated to `12.0 V` (up to `300 mA`) to turn on external marine tower/subwoofer amplifiers safely even when the vessel is running on a **24 V or 36 V house bank**, while still passing `~6.7 V+` reliably if a 12 V battery sags to `7 V`.
   * **Channel 2 (`ANT_PWR`):** Optional software-switched `12.0 V` bias-tee feed for active marine FM antennas, with built-in analog current sensing to flag an open or shorted FM antenna coax fault.

### 4.2 `4x50 W` Class-D Speaker Stage (`TI TAS6584-Q1`)

* **Wide Direct-Battery Supply (`4.5 V – 45 V`):** Connects directly to the surge-clamped `PVDD` rail (`7–38 V`), eliminating a high-current 200 W DC-DC converter.
* **Voltage-Adaptive Output & Speaker Protection:**
  $$P_{\text{RMS, 4}\Omega} \approx \frac{(V_{\text{PVDD}} \cdot 0.92)^2}{2 \times 4\,\Omega}$$
  * On a **12 V nominal (`14.4 V` charging)** boat: Delivers `~22 W` clean RMS (`< 1%` THD) or `45–50 W` peak/2 Ω per channel—identical to commercial 4x50W marine/DIN head units (`15 A` max fuse budget).
  * On a **24 V nominal (`28.8 V` charging)** boat: Capable of `> 85 W` RMS into 4 Ω, so the M7 DSP continuously reads `VBAT` via ADC and engages a transparent **dynamic RMS limiter** capping continuous output at `50 W/ch` into 4 Ω (configurable in settings for high-power speakers) to protect standard coaxial marine speakers and prevent thermal shutdown.
* **Marine VHF Band (156–162 MHz) EMI Compliance:**
  * Configured at **2.1 MHz** switching frequency (`TAS6584-Q1` supports `2.1 MHz` out-of-band switching), followed by full **LC reconstruction filters** using **shielded molded inductors** (e.g., Würth `WE-MAPI` / Coilcraft `XAL`), high-frequency RC snubbers on switch nodes, and common-mode speaker chokes right at the harness connector.
  * Grounded die-cast aluminum housing + tight `PVDD` ceramic decoupling (`4x 10 µF / 50 V X7R` placed within 2 mm of pins) prevents radiated EMI from breaking squelch on helm VHF radios (`Ch 16`) and minimizes compass-safe distance.

### 4.3 Audio Inputs

* **FM Radio (`NXP TEF6686HN/V205`):** Single-chip automotive/marine DSP tuner (`87.5–108 MHz`, RDS/RBDS decoder, multipath noise blanking). Outputs `48 kHz` `I2S` to `SAI3` (`SAI3_RX_DATA`) and receives control/station metadata (`PS`/`RT`/`PTY` + RSSI) over `LPI2C2`. Fed by a sealed Motorola-style (`DIN 41585`) FM antenna pigtail through a `Lapp SKINTOP` cable gland into a low-capacitance (`< 0.5 pF`) ESD/surge diode array (`ESD101`/`PESD5V0U1BL`) and DC-blocking capacitor.
* **Stereo RCA Line-In (`OPA1678-Q1` + `TI PCM1862`):**
  * Marine vessels frequently suffer ground offsets between cabin TVs/auxiliary sources and helm electronics. Instead of tying RCA shields directly to `GND`, feed both hot and shield legs symmetrically through `22 µF 25 V` `105 °C` bi-polar audio electrolytics (`UUP1E220MCL1GS`, `f_c = 0.19–0.26 Hz`, `> 56 dB` 50/60 Hz CMRR) into a **`0.357×` (`-8.94 dB`, `28 kΩ / 10 kΩ`) pseudo-differential `OPA1678-Q1` receiver** (`100 Ω || 100 nF` shield-to-`AGND` reference) biased from a dedicated `2.15 V` `5V_AVDD` divider (`OPA_VBIAS`, `13.3 kΩ / 10 kΩ`, decoupled from `U14.6 VREF`), keeping both guaranteed `V_CM` (`1.36–2.93 V ⊂ [0.50, 3.00] V`) and `V_OUT` (`1.09–3.21 V ⊂ [0.80, 4.20] V`) clean at `2.1 Vrms` (`2.29 Vrms` max). Outputs AC-couple via `22 µF` bi-polar caps into the `TI PCM1862` 24-bit `I2S` ADC (`103 dB` SNR, `LPI2C2` programmable gain `-12 dB` to `+32 dB`; default **`+9 dB`** restores `+0.06 dB` unity at `2.1 Vrms`).
* **Bluetooth Classic Audio (`Microchip BM83SM1-00AA`):**
  * Pre-certified modular RF solution (`FCC`/`CE`/`ISED`/`BT SIG`) supporting `Bluetooth 5.0`, `A2DP 1.3` (`SBC`/`AAC`) over `I2S` (`SAI2`), and `AVRCP 1.6` metadata + transport controls over `LPUART2`.
  * **RF Requirement:** Uses the onboard **U.FL / IPEX connector** routed via a `250 mm` `50 Ω` coax pigtail (`Amphenol RF 095-902-587-250`) to a bulkhead waterproof **IP67 RP-SMA 2.4 GHz stub antenna** on the aluminum enclosure so the cast housing never attenuates Bluetooth signal below-deck.

---

## 5. `7–36 V` Switched Power & Anti-Pop Protection Architecture

### 5.1 Input Filtering & Active Surge Stopper

```mermaid
flowchart LR
    BREAKER["Boat DC Breaker (7-36V)"] --> FUSE["15A Blade / Resettable Breaker"]
    FUSE --> CMC["Common-Mode Choke and TVS"]
    CMC --> SENSE["Dual-Comparator Droop/Floor (LM393LV-Q1)"]
    CMC --> Q1["Back-to-Back 100V N-FETs"]
    Q1 <-->|"Gate Drive and OV Clamp"| LM74["TI LM74800-Q1 Controller"]
    Q1 --> BULK["2x 470uF 50V Low-ESR Bulk Caps"]
    BULK -->|"PVDD (Clamped <= 38V)"| LOADS["TAS6584-Q1 + LM61460-Q1 + TPS7B7702-Q1"]
```

1. **Reverse Polarity & Overvoltage Clamp (`TI LM74800-Q1`):** Drives back-to-back `100 V` automotive N-channel MOSFETs (`< 3 mΩ` `RDS(on)` each, e.g., `NVMFS5C612NL` or `SQJA02EP` 100 V variant) with an external `OV` divider set to **clamp/regulate at `38.0 V`**.
   * **Reverse Battery:** Blocks negative potentials down to `-60 V` with virtually zero voltage drop (`< 45 mV` at `15 A`, vs. `> 7 W` heat loss in a Schottky diode).
   * **24 V LiFePO4 Alternator Load Dump:** If a lithium house bank's BMS disconnects mid-charge, an alternator spike (`60–100 V`) is clamped by a front-end `SMBJ36CA` / `5.0SMDJ36A` TVS + `LM74800-Q1` gate regulation, holding downstream `PVDD` safely below `38–40 V` (well within the `45 V` operating / `50 V` abs-max limits of `TAS6584-Q1`, `LM61460-Q1`, and `TPS7B7702-Q1`).
2. **Conducted EMI Filtering:** Compact input common-mode choke (**Pulse Electronics `PH9455.105NL`**, `1.0 mH`, `22 A`, `30×19 mm`, RTV-retained for marine vibration) + `X7R` Pi filter (`IEC 60945` / `CISPR 25` Class 5 baseline) keeps Class-D and buck switching hash off the boat's DC distribution bus (protecting depth sounders and VHF radios sharing the house bank). Pre-out return (`J3.6` `PRE_OUT_RET`) lifts from `AGND` via `10 Ω 1206 || 100 nF` so external-amp DC battery return currents cannot bypass `CMC1`.

### 5.2 Zero-Pop Hard Breaker Shutdown Circuit

When a boater flips off the stereo's panel DC breaker, the power supply disappears abruptly with zero warning over CAN or `ACC`:
* A `250 V` reverse-blocking diode (`BAS21HT1G`) feeds two resistor dividers into **`U7` (`TI LM393LVQDGKRQ1`, `600 ns` open-drain dual rail-to-rail comparator)** powered from `5V_SYS`:
  * **Channel 1 (Automatic 12 V / 24 V Fast Relative-Droop):** Compares fast sense `PF_FAST` (`100 kΩ / 10 kΩ`, `τ = 91 µs`) against a `0.778×` RC-lagged envelope `PF_ENV` (`133 kΩ / 10 kΩ || 10 µF`, `τ = 93 ms`). On breaker turn-off—even on a dedicated breaker where `VIN_RAW` tracks `PVDD` downward—a `~23%` fast sag (`~9.75 V` from `12.8 V`, `~19.7 V` from `25.6 V`) trips `/HW_MUTE` low in `600 ns` before clipping while tolerating `15 A` bass peaks on resistive marine harnesses (`> 200 mΩ`).
  * **Channel 2 (Absolute `6.49 V` Fall / `6.79 V` Rise Brownout Floor + Hysteresis):** Compares `PF_FAST` against a fixed `0.565 V` reference (`PF_REF` from `3V3_DIG` via `48.7 kΩ / 10 kΩ`), with `R173 = 1.0 MΩ` positive feedback from `/HW_MUTE` to `PF_FAST` adding **`~27 mV` (`~0.30 V` input) snap hysteresis** on both comparators. Worst-case falling trip (`~6.25 V`) stays clearly above `LM74800-Q1`'s max `5.81 V` UVLO-falling threshold (`R7 = 24.9 kΩ`), eliminating both chatter and the UVLO/mute race.
* Once `/HW_MUTE` pulls low, `TAS6584QPHDRQ1` (`STBY_N`) immediately halts Class-D switching while `PCM5102A-Q1` (`XSMT`) executes its `104`-sample (`2.17 ms`) clickless soft-mute; cutting Class-D load early preserves `> 45–200 ms` hold-up in the `940 µF` bulk caps for mute completion and FRAM state flush. Firmware also monitors `ADC_VBAT_MON` (`PVDD`) against a slow IIR envelope (`> 20%` droop / `< 6.6 V` floor, `3` stable recovery samples) as a secondary backup.

### 5.3 Downstream Power Tree

| Rail | Regulator IC | Input Range | Output Current | Consumers |
| :--- | :--- | :--- | :--- | :--- |
| **`PVDD`** | `LM74800-Q1` (Protected `VBAT`) | `7.0 – 38.0 V` | `15 A` peak | `TAS6584-Q1` speaker power stage |
| **`5V_SYS`** | `TI LM61460-Q1` (`60 V` Sync Buck) | `7.0 – 38.0 V` | `3.0 A` cont. | `3.3 V` rails, V2 MIPI-DSI backlight boost, USB-C service port |
| **`12V_REM`** | `TI TPS7B7702-Q1` (Dual LDO) | `7.0 – 38.0 V` | `2x 300 mA` | Ch1: External amp `REM_OUT`; Ch2: Active FM antenna |
| **`3V3_DIG`** | `TI TPS62903-Q1` (`17 V` Sync Buck) | `5.0 V` | `3.0 A` | `i.MX RT1176` core/IO, QSPI NOR, FRAM, `BM83` BT, `TEF6686` dig |
| **`3V3_AVDD`** | `TI TPS7A2033` (`7 uVrms` LDO) | `5.0 V` (`FB1`) | `300 mA` | `PCM5102A-Q1` DAC, `PCM1862` ADC (`3.3 V`), `TEF6686` RF/audio |
| **`5V_AVDD`** | `10 Ω` RC Post-Filter | `5V_SYS` | `< 50 mA` | `OPA1678-Q1` Aux-In op-amp (`U17`, `0.357×` diff stage, dedicated `2.15 V` `OPA_VBIAS` divider) |
| **`5V0_N2K`** | `TI TPS7A1650-Q1` (`60 V` uPower LDO) | `9.0 – 16.0 V` (`NET-S`) | `< 20 mA` (`1 LEN`) | Galvanically isolated bus side (`VCC2`, `4.5–5.5 V` ROC) of `ISO1042DWVR` |

---

## 6. Galvanically Isolated NMEA 2000 & Software Stack

### 6.1 Galvanic Isolation & Failsafe Bus Behavior

* **Transceiver:** **`TI ISO1042DWVR`** (`5000 Vrms` SiO₂ isolation, `±70 V DC` bus fault protection, `±30 V` common-mode range).
* **Ground Separation:** `GND_ISO` (`NET-C`) on the 5-pin **M12 Micro-C** drop connector never touches the stereo's `GND_PWR` or aluminum chassis (`> 2.5 mm` PCB creepage/clearance isolation moat under `ISO1042-Q1`). This prevents starter/thruster/amp return currents from flowing through the 22 AWG NMEA 2000 backbone.
* **Switched-Breaker Bus Safety:** Because `VCC2` is powered by the vessel's N2K backbone (`NET-S` via **`TPS7A1650-Q1` `5V0_N2K`**) and `VCC1` is powered by the stereo's `3V3_DIG`, whenever the stereo's DC breaker is turned **OFF** (`VCC1 = 0 V`), `ISO1042-Q1` guarantees high-impedance passive recessive outputs on `CANH`/`CANL`—zero interference with chartplotters, autopilots, or instruments while the stereo is switched off.

### 6.2 Firmware Stack & MFD Interoperability (Zephyr RTOS)

* **CAN Library:** Base NMEA 2000 layer adapted from `ttlappalainen/NMEA2000` (MIT license) or a native Zephyr `canbus` / ISO 11783 transport service.
* **Mandatory Core PGNs:** `59392` (ISO Ack), `59904` (ISO Request), `60160`/`60416` (ISO TP), `60928` (Address Claim — Device Class `85` *Entertainment*, Function `130` *Audio*), `126208` (Group Function), `126464` (PGN List), `126996` (Product Info), `126998` (Config Info), plus `130316`/`127508` Rx optional (or backlight sync `126720` / `130845` for V2 DSI dimming).
* **Dual Media Control Surface:**
  1. **Fusion-Link Emulation (Default On):** Implements `PGN 130820` (zone status, active source, play/pause state, track title/artist/album/station name, volume/mute per zone) and `PGN 126720` (transport play/pause/next/prev, source cycle, per-zone volume/mute). This gives **out-of-the-box native audio bar control** on **Garmin GPSMAP/ECHOMAP, Simrad/Lowrance/B&G, Raymarine Axiom, Furuno TZtouch**, and **Signal K (`signalk-fusion-stereo` / `signalk-jukebox`)**.
  2. **Standard NMEA 2000 Entertainment PGNs:** Implemented alongside Fusion-Link (toggleable via configuration PGN or USB/Web console) for strict NMEA 2000 generic clients.

---

## 7. V1 DNP Ethernet & V2 Local MIPI-DSI Protection

### 7.1 Ethernet Footprint (DNP in V1)

* Route the 9-signal `RMII` bus (`TXD0`, `TXD1`, `TX_EN`, `RXD0`, `RXD1`, `CRS_DV`, `RX_ER`, `REF_CLK_50M`, `MDIO`/`MDC`) from `i.MX RT1176` `ENET1` to an unpopulated **`TI DP83825I`** (`3x3 mm` QFN-24, `10/100` RMII PHY) and an unpopulated RJ45 integrated-magnetics jack (or M12 D-coded footprint).
* **V1 Cost:** \$0.00 BOM; simply leave the enclosure faceplate blank in V1 and populate the PHY/magnetics whenever ready to add **Signal K WebSocket**, **Garmin OneHelm / Navico HTML5 MFD App**, or network OTA updates.

### 7.2 V2 Local MIPI-DSI & Helm Controls Expansion

Protect two internal board-edge connectors on V1 (placed where a V2 front bezel PCB/panel would mate):

1. **`J_DSI` — 22-Pin `0.5 mm` Pitch FFC/FPC Connector (Raspberry Pi / Waveshare DSI Pinout):**
   * Carries `DSI_D0±`, `DSI_D1±`, `DSI_CLK±` (differential `100 Ω` impedance-matched pairs, length-matched within `±0.5 mm`, ESD array `TPD4E05U06` footprints near connector), `I2C3_SDA`/`SCL` + `TOUCH_INT` + `TOUCH_RST` (capacitive touch), `BL_PWM` + `DISP_EN`, `5V_SYS`, `3V3_DIG`, and `GND`.
   * *Why RPi 22-pin DSI pinout?* Allows immediate V2 prototyping with commercially available `2.8"`, `3.5"`, or `4.3"` sunlight-readable optically bonded DSI panels before spinning a custom marine-bonded glass LCD assembly.
2. **`J_UI` — 8-Pin Locking Header (Molex PicoBlade / JST-GH):**
   * `ENC_A`, `ENC_B`, `ENC_PUSH` (hardware debounced/RC-filtered quadrature rotary volume/select encoder) + 4x discrete GPIO button inputs (`POWER/MUTE`, `SOURCE`, `ZONE`, `BACK/FAV`) + `3V3_DIG` / `GND`.

---

## 8. Preliminary Core IC Bill of Materials (BOM)

*(Estimated 100-unit pricing in USD for active silicon; excludes passives, PCB, enclosure, and waterproof connectors.)*

| Subsystem | RefDes | Part Number | Role | Package | Est. Unit Cost |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Compute** | `U1` | `MIMXRT1176CVM8A` | Dual-core MCU (1 GHz M7 + 400 MHz M4, ASRC, DSI) | `MAPBGA-289` | \$12.40 |
| **Memory** | `U2` | `IS25LP128F-JBLE` | 16 MB QSPI NOR Flash (XIP firmware) | `SOIC-8` | \$1.45 |
| **Config** | `U3` | `FM24CL16B-GTR` | 16-Kbit `I2C` FRAM (corruption-proof settings) | `SOIC-8` | \$1.65 |
| **N2K CAN** | `U4` | `ISO1042DWVR` | `5 kVrms` galvanically isolated CAN transceiver | `SOIC-8 Wide` | \$2.45 |
| **N2K LDO** | `U5` | `TPS7A1650DGNR` | `60 V` ultra-low-`Iq` `5.0 V` bus-side LDO (`5V0_N2K`) | `MSOP-8-EP` | \$1.35 |
| **Protection** | `U6` | `LM74800QDRRRQ1` | Ideal diode + `37.4 V` surge stopper (`+2x 100V FETs`) | `WSON-12` | \$1.65 |
| **Anti-Pop** | `U7` | `LM393LVQDGKRQ1` | Dual `600 ns` relative-droop + `6.49 V` floor supervisor (`~0.30 V` hyst, `/HW_MUTE`) | `VSSOP-8` | \$0.48 |
| **Main Buck** | `U8` | `LM61460AASQRJRRQ1` | `3–36 V` (42 V max) `5.0 V @ 3 A` sync buck | `VQFN-14` | \$3.85 |
| **Logic Buck** | `U9` | `TPS62903QRYTRQ1` | `3.3 V @ 3 A` adjustable sync buck (ext `FB` + `PG`) | `VQFN-9` | \$1.45 |
| **Analog LDO** | `U10` | `TPS7A2033PDQNR` | Ultra-low-noise `3.3 V` LDO for ADC/DAC/FM | `X2SON-4` | \$0.38 |
| **`12V` Trigger** | `U11` | `TPS7B7702QPWPRQ1` | Dual `12 V` protected LDO (`REM_OUT` + `ANT_PWR`) | `HTSSOP-16` | \$2.15 |
| **Class-D Amp** | `U12` | `TAS6584QPHDRQ1` | `4.5–45 V` `4x50W` 2.1 MHz `TDM` Class-D amp | `HTQFP-64` | \$9.80 |
| **Pre-Out DAC** | `U13` | `PCM5102AQPWRQ1` | `2.1 Vrms` ground-centered capless stereo `I2S` DAC | `TSSOP-20` | \$2.85 |
| **Aux ADC** | `U14` | `PCM1862DBTR` | Stereo `24-bit` `I2S` ADC (`0x4A`, `3V3_AVDD` + `3V3_DIG`) | `TSSOP-30` | \$2.75 |
| **Aux Op-Amp** | `U17` | `OPA1678QDGKRQ1` | Pseudo-differential Aux-In buffer (`5V_AVDD`) | `VSSOP-8` | \$0.92 |
| **FM Tuner** | `U15` | `TEF6686HN/V205` | Marine/Auto DSP FM + RDS tuner (`9.216 MHz` `Y3` crystal) | `HVQFN-32` (`5x5`) | \$3.25 |
| **Bluetooth** | `MOD1` | `BM83SM1-00AA` | Pre-certified BT 5.0 `A2DP`/`AVRCP` module (U.FL) | Shielded Module | \$7.95 |
| **Ethernet** | `U16` | `DP83825IRMQR` *(DNP)* | `10/100` RMII PHY (unpopulated in V1) | `WQFN-24` | \$0.00 *(DNP)* |
| **Total Core Silicon (V1)** | | | | | **~\$56.88** |

---

## 9. Mechanical, Thermal & Marine Environmental Design

* **Enclosure & Thermal Path:** Flanged die-cast aluminum **`Hammond 1550Z120FBK`** housing (`171.2 x 121.2 x 55.4 mm`, **IP66 / IP67 / IP68**, NEMA 4X/6P) fitted with an **`Amphenol LTW VENT-PS1NBK-O8001`** `M12x1.5` ePTFE pressure-equalization breather vent (`IP68`/`IP69K`). `U12` (**`TAS6584QPHDRQ1`**, **`HTQFP-64`**) places its exposed PowerPAD on the top face—a `1.5–2.0 mm` high-conductivity silicone thermal gap pad (`>= 5.0 W/m·K`) couples the package slug directly to the aluminum chassis, eliminating fans and internal airflow openings.
* **PCB Stackup & Moisture Protection:** `155 x 105 mm` **`4-layer` or `6-layer` `FR-4`** (`TG170`, `2 oz` outer copper for Class-D output traces & power planes), **ENIG** finish, coated both sides with **`IPC-CC-830` silicone or acrylic conformal coating** (masking off internal headers `J_DBG`, `J_USB`, `J_DSI`, `J_UI`, and RF `SMA`/`U.FL` connectors).
* **End-Plate Bulkhead Connector Strategy (All Sealed):**
  * **End Plate A (Power & Speakers):**
    * **Power & `12 V` Control (`J_PWR`):** Flanged 4-pin **TE Deutsch `DTP04-4P-L012`** (`IP68`, `25 A` Size-12 contacts for `VBAT`, `PGND`, `12 V REM_OUT`, and `12 V ANT_PWR`).
    * **4x Speakers (`J_SPK`):** Flanged 8-pin **TE Deutsch `DT04-08PA-L012`** (`IP68`, `4x` BTL Zone 1 & Zone 2 speaker pairs, `14–16 AWG`).
  * **End Plate B (NMEA 2000, Audio & RF):**
    * **NMEA 2000 (`J_N2K`):** Panel-mount 5-pin **M12 A-coded (Micro-C) Male** bulkhead connector (`Amphenol LTW M12A-05PMMP-SF8001`, `IP68`/`IP69K`).
    * **Motorola FM Antenna Pigtail (`W_FM` + `G_FM` + `J_FM`):** `250–300 mm` continuous **`RG-58C/U`** marine coax terminating externally in an in-line, heat-shrink-sealed **Female Motorola (`DIN 41585`)** receptacle, routed through a **`Lapp SKINTOP ST-M 12x1.5` (`53111200`)** `IP68` compression gland to an internal serviceable **`SMA`** board jack (`J_FM`).
    * **Audio Line-In & Pre-Out (`J_AUX_PRE`):** Flanged 6-pin **TE Deutsch `DT04-6P-L012`** (`IP68`) mating to a sealed **4x Gold-Plated RCA breakout harness** (`LINE_IN_L/R + GND_REF`, `PRE_OUT_L/R + GND_REF`).
    * **Bluetooth RF (`J_BT_ANT`):** `250 mm` internal `U.FL` coax pigtail to a bulkhead **IP67 `RP-SMA`** port (`Amphenol RF 095-902-587-250`) with external `2.4 GHz` waterproof stub whip.
    * **Internal V1 Debug & V2 Display Headers:** Internal **USB-C (`J_USB`)**, **SWD (`J_DBG`)**, **`22-pin` `0.5 mm` `MIPI-DSI` (`J_DSI`)**, and **`8-pin` `JST GH` (`J_UI`)** remain inside the gasketed lid during V1 headless operation.
* **Companion Design Documents & Source Assets:**
  * [`pinmux_and_netlist.md`](./pinmux_and_netlist.md) — Complete `MIMXRT1176CVM8A` pinmux, Zephyr `iomuxc` labels, power/boot straps, and full schematic netlist.
  * [`full_electrical_bom.md`](./full_electrical_bom.md) & [`marine_stereo_v1_pcb_bom.csv`](../hardware/bom/marine_stereo_v1_pcb_bom.csv) — 100% netlist-synced orderable PCBA BOM (`425` populated + `26` DNP parts).
  * [`enclosure_and_connector_bom.md`](./enclosure_and_connector_bom.md) — Mechanical dimensions, bulkhead cutout schedule, Motorola FM pigtail build guide, and complete orderable MPN BOM.
  * [`hardware/kicad/`](../hardware/kicad/README.md) — 7-sheet KiCad 10 hierarchical schematic project and verified XML/PDF exports.
  * [`boards/marine_stereo/marine_stereo_v1/`](../boards/marine_stereo/marine_stereo_v1/README.md) — Out-of-tree Zephyr RTOS v4.x HWMv2 board definition, FlexSPI NOR FCB, and V1/V2 overlays.
