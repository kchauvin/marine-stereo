# Open-Source Marine NMEA 2000 Black-Box Stereo — V1 System Specification

> [!NOTE]
> This specification targets a **V1 headless marine black-box receiver/amplifier** engineered for hard-switched DC boat breaker panels (`7–36 V DC`), galvanic NMEA 2000 isolation, and full PCB-level protection for a **V2 local MIPI-DSI display** and physical helm controls.

---

## 1. System Overview & Design Goals

Unlike automotive head units (which require complex 3D GPUs for CarPlay/Android Auto, CAN ignition wake-up sequencing, and multi-gigabyte eMMC/LPDDR4 stacks), a dedicated marine black-box audio unit benefits from a **pure-RTOS crossover MCU executing directly from NOR Flash (XIP)**. This yields sub-250 ms cold-boot latency when a vessel's main breaker is flipped on, zero filesystem corruption risk on abrupt power loss, and deterministic single-chip handling of NMEA 2000 traffic and multi-zone DSP routing.

| Parameter | V1 Specification Target | Notes / Engineering Rationale |
| :--- | :--- | :--- |
| **Form Factor (V1)** | Headless Black Box (`IPX5`/`IPX6`) | Sealed die-cast aluminum enclosure serving as passive heatsink for Class-D stage |
| **V2 Upgrade Path** | Local `2-lane MIPI-DSI` + Controls | Unpopulated internal FPC & UI headers on V1 PCB; zero mainboard redesign required |
| **Primary MCU / SoC** | **NXP i.MX RT1170** (`MIMXRT1176CVM8A`) | 1 GHz Cortex-M7 + 400 MHz Cortex-M4, hardware ASRC, 2D GPU, FlexCAN, MIPI-DSI, RMII |
| **Operating System** | **Zephyr RTOS** (Apache-2.0) | Dual-core AMP (`M4` real-time N2K/safety + `M7` DSP/audio/UI); open-source GCC/CMake |
| **Supply Input** | `7.0 V – 36.0 V DC` continuous | Covers sagging 12 V cranking/windlass rails and 24 V LiFePO4/lead-acid equalization (`31–32 V`) |
| **Surge & Polarity** | Reverse to `-60 V`; Clamp at `38 V` | Active ideal diode + surge stopper protects against 24 V LiFePO4 BMS alternator load dump |
| **Power Management** | 2-Wire Hard-Switched Breaker Tolerant | No `ACC`/`IGN` wire; no CAN wake; FRAM config storage; `< 1 ms` fast `/HW_MUTE` before sag |
| **Vessel Control Bus** | Galvanically Isolated **NMEA 2000** | M12 Micro-C, `1 LEN` (`< 20 mA` bus draw), standard Entertainment + Fusion-Link PGNs |
| **Audio Inputs** | Bluetooth Classic, FM + RDS, 1x RCA In | `BM83` (`A2DP`/`AVRCP`), `TEF6686` FM (`I2S`), pseudo-differential `PCM1862` RCA Line-In |
| **Speaker Outputs** | `4x50 W` Class-D (`TI TAS6584-Q1`) | **Zone 1** (Ch 1–2) & **Zone 2** (Ch 3–4); 2.1 MHz switching to protect Marine VHF Ch 16 |
| **Pre-Amp & Trigger** | 1x Stereo RCA Pre-Out + `12 V REM_OUT` | Capless `2.1 Vrms` ground-centered (`PCM5102A-Q1`, Zone 3 / Sub); short-protected `12 V` trigger |
| **Ethernet (V1 DNP)** | `10/100BASE-TX` RMII footprint | Unpopulated `DP83825I` PHY + MagJack footprints for future Signal K / MFD HTML5 apps |

---

## 2. System Block Diagram

```mermaid
flowchart LR
    subgraph PWR["Power Front-End (7-36V Switched Breaker)"]
        VBAT["7-36V DC Breaker Input"] --> CMC["Common-Mode Choke and Pi Filter"]
        CMC --> PROT["TI LM74800-Q1 Ideal Diode and 38V Surge Stopper"]
        CMC --> DETECT["TI TLV840-Q1 Upstream Fast Power-Fail Detector"]
        DETECT -->|"/HW_MUTE (Instant Pull-Low)"| AMP
        DETECT -->|"/HW_MUTE (XSMT)"| DAC
        PROT -->|"PVDD (7-38V Protected)"| AMP["TI TAS6584-Q1 (4x50W Class-D)"]
        PROT -->|"VIN_PROT"| BUCK5["TI LM61460-Q1 (5.0V 3A Buck)"]
        PROT -->|"VIN_PROT"| REMLDO["TI TPS7B7702-Q1 (Dual 12V Protected LDO)"]
        REMLDO -->|"Ch1: 12V REM_OUT"| EXTA["External Amp Remote Trigger"]
        REMLDO -->|"Ch2: 12V ANT_PWR"| FMANT["Active FM Antenna Feed"]
        BUCK5 --> BUCK33["TPS62903-Q1 (3.3V Digital Buck)"]
        BUCK5 --> AVDDLDO["TPS7A2033 (3.3V Ultra-Low-Noise AVDD)"]
    end

    subgraph CORE["Compute Core (NXP i.MX RT1170 Crossover MCU)"]
        MCU["i.MX RT1176 (1GHz M7 + 400MHz M4 + HW ASRC)"]
        NOR["16MB QSPI NOR Flash (Read-Only XIP)"] <-->|"FlexSPI"| MCU
        FRAM["FM24CL16B 16Kb FRAM (Zero-Corrupt Config)"] <-->|"I2C1"| MCU
    end

    subgraph N2K["Isolated NMEA 2000 Interface"]
        M12["M12 Micro-C Backbone Drop"] -->|"NET-S (9-16V)"| N2KLDO["TPS7A1633-Q1 (3.3V Bus-Side LDO)"]
        M12 <-->|"CANH / CANL"| ISOCAN["TI ISO1042-Q1 (5kVrms Isolated CAN)"]
        N2KLDO --> ISOCAN
        ISOCAN <-->|"TXD / RXD"| MCU
    end

    subgraph AUDIO_IN["Digital and Analog Audio Sources"]
        BT["Microchip BM83 (BT 5.0 A2DP / AVRCP)"] -->|"SAI1 RX + UART"| MCU
        FM["NXP TEF6686 FM Tuner (RDS)"] -->|"SAI2 RX + I2C2"| MCU
        RCAIN["Stereo RCA Line-In"] --> DIFF["OPA1678-Q1 Pseudo-Diff Stage"]
        DIFF --> ADC["TI PCM1862 (24-bit ADC)"]
        ADC -->|"SAI3 RX"| MCU
    end

    subgraph AUDIO_OUT["Audio Output Stages"]
        MCU -->|"SAI1 TX (TDM4) + I2C2"| AMP
        AMP -->|"LC Filter + CM Choke"| SPK["Zone 1 and Zone 2 Speakers"]
        MCU -->|"SAI4 TX (I2S)"| DAC["TI PCM5102A-Q1 (2.1Vrms Capless DAC)"]
        DAC --> RCAOUT["Zone 3 or Sub RCA Pre-Outs"]
    end

    subgraph EXP["V1 DNP and V2 Local Display Expansion"]
        MCU -.->|"RMII (DNP in V1)"| PHY["DP83825I PHY + RJ45 MagJack (DNP)"]
        MCU -->|"2-Lane MIPI-DSI + I2C + BL_PWM"| JDSI["J_DSI 22-Pin FPC (V2 Display)"]
        MCU <-->|"Quad Enc + 4x GPIOs"| JUI["J_UI 8-Pin Header (V2 Rotary/Keys)"]
    end
```

---

## 3. SoC / Crossover MCU Architecture

### 3.1 Primary Selection: NXP i.MX RT1170 (`MIMXRT1176CVM8A`)

Because Video Projection (CarPlay/Android Auto) and Wi-Fi streaming are intentionally excluded, an applications processor with external LPDDR4, eMMC, and multi-channel PMICs introduces unnecessary failure modes and multi-second boot delays on a switched breaker. The **NXP i.MX RT1170** hits the sweet spot for an open-source marine stereo:

* **Built-In Hardware ASRC (Asynchronous Sample Rate Converter):** Every digital audio source has its own clock domain—the Bluetooth module (`BM83`) tracks the phone's Bluetooth link clock, the `TEF6686` FM tuner tracks its crystal/RF carrier, and the local `PCM1862` ADC + `TAS6584-Q1` + `PCM5102A-Q1` run off a local low-jitter audio oscillator (`24.576 MHz` / `12.288 MHz`). The RT1170's dedicated hardware ASRC block seamlessly resamples incoming streams (`44.1 kHz` / `48 kHz`) to a unified `48 kHz` master clock with zero CPU overhead and zero periodic buffer slips or clicks.
* **Dual-Core Asymmetric Multiprocessing (AMP) Partitioning in Zephyr RTOS:**
  * **Cortex-M4 (400 MHz):** Dedicated to real-time deterministic bus and hardware supervision:
    * `FlexCAN1` NMEA 2000 stack (250 kbps CAN 2.0B, ISO 11783 address claiming, Fast-Packet assembly/tx, Fusion-Link PGN translation).
    * Continuous `I2C` polling of `TAS6584-Q1` thermal warnings, DC offset, short/open speaker diagnostics, and clip flags.
    * `ADC` monitoring of protected `VBAT` voltage and internal PCB temperature, plus hardware watchdog servicing.
  * **Cortex-M7 (1 GHz, 512 KB TCM + 2D PXP/VG-Lite GPU):** Dedicated to audio processing and HMI:
    * 3-zone audio mixing matrix using CMSIS-DSP (independent Zone 1 / Zone 2 / Pre-Out gain, balance, 5-band parametric EQ, selectable `80 Hz`/`100 Hz`/`120 Hz` high-pass/low-pass subwoofer crossover on Pre-Out, and dynamic `VBAT`-aware RMS soft-limiting on 24 V vessels).
    * Bluetooth `AVRCP 1.6` UART state machine (now-playing title/artist/album, play/pause/skip) and `TEF6686` FM tuning + RDS PS/RT parsing.
    * **V2 Ready:** Native 2-lane `MIPI-DSI` host controller + 2D vector/pixel GPU (`PXP`/`VGLite`) driving **LVGL** at 60 fps on a 480×272 or 800×480 IPS panel out of internal 2 MB SRAM (zero external SDRAM needed for simple UIs, or optional 16-bit SDRAM footprint on V2).
* **Hard-Switch Immunity & Memory Map:**
  * **Code Storage:** `16 MB` QSPI NOR Flash (`W25Q128JV` or industrial `IS25LP128F`) mapped read-only for eXecute-In-Place (XIP). Dual-bank **MCUboot** slots allow safe firmware updates over NMEA 2000, USB-C service port, or optional Ethernet without bricking on power cut.
  * **Persistent Settings:** `FM24CL16B` **16-Kbit I²C FRAM** stores active zone volumes, source selection, FM station presets, EQ profiles, and NMEA 2000 instance IDs. FRAM writes complete instantaneously at bus speed with no page-erase delay and 10¹⁴ endurance—completely immune to mid-write DC breaker shutoff.

### 3.2 Cost-Optimized Alternative: Espressif ESP32-P4 (`ESP32-P4NRW32`)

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

* **FM Radio (`NXP TEF6686`):** Single-chip automotive/marine DSP tuner (`87.5–108 MHz`, RDS/RBDS decoder, multipath noise blanking). Outputs `48 kHz` `I2S` directly to `SAI2` and station metadata (`PS`/`RT`/`PTY` + RSSI) over `I2C2`. Antenna input protected by a low-capacitance (`< 0.5 pF`) ESD/surge diode array (`ESD101`/`PESD5V0U1BL`) + DC-blocking capacitor.
* **Stereo RCA Line-In (`OPA1678-Q1` + `TI PCM1862`):**
  * Marine vessels frequently suffer ground offsets between cabin TVs/auxiliary sources and helm electronics. Instead of tying RCA shields directly to `GND`, feed each RCA channel through a **pseudo-differential `OPA1678-Q1` instrumentation-style receiver** (`100 Ω` shield-to-`AGND` reference resistor + `100 nF` RF shunt) into a `TI PCM1862` 24-bit `I2S` ADC (`103 dB` SNR, `I2C` programmable gain `-12 dB` to `+32 dB` to handle both weak `3.5 mm` dongles and `2 Vrms` cabin sources).
* **Bluetooth Classic Audio (`Microchip BM83SM1` or `Feasycom FSC-BT1058` / `QCC3084`):**
  * Pre-certified modular RF solution (`FCC`/`CE`/`ISED`/`BT SIG`) supporting `Bluetooth 5.x`, `A2DP 1.3` (`SBC`/`AAC`) over `I2S` (`SAI1`), and `AVRCP 1.6` metadata + transport controls over `UART`.
  * **RF Requirement:** Uses a module variant with a **U.FL / IPEX connector** routed via `50 Ω` coax to a bulkhead waterproof **RP-SMA 2.4 GHz stub antenna** on the aluminum box so the enclosure never blocks Bluetooth signal below-deck.

---

## 5. `7–36 V` Switched Power & Anti-Pop Protection Architecture

### 5.1 Input Filtering & Active Surge Stopper

```mermaid
flowchart LR
    BREAKER["Boat DC Breaker (7-36V)"] --> FUSE["15A Blade / Resettable Breaker"]
    FUSE --> CMC["Common-Mode Choke and TVS"]
    CMC --> SENSE["Upstream Divider to TLV840-Q1"]
    CMC --> Q1["Back-to-Back 100V N-FETs"]
    Q1 <-->|"Gate Drive and OV Clamp"| LM74["TI LM74800-Q1 Controller"]
    Q1 --> BULK["2x 470uF 50V Low-ESR Bulk Caps"]
    BULK -->|"PVDD (Clamped <= 38V)"| LOADS["TAS6584-Q1 + LM61460-Q1 + TPS7B7702-Q1"]
```

1. **Reverse Polarity & Overvoltage Clamp (`TI LM74800-Q1`):** Drives back-to-back `100 V` automotive N-channel MOSFETs (`< 3 mΩ` `RDS(on)` each, e.g., `NVMFS5C612NL` or `SQJA02EP` 100 V variant) with an external `OV` divider set to **clamp/regulate at `38.0 V`**.
   * **Reverse Battery:** Blocks negative potentials down to `-60 V` with virtually zero voltage drop (`< 45 mV` at `15 A`, vs. `> 7 W` heat loss in a Schottky diode).
   * **24 V LiFePO4 Alternator Load Dump:** If a lithium house bank's BMS disconnects mid-charge, an alternator spike (`60–100 V`) is clamped by a front-end `SMBJ36CA` / `5.0SMDJ36A` TVS + `LM74800-Q1` gate regulation, holding downstream `PVDD` safely below `38–40 V` (well within the `45 V` operating / `50 V` abs-max limits of `TAS6584-Q1`, `LM61460-Q1`, and `TPS7B7702-Q1`).
2. **Conducted EMI Filtering:** Input common-mode choke (`WE-CMB` high-current series) + `X7R` Pi filter (`IEC 60945` / `CISPR 25` Class 5 baseline) keeps Class-D and buck switching hash off the boat's DC distribution bus (protecting depth sounders and VHF radios sharing the house bank).

### 5.2 Zero-Pop Hard Breaker Shutdown Circuit

When a boater flips off the stereo's panel DC breaker, the power supply disappears abruptly with zero warning over CAN or `ACC`:
* A resistor divider monitors `VIN_RAW` **upstream** of the `LM74800-Q1` ideal-diode blocking MOSFET, feeding a **`TI TLV840-Q1`** (`400 ns` fast voltage supervisor, threshold set to `6.2 V`).
* The instant the breaker opens, `VIN_RAW` collapses past `6.2 V` in microseconds, while the `LM74800-Q1` ideal diode prevents downstream bulk capacitors (`940 µF` total at `50 V`) from back-feeding into the boat wiring.
* The downstream `PVDD` and logic rails hold up for **`10–15 ms`**, while `TLV840-Q1` immediately drives `/HW_MUTE` low (`< 5 µs`), engaging hardware mute on **both** `TAS6584-Q1` (`/MUTE` pin) and `PCM5102A-Q1` (`XSMT` pin) cleanly before any supply rail droops—guaranteeing **zero thump or pop** on cabin speakers or external sub amps.

### 5.3 Downstream Power Tree

| Rail | Regulator IC | Input Range | Output Current | Consumers |
| :--- | :--- | :--- | :--- | :--- |
| **`PVDD`** | `LM74800-Q1` (Protected `VBAT`) | `7.0 – 38.0 V` | `15 A` peak | `TAS6584-Q1` speaker power stage |
| **`5V_SYS`** | `TI LM61460-Q1` (`60 V` Sync Buck) | `7.0 – 38.0 V` | `3.0 A` cont. | `3.3 V` rails, V2 MIPI-DSI backlight boost, USB-C service port |
| **`12V_REM`** | `TI TPS7B7702-Q1` (Dual LDO) | `7.0 – 38.0 V` | `2x 300 mA` | Ch1: External amp `REM_OUT`; Ch2: Active FM antenna |
| **`3V3_DIG`** | `TI TPS62903-Q1` (`17 V` Sync Buck) | `5.0 V` | `3.0 A` | `i.MX RT1176` core/IO, QSPI NOR, FRAM, `BM83` BT, `TEF6686` dig |
| **`3V3_AVDD`** | `TI TPS7A2033` (`7 uVrms` LDO) | `5.0 V` | `300 mA` | `PCM5102A-Q1` DAC, `PCM1862` ADC, `OPA1678`, `TEF6686` RF/audio |
| **`3V3_N2K`** | `TI TPS7A1633-Q1` (`60 V` uPower LDO) | `9.0 – 16.0 V` (`NET-S`) | `< 20 mA` (`1 LEN`) | Galvanically isolated bus side (`VCC2`) of `ISO1042-Q1` |

---

## 6. Galvanically Isolated NMEA 2000 & Software Stack

### 6.1 Galvanic Isolation & Failsafe Bus Behavior

* **Transceiver:** **`TI ISO1042-Q1`** (`5000 Vrms` SiO₂ isolation, `±70 V DC` bus fault protection, `±30 V` common-mode range).
* **Ground Separation:** `GND_ISO` (`NET-C`) on the 5-pin **M12 Micro-C** drop connector never touches the stereo's `GND_PWR` or aluminum chassis (`> 2.5 mm` PCB creepage/clearance isolation moat under `ISO1042-Q1`). This prevents starter/thruster/amp return currents from flowing through the 22 AWG NMEA 2000 backbone.
* **Switched-Breaker Bus Safety:** Because `VCC2` is powered by the vessel's N2K backbone (`NET-S` via `TPS7A1633-Q1`) and `VCC1` is powered by the stereo's `3V3_DIG`, whenever the stereo's DC breaker is turned **OFF** (`VCC1 = 0 V`), `ISO1042-Q1` guarantees high-impedance passive recessive outputs on `CANH`/`CANL`—zero interference with chartplotters, autopilots, or instruments while the stereo is switched off.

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
| **Compute** | `U1` | `MIMXRT1176CVM8A` | Dual-core MCU (1 GHz M7 + 400 MHz M4, ASRC, DSI) | `MAPBGA-289` | \$11.50 |
| **Memory** | `U2` | `IS25LP128F-JBLE` | 16 MB QSPI NOR Flash (XIP firmware) | `SOIC-8` / `WSON` | \$1.40 |
| **Config** | `U3` | `FM24CL16B-GTR` | 16-Kbit `I2C` FRAM (corruption-proof settings) | `SOIC-8` | \$1.10 |
| **N2K CAN** | `U4` | `ISO1042DWVR` | `5 kVrms` galvanically isolated CAN transceiver | `SOIC-8 Wide` | \$2.60 |
| **N2K LDO** | `U5` | `TPS7A1633DGNR` | `60 V` ultra-low-`Iq` `3.3 V` bus-side LDO | `HVSSOP-8` | \$1.20 |
| **Protection** | `U6` | `LM74800QDRRRQ1` | Ideal diode + `38 V` surge stopper (`+2x 100V FETs`) | `WSON-12` | \$2.30 |
| **Anti-Pop** | `U7` | `TLV840MADL30DBVRQ1` | Upstream `VIN` fast power-fail detector (`/HW_MUTE`) | `SOT-23-5` | \$0.55 |
| **Main Buck** | `U8` | `LM61460AASQRJRRQ1` | `3–36 V` (42 V max) `5.0 V @ 3 A` sync buck | `VQFN-14` | \$2.90 |
| **Logic Buck** | `U9` | `TPS62903QDRLRQ1` | `3.3 V @ 3 A` synchronous buck | `SOT-583` | \$0.85 |
| **Analog LDO** | `U10` | `TPS7A2033PDQNR` | Ultra-low-noise `3.3 V` LDO for ADC/DAC/FM | `X2SON-4` | \$0.45 |
| **`12V` Trigger** | `U11` | `TPS7B7702QPWPRQ1` | Dual `12 V` protected LDO (`REM_OUT` + `ANT_PWR`) | `HTSSOP-16` | \$1.85 |
| **Class-D Amp** | `U12` | `TAS6584QDKQRQ1` | `4.5–45 V` `4x50W` 2.1 MHz `TDM` Class-D amp | `HSSOP-56` | \$7.80 |
| **Pre-Out DAC** | `U13` | `PCM5102AQPWRQ1` | `2.1 Vrms` ground-centered capless stereo `I2S` DAC | `TSSOP-20` | \$2.40 |
| **Aux ADC** | `U14` | `PCM1862DBTR` + `OPA1678Q` | Stereo `24-bit` `I2S` ADC + diff receiver | `TSSOP-30` + `SOIC-8` | \$3.10 |
| **FM Tuner** | `U15` | `TEF6686HN/V205` | Marine/Auto DSP FM + RDS tuner (`I2S` + `I2C`) | `HVQFN-32` | \$3.90 |
| **Bluetooth** | `MOD1` | `BM83SM1-00AA` | Pre-certified BT 5.0 `A2DP`/`AVRCP` module (U.FL) | Shielded Module | \$6.80 |
| **Ethernet** | `U16` | `DP83825IRMQR` *(DNP)* | `10/100` RMII PHY (unpopulated in V1) | `WQFN-24` | \$0.00 *(DNP)* |
| **Total Core Silicon (V1)** | | | | | **~\$50.70** |

---

## 9. Mechanical, Thermal & Marine Environmental Design

* **Enclosure & Thermal Path:** Cast aluminum IPX5/IPX6 housing (`~180 x 120 x 50 mm`). `TAS6584-Q1` uses a top-exposed PowerPAD (`HSSOP-56`)—a `1.5–2.0 mm` high-conductivity silicone thermal gap pad (`>= 5 W/m·K`) couples the package slug directly to an internal boss on the aluminum lid/base, eliminating fans and internal airflow openings.
* **PCB Stackup & Moisture Protection:** `4-layer` or `6-layer` `FR-4` (`TG170`, `2 oz` outer copper for Class-D output traces & power planes), **ENIG** finish, coated both sides with **`IPC-CC-830` silicone or acrylic conformal coating** (masking off debug headers, `J_DSI`, and connectors).
* **Connector Strategy (All Sealed):**
  * **NMEA 2000:** Panel-mount 5-pin **M12 A-coded (Micro-C) Male** bulkhead connector (`IP68`).
  * **Power + 4x Speakers + `REM_OUT`:** **12-pin Deutsch `DT04-12PA`** (or Amphenol `AT` series) bulkhead receptacle (`IP68`), separating high-current `VBAT`/`GND` (`14 AWG`), 4 speaker pairs (`16 AWG`), and `12 V REM_OUT`.
  * **Audio / RF Interfaces:** Sealed panel-mount **RCA jacks** (`Line-In L/R`, `Pre-Out L/R`) with tethered silicone dust caps, **Motorola/DIN** (or sealed Fakra) FM antenna pigtail, **RP-SMA** bulkhead connector for external 2.4 GHz Bluetooth antenna, and an internal (or O-ring plugged) **USB-C** port strictly for MCUboot/SWD/Zephyr console debugging.
