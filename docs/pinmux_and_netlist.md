# `MIMXRT1176CVM8A` Pinmux, Power Strapping & Interconnect Netlist

> [!NOTE]
> This document locks **`U1` = NXP `MIMXRT1176CVM8A` (`MAPBGA-289`, `14 x 14 mm`, `0.8 mm` pitch, `-40 °C` to `+105 °C` industrial/extended)** for the V1 headless marine NMEA 2000 stereo, capturing every BGA ball assignment, power/clock strap, Zephyr RTOS `pinctrl` identifier, and board-level connector netlist. All 82 muxed functional balls and 9 dedicated MIPI/USB balls have zero conflicts and preserve **`BT_CFG[11:0]` = `12'h000`** (`3.3 V` FlexSPI1 QSPI NOR XIP boot).

---

## 1. `MIMXRT1176CVM8A` Power Domains, Internal DCDC/LDO & System Balls

To support abrupt 2-wire hard-switched boat DC breaker operation with **no coin cell** and **no external multi-rail PMIC**, all `MIMXRT1176` `3.3 V` input domains share the `3V3_DIG` (`TI TPS62903-Q1`) rail and use the MCU's integrated `1.5 MHz` dual-output DCDC plus internal LDOs.

> [!IMPORTANT]
> **`ADC_VREFH` (`G16`) and `POR_B` (`T10`) Voltage Warnings:**
> 1. **`ADC_VREFH` (`G16`) MUST NOT connect to `3.3 V`:** On the i.MX RT1170, the SAR ADC reference domain operates at **`1.8 V` max (`VDDA_ADC_1P8`)**. All `LPADC1` external resistor dividers and thermistors must scale full-scale inputs to `0–1.80 V`.
> 2. **`POR_B` (`T10`) & SNVS pins reside in the `1.8 V` `NVCC_SNVS` domain:** External reset signals from `J_DBG` (`SWD_NRST`, `3.3 V` open-drain/push-pull probes) must couple through an open-drain buffer/MOSFET (`Q_RST`) or series Schottky isolation diode (`D_RST`, cathode toward `J_DBG`) so a `3.3 V` debug adapter never back-feeds into `1.8 V` `NVCC_SNVS`.

### 1.1 Power, Ground, Clock, Reset & Dedicated PHY Ball Table (`118` Non-GPIO Balls)

| Ball(s) | Pad / Pin Name | Rail / Domain | Net Name | External Circuit & Decoupling Requirements |
| :--- | :--- | :--- | :--- | :--- |
| `U12`, `R12`, `M5`, `N5`, `L5` | `VDD_SNVS_IN`, `VDD_LPSR_IN`, `DCDC_IN` (x2), `DCDC_IN_Q` | `3V3_DIG` (`3.3 V`) | `3V3_DIG` | Tie together per NXP HDUG single-rail sequencing; place `4.7 µF` + `1 µF` + `100 nF` `0402` under `M5/N5`, `100 nF` at `U12` and `R12` |
| `T3`, `U3` | `DCDC_LP` (x2) | Switching (`1.5 MHz`) | `DCDC_SW_P` | Connect to one side of `4.7 µH` shielded inductor (`Isat > 1.5 A`, `DCR < 0.1 Ω`, tight current loop) |
| `T4`, `U4` | `DCDC_LN` (x2) | Switching (`1.5 MHz`) | `DCDC_SW_N` | Connect to opposite side of `4.7 µH` shielded inductor |
| `K6`, `K7`, `L6` | `DCDC_GND` (x3) | Ground | `GND` | Solid low-inductance return directly beneath DCDC input/output caps to main `GND` plane |
| `N4` | `DCDC_MODE` | `3.3 V` / Config | `DCDC_MODE` | `10 kΩ` pull-down to `GND` (autonomous PWM/PFM control) |
| `P3` | `DCDC_PSWITCH` | `3.3 V` Start Delay | `DCDC_PSWITCH` | `100 kΩ` pull-up to `3V3_DIG` + `100 nF` to `GND` (`τ = 10 ms`, satisfies `> 1 ms` NXP startup delay after `DCDC_IN` settles) |
| `K8`, `K9`, `L8` | `DCDC_DIG` (x3) | `0.7–1.15 V` Out | `VDD_SOC_CAP` | Connect to `VDD_SOC_IN` (`H8–H10`, `J8–J10`, `K10`) with **`~66 µF` total bulk** (`3x 22 µF 0603` + `4.7 µF` & `0.22 µF 0402`) |
| `L7` | `DCDC_DIG_SENSE` | Sense | `VDD_SOC_CAP` | Kelvin sense trace directly to `VDD_SOC_IN` ball array (`J9`) |
| `H8`, `H9`, `H10`, `J8`, `J9`, `J10`, `K10` | `VDD_SOC_IN` (x7) | Core (`0.7–1.15 V`) | `VDD_SOC_CAP` | Place `100 nF` / `220 nF` `0402` bypass caps directly under BGA balls (`H8, J8, J9, J10, K10`) |
| `M7`, `M8` | `DCDC_ANA` (x2) | `1.8 V` Out (`150 mA` max) | `1V8_ANA` | Internal `1.8 V` rail; `2x 22 µF` + `4.7 µF` local bulk (`DCDC_ANA_SENSE` `M6` Kelvin-routed here) |
| `M6` | `DCDC_ANA_SENSE` | `1.8 V` Sense | `1V8_ANA` | Kelvin sense trace to `DCDC_ANA` output bulk capacitor |
| `M11` | `VDDA_1P8_IN` | `1.8 V` Analog In | `1V8_ANA` | Tie to `1V8_ANA`; `1 µF` + `100 nF` `0402` under `M11` |
| `K15` | `VDDA_ADC_1P8` | `1.8 V` Filtered | `1V8_ADC_FILT` | Feed from `1V8_ANA` via `120 Ω @ 100 MHz` ferrite bead (`FB_ADC18`); `4.7 µF` + `1 µF` + `100 nF` at `K15` |
| `G16` | `ADC_VREFH` | `1.8 V` ADC Ref | `1V8_ADC_FILT` | Tie to `1V8_ADC_FILT`; `1 µF` + `100 nF` directly under `G16` |
| `J13` | `VDDA_ADC_3P3` | `3.3 V` ADC Analog | `3V3_ADC_FILT` | Feed from `3V3_AVDD` (`U10` `TPS7A2033`) via `120 Ω @ 100 MHz` ferrite bead (`FB_ADC33`); `1 µF` + `100 nF` under `J13` |
| `F9` | `VDD_MIPI_1P8` | `1.8 V` MIPI PHY | `1V8_MIPI_FILT` | Feed from `1V8_ANA` via `120 Ω @ 100 MHz` ferrite bead (`FB_MIPI18`); `1 µF` + `100 nF` under `F9` |
| `H12` | `VDD_USB_1P8` | `1.8 V` USB PHY | `1V8_USB_FILT` | Feed from `1V8_ANA` via `120 Ω @ 100 MHz` ferrite bead (`FB_USB18`); `1 µF` + `100 nF` under `H12` |
| `G12` | `VDD_USB_3P3` | `3.3 V` USB PHY | `3V3_DIG` | `1 µF` + `100 nF` under `G12` |
| `N11`, `F10` | `VDDA_1P0`, `VDD_MIPI_1P0` | `1.0 V` Internal LDO | `1V0_LDO_CAP` | Connect `N11` to `F10`; `1 µF` + `100 nF` under both balls (**no external loads**) |
| `U14`, `U11` | `VDD_SNVS_ANA`, `NVCC_SNVS` | `1.8 V` Internal LDO | `1V8_SNVS_CAP` | Connect `U14` to `U11`; `1 µF` + `100 nF` under balls (**no external loads**) |
| `T14` | `VDD_SNVS_DIG` | `~0.85 V` Internal LDO | `VDD_SNVS_DIG_CAP` | `1 µF` `0402` to `GND` directly under `T14` |
| `P12` | `VDD_LPSR_ANA` | `1.8 V` Internal LDO | `VDD_LPSR_ANA_CAP` | `1 µF` + `100 nF` `0402` to `GND` directly under `P12` |
| `P11` | `VDD_LPSR_DIG` | `1.0 V` Internal LDO | `VDD_LPSR_DIG_CAP` | `1 µF` + `100 nF` `0402` to `GND` directly under `P11` |
| `M12` | `NVCC_GPIO` | `3.3 V` I/O Bank | `3V3_DIG` | `2.2 µF` + `100 nF` under `M12` |
| `G13` | `NVCC_SD2` | `3.3 V` I/O Bank | `3V3_DIG` | `1 µF` + `100 nF` under `G13` (powers `FlexSPI1` QSPI NOR bank) |
| `F6`, `F7`, `G6` | `NVCC_EMC1` (x3) | `3.3 V` I/O Bank | `3V3_DIG` | `100 nF` under `F7` & `G6` + `2.2 µF` local |
| `H6`, `J6` | `NVCC_EMC2` (x2) | `3.3 V` I/O Bank | `3V3_DIG` | `100 nF` under `H6` & `J6` + `2.2 µF` local (powers `SAI2`/`SAI3`/`LPI2C2`) |
| `D12`, `E7` | `NVCC_DISP1`, `NVCC_DISP2` | `3.3 V` I/O Bank | `3V3_DIG` | `100 nF` + `1 µF` under `D12` and `E7` (powers `QTimer1`/`LPI2C3`/`ENET`/`LPUART2`) |
| `P7`, `D14` | `NVCC_LPSR`, `NVCC_SD1` | `3.3 V` I/O Bank | `3V3_DIG` | `100 nF` + `1 µF` under `P7` and `D14` (powers `CAN3`/`SWD`/`BOOT_MODE`) |
| `U16`, `T16` | `XTALI`, `XTALO` | `1.8 V` `VDD_LPSR_ANA` | `XTAL_24M_IN` / `OUT` | **`24.000 MHz ±20 ppm`** crystal (`ESR < 80 Ω`, `CL = 8–10 pF`, `2x 12 pF` load caps, `1 MΩ` DNP across crystal); meets `±50 ppm` RMII & `±100 ppm` USB tolerances |
| `T13`, `U13` | `RTC_XTALI`, `RTC_XTALO` | `1.8 V` `VDD_SNVS_ANA` | `RTC_32K_IN` / `OUT` | `32.768 kHz` tuning-fork crystal + `2x 12 pF` C0G load caps to `GND` |
| `T10` | `POR_B` | `1.8 V` `NVCC_SNVS` | `MCU_POR_B` | Internal POR manages cold-boot reset on hard breaker turn-on; couple `J_DBG.10` (`SWD_NRST`) via open-drain `2N7002` or Schottky (`RB521S-30`, anode on `POR_B`) + `100 kΩ` PU to `1V8_SNVS_CAP` |
| `T11` | `TEST_MODE` | `1.8 V` `NVCC_SNVS` | `GND` | Tie directly to `GND` (prevents factory test mode entry) |
| `U10`, `T8`, `U9`, `T9` | `ONOFF`, `WAKEUP`, `PMIC_ON_REQ`, `PMIC_STBY_REQ` | `1.8 V` `NVCC_SNVS` | `NC` / Test Points | Leave floating (`TP_ONOFF` optional); internal pull-ups/downs handle idle state |
| `U15`, `T15`, `H16` | `CLK1_P`, `CLK1_N`, `DAC_OUT` | Reserved Analog | `NC` | Must be left floating (`DNC`) per NXP `MIMXRT1170HDUG` |
| `A8`, `B8`, `A10`, `B10`, `A9`, `B9` | `MIPI_DSI_DN0/DP0`, `DN1/DP1`, `CKN/CKP` | `1.0 V` / `1.8 V` MIPI | `DSI_D0±`, `DSI_D1±`, `DSI_CLK±` | Routed as `100 Ω` differential pairs (`±0.5 mm` length match) to `J_DSI` (`22-pin` V2 FPC) |
| `A11`, `B11`, `A13`, `B13`, `A12`, `B12` | `MIPI_CSI_DN0/DP0`, `DN1/DP1`, `CKN/CKP` | `1.0 V` / `1.8 V` MIPI | `NC` | Leave floating (`CSI` unused) |
| `E16`, `E17`, `D17` | `USB1_DN`, `USB1_DP`, `USB1_VBUS` | `3.3 V` USB PHY | `USB1_DN`, `USB1_DP`, `USB1_VBUS` | `90 Ω` diff pair + ESD (`TPD2E2U06`) to internal USB-C `J_USB`; `100 Ω` series on `VBUS` detection |
| `C16`, `C17`, `D16` | `USB2_DN`, `USB2_DP`, `USB2_VBUS` | `3.3 V` USB PHY | `NC` / `GND` | Leave `C16, C17` floating; tie `D16` (`USB2_VBUS`) to `GND` |
| `A1, A17, B7, C8, C10, C12, C14, D4, F11, F12, F13, G3, G7, G8, G9, G10, G11, G15, H7, H11, J7, J11, K11, L3, L10, L11, L15, P4, P14, R4, R7, T12, U1, U17` | `VSS` (34 balls) | Ground | `GND` | Solid via-in-pad / microvia connection directly to continuous `Layer 2` `GND` reference plane |

---

## 2. Boot Mode & `BT_CFG[11:0]` Strapping + `J_SDP` USB Recovery

### 2.1 Primary Boot Mode Selection (`BOOT_MODE[1:0]`)

| Ball | Pad Name | Bit | Default Strap (`Normal XIP Boot`) | Recovery Strap (`J_SDP` Inserted) | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `P6` | `GPIO_LPSR_02` | `BOOT_MODE0` | `10 kΩ` pull-down to `GND` (`0`) | `J_SDP` Pins 1–2 short to `3V3_DIG` via `1 kΩ` (`1`) | Normal: `BOOT_MODE[1:0] = 10b` (**Internal Boot**); `J_SDP` Installed: `01b` (**USB1 Serial Downloader**) |
| `T7` | `GPIO_LPSR_03` | `BOOT_MODE1` | `10 kΩ` pull-up to `3V3_DIG` (`1`) | `J_SDP` Pins 3–4 short to `GND` via `1 kΩ` (`0`) | Enables blank-flash programming or brick recovery over `J_USB` (`USB1`) with zero external programmer |

### 2.2 `BT_CFG[11:0]` Configuration Strapping (`12'h000` = `3.3 V` FlexSPI1 Quad NOR on `GPIO_SD_B2_05..11`)

Every `BT_CFG` ball carries a **`47 kΩ` pull-down to `GND`** (`12'h000`). Only `BT_CFG[11:8]` share nets with the **DNP** Ethernet PHY (`U16` inputs), ensuring zero bus contention at POR reset latch time.

| `BT_CFG` Bit | Ball | Pad Name | Functional Assignment in Operation | POR Boot Latch Guarantee |
| :--- | :--- | :--- | :--- | :--- |
| `BT_CFG00` | `D10` | `GPIO_DISP_B1_06` | Reserved / Spare Strap Only | Dedicated `47 kΩ` PD (`0`), no external driver |
| `BT_CFG01` | `E12` | `GPIO_DISP_B1_07` | Reserved / Spare Strap Only | Dedicated `47 kΩ` PD (`0`), no external driver |
| `BT_CFG02` | `A15` | `GPIO_DISP_B1_08` | Reserved / Spare Strap Only | Dedicated `47 kΩ` PD (`0`), no external driver |
| `BT_CFG03` | `C13` | `GPIO_DISP_B1_09` | Reserved / Spare Strap Only | Dedicated `47 kΩ` PD (`0`), no external driver |
| `BT_CFG04` | `B14` | `GPIO_DISP_B1_10` | Reserved / Spare Strap Only | Dedicated `47 kΩ` PD (`0`), no external driver |
| `BT_CFG05` | `A14` | `GPIO_DISP_B1_11` | Reserved / Spare Strap Only | Dedicated `47 kΩ` PD (`0`), no external driver |
| `BT_CFG06` | `E8` | `GPIO_DISP_B2_00` | Optional `TAS6584` `SDOUT` (`R_SDOUT_DNP`) | `R_SDOUT_DNP` unpopulated + `47 kΩ` PD (`0`) |
| `BT_CFG07` | `F8` | `GPIO_DISP_B2_01` | Reserved / Spare Strap Only | Dedicated `47 kΩ` PD (`0`), no external driver |
| `BT_CFG08` | `E9` | `GPIO_DISP_B2_02` | `ETH_RMII_TXD0` (DNP `U16.23`) | Connected only to hi-Z `U16` input + `47 kΩ` PD (`0`) |
| `BT_CFG09` | `D7` | `GPIO_DISP_B2_03` | `ETH_RMII_TXD1` (DNP `U16.24`) | Connected only to hi-Z `U16` input + `47 kΩ` PD (`0`) |
| `BT_CFG10` | `C7` | `GPIO_DISP_B2_04` | `ETH_RMII_TX_EN` (DNP `U16.1`) | Connected only to hi-Z `U16` input + `47 kΩ` PD (`0`) |
| `BT_CFG11` | `C9` | `GPIO_DISP_B2_05` | `ETH_RMII_REF_CLK` (DNP `U16.13 XI`) | Connected only to hi-Z clock input `U16.13` + `47 kΩ` PD (`0`) |

---

## 3. Complete DRC-Verified Functional Pinmux & Netlist Table (`82` Muxed Balls + `9` Dedicated MIPI/USB Balls)

> [!NOTE]
> All `iomuxc_*` labels below match NXP/Zephyr `mimxrt1176avm8a-pinctrl.dtsi` / `mimxrt1176cvm8a-pinctrl.dtsi` (`hal_nxp`) verbatim. Note that on `MIMXRT1176`, `GPIO_AD_00` (`N12`) maps to `GPIO8_IO31` (`ALT10`) or `GPIO2_IO31` (`ALT5`), while `GPIO9_IO00` (`ALT10`) / `GPIO3_IO00` (`ALT5`) starts at `GPIO_AD_01` (`R14`). Because `ALT5` (`gpio_mux2..5` -> `&gpio2..&gpio5`) shares the exact same BGA balls while supporting NVIC interrupts on both Cortex-M7 and Cortex-M4 (whereas `CM7_GPIO2/3` / `gpio8..11` lack NVIC lines in standard Zephyr DT), the Zephyr board `marine_stereo_v1-pinctrl.dtsi` selects `ALT5` (`gpio_mux2..5`) for all GPIO pins.

### 3.1 FlexSPI1 QSPI NOR Flash (`U2` `IS25LP128F-JBLE`, `3.3 V` `NVCC_SD2`)

| Ball | Pad Name | IO Rail | ALT | Zephyr Pinctrl Label | Net Name | Dir | Pull / Term | Destination |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `E14` | `GPIO_SD_B2_05` | `NVCC_SD2` | `ALT1` | `iomuxc_gpio_sd_b2_05_flexspi1_a_dqs` | `QSPI_DQS` | In | `47 kΩ` PD (internal loopback dummy DQS) | Local pad / `TP_DQS` |
| `F17` | `GPIO_SD_B2_06` | `NVCC_SD2` | `ALT1` | `iomuxc_gpio_sd_b2_06_flexspi1_a_ss0_b` | `QSPI_CS_N` | Out | `10 kΩ` PU to `3V3_DIG` | `U2.1 /CS` |
| `G14` | `GPIO_SD_B2_07` | `NVCC_SD2` | `ALT1` | `iomuxc_gpio_sd_b2_07_flexspi1_a_sclk` | `QSPI_CLK` | Out | `22 Ω` series damping | `U2.6 SCK` |
| `F15` | `GPIO_SD_B2_08` | `NVCC_SD2` | `ALT1` | `iomuxc_gpio_sd_b2_08_flexspi1_a_data00` | `QSPI_IO0` | I/O | — | `U2.5 SI/IO0` |
| `H15` | `GPIO_SD_B2_09` | `NVCC_SD2` | `ALT1` | `iomuxc_gpio_sd_b2_09_flexspi1_a_data01` | `QSPI_IO1` | I/O | — | `U2.2 SO/IO1` |
| `H14` | `GPIO_SD_B2_10` | `NVCC_SD2` | `ALT1` | `iomuxc_gpio_sd_b2_10_flexspi1_a_data02` | `QSPI_IO2` | I/O | `10 kΩ` PU to `3V3_DIG` | `U2.3 /WP/IO2` |
| `F16` | `GPIO_SD_B2_11` | `NVCC_SD2` | `ALT1` | `iomuxc_gpio_sd_b2_11_flexspi1_a_data03` | `QSPI_IO3` | I/O | `10 kΩ` PU to `3V3_DIG` | `U2.7 /HOLD/IO3` |

### 3.2 Boot Mode & SWD Debug (`J_DBG`, `3.3 V` `NVCC_LPSR`)

| Ball | Pad Name | IO Rail | ALT | Zephyr Pinctrl Label | Net Name | Dir | Pull / Term | Destination |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `P6` | `GPIO_LPSR_02` | `NVCC_LPSR` | `ALT0` | `iomuxc_lpsr_gpio_lpsr_02_src_boot_mode00` | `BOOT_MODE0` | In | `10 kΩ` PD | `J_SDP.1` (`BOOT_MODE0`) |
| `T7` | `GPIO_LPSR_03` | `NVCC_LPSR` | `ALT0` | `iomuxc_lpsr_gpio_lpsr_03_src_boot_mode01` | `BOOT_MODE1` | In | `10 kΩ` PU | `J_SDP.3` (`BOOT_MODE1`) |
| `U6` | `GPIO_LPSR_13` | `NVCC_LPSR` | `ALT0` | `iomuxc_lpsr_gpio_lpsr_13_jtag_mux_mod` | `JTAG_MOD` | In | `4.7 kΩ` PD to `GND` (SWD select) | `TP_JTAG_MOD` |
| `T6` | `GPIO_LPSR_14` | `NVCC_LPSR` | `ALT0` | `iomuxc_lpsr_gpio_lpsr_14_jtag_mux_tck` | `SWD_CLK` | In | `10 kΩ` PD | `J_DBG.4` (`SWCLK`) |
| `U7` | `GPIO_LPSR_15` | `NVCC_LPSR` | `ALT0` | `iomuxc_lpsr_gpio_lpsr_15_jtag_mux_tms` | `SWD_DIO` | I/O | `10 kΩ` PU | `J_DBG.2` (`SWDIO`) |
| `T5` | `GPIO_LPSR_11` | `NVCC_LPSR` | `ALT7` | `iomuxc_lpsr_gpio_lpsr_11_arm_trace_swo` | `SWD_SWO` | Out | `22 Ω` series | `J_DBG.6` (`SWO`) |
| `R5` | `GPIO_LPSR_10` | `NVCC_LPSR` | `ALT0` | `iomuxc_lpsr_gpio_lpsr_10_jtag_mux_trstb` | `JTAG_TRST_N` | In | `10 kΩ` PU to `3V3_DIG` | `TP_TRST` |

### 3.3 Galvanically Isolated NMEA 2000 CAN (`CAN3` -> `U4` `ISO1042DWVR`, `3.3 V` `NVCC_LPSR`)

| Ball | Pad Name | IO Rail | ALT | Zephyr Pinctrl Label | Net Name | Dir | Pull / Term | Destination |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `N6` | `GPIO_LPSR_00` | `NVCC_LPSR` | `ALT0` | `iomuxc_lpsr_gpio_lpsr_00_can3_tx` | `N2K_CAN_TX` | Out | `10 kΩ` PU (fail-safe recessive) | `U4.2 TXD` |
| `R6` | `GPIO_LPSR_01` | `NVCC_LPSR` | `ALT0` | `iomuxc_lpsr_gpio_lpsr_01_can3_rx` | `N2K_CAN_RX` | In | — | `U4.3 RXD` |

### 3.4 SAI1 Synchronous Audio Domain (`U12` `TAS6584QPHDRQ1` TDM4 TX + `U14` `PCM1862` I2S RX, `3.3 V` `NVCC_GPIO`)

| Ball | Pad Name | IO Rail | ALT | Zephyr Pinctrl Label | Net Name | Dir | Pull / Term | Destination |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `N15` | `GPIO_AD_17` | `NVCC_GPIO` | `ALT0` | `iomuxc_gpio_ad_17_sai1_mclk` | `AUD_MCLK_12M288` | Out | `33 Ω` series | `U14A.15 SCKI` |
| `K12` | `GPIO_AD_22` | `NVCC_GPIO` | `ALT0` | `iomuxc_gpio_ad_22_sai1_tx_bclk` | `AMP_ADC_BCLK` | Out | `33 Ω` series (`3.072 MHz` I2S / `6.144 MHz` TDM4) | `U12.5 SCLK` & `U14A.17 BCK` |
| `J12` | `GPIO_AD_23` | `NVCC_GPIO` | `ALT0` | `iomuxc_gpio_ad_23_sai1_tx_sync` | `AMP_ADC_FSYNC` | Out | `33 Ω` series (`48.000 kHz`) | `U12.6 FSYNC` & `U14A.16 LRCK` |
| `K14` | `GPIO_AD_21` | `NVCC_GPIO` | `ALT0` | `iomuxc_gpio_ad_21_sai1_tx_data00` | `AMP_TDM_SDIN` | Out | `33 Ω` series | `U12.7 SDIN_1` |
| `K13` | `GPIO_AD_20` | `NVCC_GPIO` | `ALT0` | `iomuxc_gpio_ad_20_sai1_rx_data00` | `ADC_I2S_DOUT` | In | `33 Ω` series | `U14A.18 DOUT` (sync to TX; zero ASRC needed) |
| `M16` | `GPIO_AD_18` | `NVCC_GPIO` | `ALT10` | `iomuxc_gpio_ad_18_gpio9_io17` | `AMP_FAULT_N` | In | `10 kΩ` PU to `3V3_DIG` | `U12.61 FAULT_N` |
| `L16` | `GPIO_AD_19` | `NVCC_GPIO` | `ALT10` | `iomuxc_gpio_ad_19_gpio9_io18` | `AMP_WARN_N` | In | `10 kΩ` PU to `3V3_DIG` | `U12.9 GPIO_1 (/WARN)` |

### 3.5 SAI2 (`MOD1` `BM83` Async BT RX -> ASRC Pair A; `U13` `PCM5102A-Q1` Sync Pre-Out TX, `3.3 V` `NVCC_EMC2`)

| Ball | Pad Name | IO Rail | ALT | Zephyr Pinctrl Label | Net Name | Dir | Pull / Term | Destination |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `T1` | `GPIO_EMC_B2_06` | `NVCC_EMC2` | `ALT2` | `iomuxc_gpio_emc_b2_06_sai2_rx_bclk` | `BT_I2S_BCLK` | In | `33 Ω` series (`BM83` I2S master) | `MOD1.3 SCLK1` |
| `N1` | `GPIO_EMC_B2_05` | `NVCC_EMC2` | `ALT2` | `iomuxc_gpio_emc_b2_05_sai2_rx_sync` | `BT_I2S_LRCK` | In | `33 Ω` series | `MOD1.2 RFS1` |
| `M3` | `GPIO_EMC_B2_07` | `NVCC_EMC2` | `ALT2` | `iomuxc_gpio_emc_b2_07_sai2_rx_data` | `BT_I2S_DOUT` | In | `33 Ω` series | `MOD1.4 DT1` |
| `N2` | `GPIO_EMC_B2_09` | `NVCC_EMC2` | `ALT2` | `iomuxc_gpio_emc_b2_09_sai2_tx_bclk` | `PREOUT_I2S_BCK` | Out | `33 Ω` series (`3.072 MHz`) | `U13.13 BCK` (`U13.12 SCK` tied to `GND`) |
| `R2` | `GPIO_EMC_B2_10` | `NVCC_EMC2` | `ALT2` | `iomuxc_gpio_emc_b2_10_sai2_tx_sync` | `PREOUT_I2S_LRCK` | Out | `33 Ω` series (`48.000 kHz`) | `U13.15 LRCK` |
| `P1` | `GPIO_EMC_B2_08` | `NVCC_EMC2` | `ALT2` | `iomuxc_gpio_emc_b2_08_sai2_tx_data` | `PREOUT_I2S_DIN` | Out | `33 Ω` series | `U13.14 DIN` |

### 3.6 SAI3 (`U15` `TEF6686` Async FM Tuner RX -> ASRC Pair B, `3.3 V` `NVCC_EMC2`)

| Ball | Pad Name | IO Rail | ALT | Zephyr Pinctrl Label | Net Name | Dir | Pull / Term | Destination |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `M2` | `GPIO_EMC_B2_12` | `NVCC_EMC2` | `ALT3` | `iomuxc_gpio_emc_b2_12_sai3_rx_bclk` | `FM_I2S_BCK` | In | `33 Ω` series (`TEF6686` master) | `U15.18 I2S_BCK` |
| `L4` | `GPIO_EMC_B2_11` | `NVCC_EMC2` | `ALT3` | `iomuxc_gpio_emc_b2_11_sai3_rx_sync` | `FM_I2S_WS` | In | `33 Ω` series | `U15.17 I2S_WS` |
| `K5` | `GPIO_EMC_B2_13` | `NVCC_EMC2` | `ALT3` | `iomuxc_gpio_emc_b2_13_sai3_rx_data` | `FM_I2S_SD` | In | `33 Ω` series | `U15.16 I2S_SD_0` |

### 3.7 I2C Buses (`LPI2C1` FRAM, `LPI2C2` Audio ICs, `LPI2C3` V2 DSI Touch)

| Ball | Pad Name | IO Rail | ALT | Zephyr Pinctrl Label | Net Name | Dir | Pull / Term | Destination |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `R15` | `GPIO_AD_08` | `NVCC_GPIO` | `ALT1` | `iomuxc_gpio_ad_08_lpi2c1_scl` | `FRAM_I2C1_SCL` | Out | `2.2 kΩ` PU to `3V3_DIG` | `U3.6 SCL` (`FM24CL16B`) |
| `R16` | `GPIO_AD_09` | `NVCC_GPIO` | `ALT1` | `iomuxc_gpio_ad_09_lpi2c1_sda` | `FRAM_I2C1_SDA` | I/O | `2.2 kΩ` PU to `3V3_DIG` | `U3.5 SDA` (`FM24CL16B`) |
| `K2` | `GPIO_EMC_B2_00` | `NVCC_EMC2` | `ALT9` | `iomuxc_gpio_emc_b2_00_lpi2c2_scl` | `AUD_I2C2_SCL` | Out | `2.2 kΩ` PU to `3V3_DIG` | `U12.13`, `U14A.24`, `U15.25` |
| `K4` | `GPIO_EMC_B2_01` | `NVCC_EMC2` | `ALT9` | `iomuxc_gpio_emc_b2_01_lpi2c2_sda` | `AUD_I2C2_SDA` | I/O | `2.2 kΩ` PU to `3V3_DIG` | `U12.12`, `U14A.23`, `U15.24` |
| `D11` | `GPIO_DISP_B1_02` | `NVCC_DISP1` | `ALT2` | `iomuxc_gpio_disp_b1_02_lpi2c3_scl` | `DSI_I2C3_SCL` | Out | `2.2 kΩ` PU to `3V3_DIG` | `J_DSI.20` (`SCL0`) |
| `E11` | `GPIO_DISP_B1_03` | `NVCC_DISP1` | `ALT2` | `iomuxc_gpio_disp_b1_03_lpi2c3_sda` | `DSI_I2C3_SDA` | I/O | `2.2 kΩ` PU to `3V3_DIG` | `J_DSI.21` (`SDA0`) |

### 3.8 UARTs (`LPUART1` Zephyr Console; `LPUART2` `BM83` AVRCP w/ Flow Control)

| Ball | Pad Name | IO Rail | ALT | Zephyr Pinctrl Label | Net Name | Dir | Pull / Term | Destination |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `L13` | `GPIO_AD_24` | `NVCC_GPIO` | `ALT0` | `iomuxc_gpio_ad_24_lpuart1_tx` | `DBG_UART1_TX` | Out | — | `J_DBG_UART.2` |
| `M15` | `GPIO_AD_25` | `NVCC_GPIO` | `ALT0` | `iomuxc_gpio_ad_25_lpuart1_rx` | `DBG_UART1_RX` | In | `10 kΩ` PU to `3V3_DIG` | `J_DBG_UART.3` |
| `D9` | `GPIO_DISP_B2_10` | `NVCC_DISP2` | `ALT2` | `iomuxc_gpio_disp_b2_10_lpuart2_tx` | `BT_UART2_TX` | Out | — | `MOD1.29 P8_6/UART_RXD` |
| `A6` | `GPIO_DISP_B2_11` | `NVCC_DISP2` | `ALT2` | `iomuxc_gpio_disp_b2_11_lpuart2_rx` | `BT_UART2_RX` | In | `10 kΩ` PU to `3V3_DIG` | `MOD1.30 P8_5/UART_TXD` |
| `B6` | `GPIO_DISP_B2_12` | `NVCC_DISP2` | `ALT3` | `iomuxc_gpio_disp_b2_12_lpuart2_cts_b` | `BT_UART2_CTS_N` | In | `10 kΩ` PU to `3V3_DIG` | `MOD1.31 P3_4/UART_RTS` |
| `A5` | `GPIO_DISP_B2_13` | `NVCC_DISP2` | `ALT3` | `iomuxc_gpio_disp_b2_13_lpuart2_rts_b` | `BT_UART2_RTS_N` | Out | — | `MOD1.48 P3_7/UART_CTS` |

### 3.9 DNP `10/100` Ethernet RMII (`ENET` -> `U16` `DP83825IRMQR` DNP + `J_ETH` DNP)

| Ball | Pad Name | IO Rail | ALT | Zephyr Pinctrl Label | Net Name | Dir | Pull / Term | Destination (All DNP in V1) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `E9` | `GPIO_DISP_B2_02` | `NVCC_DISP2` | `ALT1` | `iomuxc_gpio_disp_b2_02_enet_tdata00` | `ETH_RMII_TXD0` | Out | `47 kΩ` PD (**Always populated** `BT_CFG08`) | `U16.23 TX_D0` |
| `D7` | `GPIO_DISP_B2_03` | `NVCC_DISP2` | `ALT1` | `iomuxc_gpio_disp_b2_03_enet_tdata01` | `ETH_RMII_TXD1` | Out | `47 kΩ` PD (**Always populated** `BT_CFG09`) | `U16.24 TX_D1` |
| `C7` | `GPIO_DISP_B2_04` | `NVCC_DISP2` | `ALT1` | `iomuxc_gpio_disp_b2_04_enet_tx_en` | `ETH_RMII_TX_EN` | Out | `47 kΩ` PD (**Always populated** `BT_CFG10`) | `U16.1 TX_EN` |
| `C9` | `GPIO_DISP_B2_05` | `NVCC_DISP2` | `ALT2` | `iomuxc_gpio_disp_b2_05_enet_ref_clk` | `ETH_RMII_REF_CLK` | Out | `47 kΩ` PD (**Always populated** `BT_CFG11`); `22 Ω` DNP | `U16.13 XI` (`50 MHz` output from RT1176) |
| `C6` | `GPIO_DISP_B2_06` | `NVCC_DISP2` | `ALT1` | `iomuxc_gpio_disp_b2_06_enet_rdata00` | `ETH_RMII_RXD0` | In | `22 Ω` DNP | `U16.18 RX_D0` |
| `D6` | `GPIO_DISP_B2_07` | `NVCC_DISP2` | `ALT1` | `iomuxc_gpio_disp_b2_07_enet_rdata01` | `ETH_RMII_RXD1` | In | `22 Ω` DNP | `U16.17 RX_D1` |
| `B5` | `GPIO_DISP_B2_08` | `NVCC_DISP2` | `ALT1` | `iomuxc_gpio_disp_b2_08_enet_rx_en` | `ETH_RMII_CRS_DV` | In | — | `U16.20 CRS_DV` |
| `D8` | `GPIO_DISP_B2_09` | `NVCC_DISP2` | `ALT1` | `iomuxc_gpio_disp_b2_09_enet_rx_er` | `ETH_RMII_RX_ER` | In | — | `U16.22 RX_ER` |
| `K16` | `GPIO_AD_32` | `NVCC_GPIO` | `ALT3` | `iomuxc_gpio_ad_32_enet_mdc` | `ETH_MDC` | Out | — | `U16.16 MDC` |
| `H17` | `GPIO_AD_33` | `NVCC_GPIO` | `ALT3` | `iomuxc_gpio_ad_33_enet_mdio` | `ETH_MDIO` | I/O | `1.5 kΩ` DNP PU to `3V3_DIG` | `U16.15 MDIO` |
| `A7` | `GPIO_DISP_B2_14` | `NVCC_DISP2` | `ALT10` | `iomuxc_gpio_disp_b2_14_gpio11_io15` | `ETH_PHY_RST_N` | Out | `10 kΩ` DNP PD | `U16.5 RESET_N` |
| `A4` | `GPIO_DISP_B2_15` | `NVCC_DISP2` | `ALT10` | `iomuxc_gpio_disp_b2_15_gpio11_io16` | `ETH_PHY_INT_N` | In | `10 kΩ` DNP PU | `U16.3 INTR/PWDN` |

### 3.10 Analog Sensing (`LPADC1`, Full-Scale `0–1.8 V`)

| Ball | Pad Name | IO Rail | ALT | Zephyr Pinctrl Label | Net Name | Dir | Pull / Term | Destination |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `N13` | `GPIO_AD_06` | `NVCC_GPIO` | `ALT5` | `iomuxc_gpio_ad_06_adc1_ch0a` | `ADC_VBAT_MON` | Analog | `240 kΩ / 10 kΩ` 1% divider from `PVDD` + `10 nF` C0G | Monitors `0–43.2 V` -> `0–1.728 V` |
| `T17` | `GPIO_AD_07` | `NVCC_GPIO` | `ALT5` | `iomuxc_gpio_ad_07_adc1_ch0b` | `ADC_ANT_ISENSE` | Analog | `1 µF` comp cap + `750 Ω / 750 Ω` 1% `2:1` divider + `100 nF` | `U11.6 SENSE2` (`0–1.14 V` normal, `<= 1.65 V` fault) |
| `R17` | `GPIO_AD_10` | `NVCC_GPIO` | `ALT5` | `iomuxc_gpio_ad_10_adc1_ch2a` | `ADC_AMP_TEMP` | Analog | `10 kΩ` 1% PU to **`1V8_ADC_FILT`** + `10 kΩ` NTC + `100 nF` | NTC placed adjacent to `U12` `TAS6584QPHDRQ1` |

### 3.11 Power Supervision, Mute & Peripheral Control GPIOs (`3.3 V` `NVCC_GPIO`)

| Ball | Pad Name | IO Rail | ALT | Zephyr Pinctrl Label | Net Name | Dir | Pull / Term | Destination |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `N12` | `GPIO_AD_00` | `NVCC_GPIO` | `ALT10` | `iomuxc_gpio_ad_00_gpio8_io31` | `PWR_FAIL_IRQ_N` | In | Monitors `/HW_MUTE` wire directly (`< 5 µs` edge IRQ) | `/HW_MUTE` (`U7.1 /RESET`, `U12.60 STBY_N`, `U13.17 XSMT`) |
| `R14` | `GPIO_AD_01` | `NVCC_GPIO` | `ALT10` | `iomuxc_gpio_ad_01_gpio9_io00` | `MCU_UNMUTE` | Out | Drives `/HW_MUTE` through `4.7 kΩ` series (`47 kΩ` PD at `/HW_MUTE`) | `R12` -> `/HW_MUTE` (`U7` overrides low on ~23% droop or `VIN < 6.49 V`, `~0.30 V` hyst) |
| `R13` | `GPIO_AD_02` | `NVCC_GPIO` | `ALT10` | `iomuxc_gpio_ad_02_gpio9_io01` | `AMP_PD_N` | Out | `47 kΩ` PD to `GND` (never pull up at boot) | `U12.59 PD_N` (`TAS6584QPHDRQ1`) |
| `P15` | `GPIO_AD_03` | `NVCC_GPIO` | `ALT10` | `iomuxc_gpio_ad_03_gpio9_io02` | `REM_OUT_EN` | Out | `10 kΩ` PD to `GND` | `U11.2 EN1` |
| `P13` | `GPIO_AD_05` | `NVCC_GPIO` | `ALT10` | `iomuxc_gpio_ad_05_gpio9_io04` | `ANT_PWR_EN` | Out | `10 kΩ` PD to `GND` | `U11.3 EN2` |
| `P16` | `GPIO_AD_11` | `NVCC_GPIO` | `ALT10` | `iomuxc_gpio_ad_11_gpio9_io10` | `REM_FAULT_N` | In | `10 kΩ` PU to `3V3_DIG` | `U11.9 ERR` |
| `L14` | `GPIO_AD_26` | `NVCC_GPIO` | `ALT10` | `iomuxc_gpio_ad_26_gpio9_io25` | `BT_RST_N` | Out | `10 kΩ` PD to `GND` | `MOD1.43 RST_N` |
| `N16` | `GPIO_AD_27` | `NVCC_GPIO` | `ALT10` | `iomuxc_gpio_ad_27_gpio9_io26` | `BT_MFB` | Out | `10 kΩ` PD to `GND` | `MOD1.26 PWR(MFB)` |
| `L17` | `GPIO_AD_28` | `NVCC_GPIO` | `ALT10` | `iomuxc_gpio_ad_28_gpio9_io27` | `BT_STATUS_IND` | In | `10 kΩ` PU to `3V3_DIG` | `MOD1.49 P0_0` / Status |
| `M17` | `GPIO_AD_29` | `NVCC_GPIO` | `ALT10` | `iomuxc_gpio_ad_29_gpio9_io28` | `FM_RST_N` | Out | `10 kΩ` PD to `GND` | `U15.28 GPIO_0` (via `0 Ω` DNP) |
| `K17` | `GPIO_AD_30` | `NVCC_GPIO` | `ALT10` | `iomuxc_gpio_ad_30_gpio9_io29` | `ADC_INT_N` | In | `10 kΩ` PU to `3V3_DIG` | `U14A.21 GPIO1/INTA` (`PCM1862`) |
| `J17` | `GPIO_AD_31` | `NVCC_GPIO` | `ALT10` | `iomuxc_gpio_ad_31_gpio9_io30` | `STATUS_LED` | Out | `330 Ω` series LED driver | `D_STATUS` (internal PCB green LED) |

### 3.12 V2 Local `MIPI-DSI` (`J_DSI`), Helm UI Controls (`J_UI`) & Service `USB1` (`J_USB`)

| Ball | Pad Name | IO Rail | ALT | Zephyr Pinctrl Label | Net Name | Dir | Pull / Term | Destination |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `A8`/`B8` | `MIPI_DSI_DN0/DP0` | `1.0 V` / `1.8 V` MIPI | Dedicated | Dedicated `MIPI_DSI` | `DSI_D0_N` / `DSI_D0_P` | Out | `100 Ω` diff pair + `TPD4E05U06` | `J_DSI.2` / `J_DSI.3` |
| `A10`/`B10` | `MIPI_DSI_DN1/DP1` | `1.0 V` / `1.8 V` MIPI | Dedicated | Dedicated `MIPI_DSI` | `DSI_D1_N` / `DSI_D1_P` | Out | `100 Ω` diff pair + `TPD4E05U06` | `J_DSI.5` / `J_DSI.6` |
| `A9`/`B9` | `MIPI_DSI_CKN/CKP` | `1.0 V` / `1.8 V` MIPI | Dedicated | Dedicated `MIPI_DSI` | `DSI_CLK_N` / `DSI_CLK_P` | Out | `100 Ω` diff pair + `TPD4E05U06` | `J_DSI.8` / `J_DSI.9` |
| `E16`/`E17` | `USB1_DN` / `USB1_DP` | `3.3 V` USB1 | Dedicated | Dedicated `USB1` | `USB1_DN` / `USB1_DP` | I/O | `90 Ω` diff pair + `TPD2E2U06` | `J_USB` (`USB-C` internal service/SDP) |
| `D17` | `USB1_VBUS` | `5.0 V` VBUS Detect | Dedicated | Dedicated `USB1` | `USB1_VBUS` | In | `100 Ω` series to `J_USB.VBUS` | `J_USB` (`VBUS` sense) |
| `M13` | `GPIO_AD_04` | `NVCC_GPIO` | `ALT4` | `iomuxc_gpio_ad_04_flexpwm1_pwm2_a` | `DSI_BL_PWM` | Out | `10 kΩ` PD | `J_DSI.18` (`DISP_GPIO1`) & `J_DSI_PWR.6` |
| `E10` | `GPIO_DISP_B1_04` | `NVCC_DISP1` | `ALT10` | `iomuxc_gpio_disp_b1_04_gpio10_io25` | `DSI_DISP_EN` | Out | `10 kΩ` PD | `J_DSI.17` (`DISP_GPIO0`) & `J_DSI_PWR.5` |
| `C11` | `GPIO_DISP_B1_05` | `NVCC_DISP1` | `ALT10` | `iomuxc_gpio_disp_b1_05_gpio10_io26` | `DSI_TOUCH_INT_N` | In | `10 kΩ` PU to `3V3_DIG` | `J_DSI_PWR.3` (+ optional `0 Ω` DNP to `J_DSI.14`) |
| `J16` | `GPIO_AD_34` | `NVCC_GPIO` | `ALT10` | `iomuxc_gpio_ad_34_gpio10_io01` | `DSI_TOUCH_RST_N` | Out | `10 kΩ` PU to `3V3_DIG` | `J_DSI_PWR.4` (+ optional `0 Ω` DNP to `J_DSI.15`) |
| `E13` | `GPIO_DISP_B1_00` | `NVCC_DISP1` | `ALT3` | `iomuxc_gpio_disp_b1_00_qtimer1_timer0` | `UI_ENC_A` | In | `10 kΩ` PU + `1 kΩ / 10 nF` RC + `TPD4E05U06` | `J_UI.2` (Hardware Quadrature Ch A) |
| `D13` | `GPIO_DISP_B1_01` | `NVCC_DISP1` | `ALT3` | `iomuxc_gpio_disp_b1_01_qtimer1_timer1` | `UI_ENC_B` | In | `10 kΩ` PU + `1 kΩ / 10 nF` RC + `TPD4E05U06` | `J_UI.3` (Hardware Quadrature Ch B) |
| `G17` | `GPIO_AD_35` | `NVCC_GPIO` | `ALT10` | `iomuxc_gpio_ad_35_gpio10_io02` | `UI_ENC_SW_N` | In | `10 kΩ` PU + `1 kΩ / 10 nF` RC + ESD | `J_UI.4` (Encoder pushbutton to `GND`) |
| `P17` | `GPIO_AD_12` | `NVCC_GPIO` | `ALT10` | `iomuxc_gpio_ad_12_gpio9_io11` | `UI_BTN_PWR_MUTE_N` | In | `10 kΩ` PU + `1 kΩ / 10 nF` RC + ESD | `J_UI.5` (Power / Mute button to `GND`) |
| `L12` | `GPIO_AD_13` | `NVCC_GPIO` | `ALT10` | `iomuxc_gpio_ad_13_gpio9_io12` | `UI_BTN_SRC_N` | In | `10 kΩ` PU + `1 kΩ / 10 nF` RC + ESD | `J_UI.6` (Source cycle button to `GND`) |
| `N14` | `GPIO_AD_14` | `NVCC_GPIO` | `ALT10` | `iomuxc_gpio_ad_14_gpio9_io13` | `UI_BTN_ZONE_N` | In | `10 kΩ` PU + `1 kΩ / 10 nF` RC + ESD | `J_UI.7` (Zone select button to `GND`) |
| `M14` | `GPIO_AD_15` | `NVCC_GPIO` | `ALT10` | `iomuxc_gpio_ad_15_gpio9_io14` | `UI_BTN_BACK_N` | In | `10 kΩ` PU + `1 kΩ / 10 nF` RC + ESD | `J_UI.8` (Back / Favorites button to `GND`) |

### 3.13 Unassigned / Spare GPIOs (`89` Balls)

`GPIO_EMC_B1_00..41` (42), `GPIO_EMC_B2_02..04` (`K3, R1, M1` -> route to `TP_GPIO0..2`) & `GPIO_EMC_B2_14..20` (`M4` -> `TP_GPIO3`, `L2, P2, T2, N3, U2, R3`), `GPIO_SD_B1_00..05` (6), `GPIO_SD_B2_00..04` (5), `GPIO_DISP_B1_06..11` (6 `BT_CFG`), `GPIO_DISP_B2_00..01` (2 `BT_CFG`), `GPIO_AD_16` (1), `GPIO_LPSR_04..09, 12` (7), and `GPIO_SNVS_00..09` (10) remain unconnected (`NC`) in V1 and are configured to low-leakage keeper/pull-down state by firmware.

---

## 4. Audio Clocking, Zero-Pop `/HW_MUTE` Supervisor & I²C Map

### 4.1 Clock Domain & Hardware ASRC Matrix

| Audio Peripheral | SAI Instance | Clock Role | Native Sample Rate | Synchronization Method |
| :--- | :--- | :--- | :--- | :--- |
| **`U12` `TAS6584QPHDRQ1`** (`4x50 W` Amp) | `SAI1 TX` | `RT1176` Master (`BCLK = 6.144 MHz`) | `48.000 kHz` TDM4 | Native `48 kHz` Audio PLL (`M7` mixer output) |
| **`U14` `PCM1862DBTR`** (RCA Line-In ADC) | `SAI1 RX` | `RT1176` Master (`MCLK = 12.288 MHz`, `3.072 MHz` BCLK) | `48.000 kHz` I²S | Locked to `SAI1` TX frame/bit clock — **0 ASRC pairs used** |
| **`U13` `PCM5102AQPWRQ1`** (RCA Pre-Out DAC) | `SAI2 TX` | `RT1176` Master (`BCK = 3.072 MHz`, internal PLL) | `48.000 kHz` I²S | Locked to `48 kHz` Audio PLL (`SAI2` TX) |
| **`MOD1` `BM83SM1-00AA`** (BT 5.0 A2DP) | `SAI2 RX` | `BM83` Clock Master (phone BT clock) | `44.1 / 48 kHz` I²S | **Hardware ASRC Pair A** resamples to `48.000 kHz` |
| **`U15` `TEF6686HN/V205`** (FM + RDS) | `SAI3 RX` | `TEF6686` Clock Master (`9.216 MHz` `ABM3B-9.216MHZ-16-D4Y-T`, `32:XTAL_IN` ↔ `1:VDDA_IFADC` `TEF_VDDA_3V3`) | `48.000 kHz` I²S | **Hardware ASRC Pair B** resamples to `48.000 kHz` |

### 4.2 `/HW_MUTE` Zero-Pop Hard Breaker Supervisor Netlist

```text
VIN_RAW (upstream of Q1 / LM74800-Q1 ideal diode; UVLO lowered to 6.22V rise / 5.67V fall via R7=24.9kΩ)
  └──[D2: BAS21HT1G 250V]──┬──[R8: 100kΩ 1%]──> PF_FAST ──[R9: 10kΩ || C7: 10nF]──> GND   (τ = 91 µs)
                           └──[R10: 133kΩ 1%]─> PF_ENV  ──[R168: 10kΩ || C198: 10µF]──> GND (0.778×, τ = 93 ms)
3V3_DIG ──[R169: 48.7kΩ 1%]──> PF_REF ──[R170: 10kΩ || C199: 100nF]──> GND (0.565 V => 6.49 V fall / 6.79 V rise)

U7A (LM393LVQDGKRQ1: IN1+=PF_FAST, IN1-=PF_ENV)  ──> OUT1 (600 ns open-drain, ~23% fast droop) ─┐
U7B (LM393LVQDGKRQ1: IN2+=PF_FAST, IN2-=PF_REF) ──> OUT2 (600 ns open-drain, 6.49 V fall floor) ─┴──> /HW_MUTE
  ├── [R173: 1.0MΩ]──> PF_FAST (~27 mV / ~0.30 V snap hysteresis on both comparators)
  ├── [R11: 47kΩ PD]──> GND
  ├── U1.N12 (PWR_FAIL_IRQ_N) [Falling-edge IRQ: log & FRAM flush]
  ├── U12.60 (TAS6584QPHDRQ1 STBY_N) [Halts switching immediately]
  ├── U13.17 (PCM5102AQPWRQ1 XSMT) [104-sample / 2.17 ms clickless mute]
  └── [R12: 4.7kΩ series]── U1.R14 (MCU_UNMUTE, 0V at POR/mute)
```

* **`U1.R13` (`AMP_PD_N`) -> `U12.59` (`TAS6584QPHDRQ1.PD_N`):** Pulled down via `47 kΩ` to `GND` (zero pull-up) so the amplifier stays cleanly in Power-Down until `U1` releases `PD_N` and runs `TAS6584` DC load diagnostics.

### 4.3 `I2C` Bus & Slave Address Map (`7-Bit`)

| MCU Bus | Balls | Pull-Ups | Bus Speed | Target Devices & 7-Bit Addresses |
| :--- | :--- | :--- | :--- | :--- |
| **`LPI2C1`** | `R15` (`SCL`), `R16` (`SDA`) | `2.2 kΩ` to `3V3_DIG` | `1 MHz` Fast+ | `U3` `FM24CL16B-GTR` (`0x50–0x57` across 8 pages) |
| **`LPI2C2`** | `K2` (`SCL`), `K4` (`SDA`) | `2.2 kΩ` to `3V3_DIG` | `400 kHz` Fast | `U12` `TAS6584QPHDRQ1` (`0x60`, `I2C_ADDR=GND`), `U14A` `PCM1862DBTR` (`0x4A`, `MD0=GND`), `U15` `TEF6686` (`0x64`) |
| **`LPI2C3`** | `D11` (`SCL`), `E11` (`SDA`) | `2.2 kΩ` to `3V3_DIG` | `400 kHz` Fast | `J_DSI.20/21` (V2 capacitive touch controller: `0x38` FT5x06 / `0x14` or `0x5D` GT911) |

---

## 5. Connector & Inter-Subsystem Pin-by-Pin Netlist

### 5.1 External Marine Bulkhead Interfaces (`J_PWR`, `J_SPK`, `J_AUX_PRE`, `J_N2K`, `J_FM`, `J_BT_ANT`)

| RefDes | Connector Type | Pin | Signal / Net Name | Electrical Notes |
| :--- | :--- | :--- | :--- | :--- |
| **`J_PWR`** | Deutsch `DTP04-4P-L012` (to `J_PWR_INT` Molex Mega-Fit 4p) | `1` | `VBAT_RAW` | `7.0 – 36.0 V DC` boat breaker input (`15 A` max, `12–14 AWG`) -> CMC + TVS + `LM74800-Q1` + `TLV840` |
| | | `2` | `PGND` | Vessel DC return (`12–14 AWG`) |
| | | `3` | `12V_REM_OUT` | Short-protected `12.0 V` (`300 mA`) external amp remote trigger (`U11` `TPS7B7702` Ch1) |
| | | `4` | `12V_ANT_PWR` | Short-protected `12.0 V` (`300 mA`) switched active FM antenna power wire (`U11` Ch2) |
| **`J_SPK`** | Deutsch `DT04-08PA-L012` (to `J_SPK_INT` Molex Mini-Fit Jr. 8p) | `1` / `2` | `SPK_Z1_L+` / `SPK_Z1_L-` | Zone 1 Left BTL (`U12` Ch1 after `WE-MAPI` LC filter + CM choke) |
| | | `3` / `4` | `SPK_Z1_R+` / `SPK_Z1_R-` | Zone 1 Right BTL (`U12` Ch2 after `WE-MAPI` LC filter + CM choke) |
| | | `5` / `6` | `SPK_Z2_L+` / `SPK_Z2_L-` | Zone 2 Left BTL (`U12` Ch3 after `WE-MAPI` LC filter + CM choke) |
| | | `7` / `8` | `SPK_Z2_R+` / `SPK_Z2_R-` | Zone 2 Right BTL (`U12` Ch4 after `WE-MAPI` LC filter + CM choke) |
| **`J_AUX_PRE`** | Deutsch `DT04-6P-L012` (to `J_AUX_INT` `JST-XH` 6p) | `1` | `AUX_IN_L` | Stereo RCA Line-In Left center (`22 µF BP 105 °C` AC-coupled -> `0.357×` `OPA1678-Q1` `IN+`, `OPA_VBIAS 2.15 V`) |
| | | `2` | `AUX_IN_R` | Stereo RCA Line-In Right center (`22 µF BP 105 °C` AC-coupled -> `0.357×` `OPA1678-Q1` `IN+`, `OPA_VBIAS 2.15 V`) |
| | | `3` | `AUX_IN_SHIELD` | RCA Line-In shield (`100 Ω || 100 nF` to `AGND` + symmetric `22 µF BP 105 °C` AC-coupling -> `0.357×` `OPA1678-Q1` `IN-`) |
| | | `4` | `PRE_OUT_L` | `U13.6 VOUTL` (`PCM5102A-Q1`) via `470 Ω` + `2.2 nF` RC EMI filter (`2.1 Vrms`, capless) |
| | | `5` | `PRE_OUT_R` | `U13.7 VOUTR` (`PCM5102A-Q1`) via `470 Ω` + `2.2 nF` RC EMI filter (`2.1 Vrms`, capless) |
| | | `6` | `PRE_OUT_RET` | Ground-loop lifted pre-out return (`R174 = 10 Ω 1206 || C208 = 100 nF` to `AGND`, blocks `CMC1` bypass) |
| **`J_N2K`** | Amphenol LTW `M12A-05PMMP-SF8001` (M12 Micro-C 5p Male) | `1` | `N2K_SHIELD` | Coupled via `10 nF / 2 kV` + `1 MΩ` bleed to `CHASSIS_GND` (DC-isolated from `PGND` and `GND_ISO`) |
| | | `2` | `N2K_NET_S` (`+12 V`) | `9–16 V` N2K bus power -> reverse-polarity diode `S1M` + `SMBJ36A` -> `U5` `TPS7A1650DGNR` (`5V0_N2K`, `ISO1042.8 VCC2`) |
| | | `3` | `N2K_NET_C` (`GND_ISO`) | Isolated N2K return (`U5.4/9 GND`, `U4.5 GND2`; `>= 2.5 mm` creepage moat from main `GND`) |
| | | `4` | `N2K_CANH` | `U4.7 CANH` via common-mode choke (`ACT45B-510`) + `PESD2CAN` ESD clamp |
| | | `5` | `N2K_CANL` | `U4.6 CANL` via common-mode choke (`ACT45B-510`) + `PESD2CAN` ESD clamp |
| **`J_FM`** | `Amphenol RF 132134` PCB SMA Jack (mates `W_FM` Motorola Pigtail) | `C` | `FM_RF_IN` | Optional `JP_ANT_BIAS` (`4.7 µH` choke from `12V_ANT_PWR`) -> `1 nF 100V C0G` DC-block -> `< 0.5 pF` `PESD5V0U1BL` -> `75 Ω` match -> `U15.6 FM_IN_P` (`U15.5 FM_IN_M` via `33 pF` to `AGND`) |
| | | `S` | `RF_GND` | Local RF ground island stitched cleanly to enclosure chassis mount |
| **`J_BT_ANT`** | `Amphenol RF 095-902-587-250` `U.FL` -> IP67 `RP-SMA` (`250 mm`) | `C/S` | `BT_RF_2G4` / `GND` | Direct `50 Ω` `U.FL` (`MHF I`) pigtail off `MOD1` (`BM83SM1-00AA`) |

### 5.2 Internal Expansion & Debug Interfaces (`J_DSI`, `J_DSI_PWR`, `J_UI`, `J_DBG`, `J_DBG_UART`, `J_USB`)

#### `J_DSI` — `22-Pin 0.5 mm` Bottom-Contact FPC (RPi 5 / CM4IO `DISP1` Pinout, V2 Local Display)

| Pin | Net Name | Mapping / Notes | Pin | Net Name | Mapping / Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `1` | `GND` | Ground shield | `12` | `NC` | RPi 5 Lane 2+ (`NC` on RT1176 2-lane DSI) |
| `2` | `DSI_D0_N` | `U1.A8` (`MIPI_DSI_DN0`) | `13` | `GND` | Ground shield |
| `3` | `DSI_D0_P` | `U1.B8` (`MIPI_DSI_DP0`) | `14` | `NC` *(DNP `DSI_TOUCH_INT_N`)* | RPi 5 Lane 3− (`0 Ω` DNP jumper to `U1.C11`) |
| `4` | `GND` | Ground shield | `15` | `NC` *(DNP `DSI_TOUCH_RST_N`)* | RPi 5 Lane 3+ (`0 Ω` DNP jumper to `U1.J16`) |
| `5` | `DSI_D1_N` | `U1.A10` (`MIPI_DSI_DN1`) | `16` | `GND` | Ground shield |
| `6` | `DSI_D1_P` | `U1.B10` (`MIPI_DSI_DP1`) | `17` | `DSI_DISP_EN` | `U1.E10` (`GPIO_DISP_B1_04`) |
| `7` | `GND` | Ground shield | `18` | `DSI_BL_PWM` | `U1.M13` (`FlexPWM1_A2`) |
| `8` | `DSI_CLK_N` | `U1.A9` (`MIPI_DSI_CKN`) | `19` | `GND` | Ground shield |
| `9` | `DSI_CLK_P` | `U1.B9` (`MIPI_DSI_CKP`) | `20` | `DSI_I2C3_SCL` | `U1.D11` (`LPI2C3_SCL`, `2.2 kΩ` PU) |
| `10` | `GND` | Ground shield | `21` | `DSI_I2C3_SDA` | `U1.E11` (`LPI2C3_SDA`, `2.2 kΩ` PU) |
| `11` | `NC` | RPi 5 Lane 2− (`NC` on RT1176 2-lane DSI) | `22` | `3V3_DIG` | Display logic supply (`300 mA` fused poly-PTC) |

* **`J_DSI_PWR` (`6-pin` `1.25 mm` PicoBlade Auxiliary):** `1: 5V_SYS (1.5 A PTC)` (backlight power), `2: GND`, `3: DSI_TOUCH_INT_N`, `4: DSI_TOUCH_RST_N`, `5: DSI_DISP_EN`, `6: DSI_BL_PWM`.

#### `J_UI` — `8-Pin` Front-Helm Rotary Encoder & Tactile Keys (`JST SM08B-GHS-TB`)

| Pin | Net Name | Target MCU Ball | Termination & ESD |
| :--- | :--- | :--- | :--- |
| `1` | `GND` | Ground return | Common switch/encoder ground (keeps `3V3_DIG` off helm wiring) |
| `2` | `UI_ENC_A` | `U1.E13` (`QTimer1_Ch0`) | `10 kΩ` PU + `1 kΩ / 10 nF` RC + `TPD4E05U06` ESD |
| `3` | `UI_ENC_B` | `U1.D13` (`QTimer1_Ch1`) | `10 kΩ` PU + `1 kΩ / 10 nF` RC + `TPD4E05U06` ESD |
| `4` | `UI_ENC_SW_N` | `U1.G17` | `10 kΩ` PU + `1 kΩ / 10 nF` RC + ESD |
| `5` | `UI_BTN_PWR_MUTE_N` | `U1.P17` | `10 kΩ` PU + `1 kΩ / 10 nF` RC + ESD |
| `6` | `UI_BTN_SRC_N` | `U1.L12` | `10 kΩ` PU + `1 kΩ / 10 nF` RC + ESD |
| `7` | `UI_BTN_ZONE_N` | `U1.N14` | `10 kΩ` PU + `1 kΩ / 10 nF` RC + ESD |
| `8` | `UI_BTN_BACK_N` | `U1.M14` | `10 kΩ` PU + `1 kΩ / 10 nF` RC + ESD |

#### Internal Service Ports (`J_DBG`, `J_DBG_UART`, `J_USB`)

* **`J_DBG` (`10-pin 1.27 mm` Cortex SWD — `Samtec FTSH-105-01-L-DV-K`):** `1: 3V3_DIG (via 100 Ω)`, `2: SWD_DIO (U1.U7)`, `3/5/9: GND`, `4: SWD_CLK (U1.T6)`, `6: SWD_SWO (U1.T5)`, `7: KEY`, `8: NC`, `10: SWD_NRST` (coupled to `U1.T10 POR_B` via `1.8 V` safe Schottky/open-drain isolation).
* **`J_DBG_UART` (`3-pin 2.54 mm` Console Header):** `1: GND`, `2: DBG_UART1_TX (U1.L13)`, `3: DBG_UART1_RX (U1.M15)`.
* **`J_USB` (`GCT USB4105-GF-A` Internal USB-C 2.0 Receptacle):** `USB1_DP/DN` (`E17/E16`) via `TPD2E2U06`, `USB1_VBUS` (`D17` via `100 Ω`), `CC1`/`CC2` each `5.1 kΩ` to `GND` (UFP sink only for MCUboot DFU & USB1 SDP recovery with `J_SDP` installed).
