# Sealed Marine Enclosure, Motorola FM Pigtail & Connector BOM

> [!NOTE]
> This mechanical and interconnect specification targets an **IP67 / IP68 watertight, salt-fog-resistant marine black box** designed around the **`Hammond 1550Z120FBK`** flanged die-cast aluminum enclosure, **TE Connectivity DEUTSCH `DTP`/`DT`** sealed connectors, an **M12 Micro-C NMEA 2000** bulkhead drop, and a **true sealed Motorola-style (`DIN 41585`) FM antenna pigtail**.

---

## 1. Sealed Die-Cast Aluminum Enclosure & Thermal Architecture

### 1.1 Primary Housing Selection: `Hammond 1550Z120FBK`

| Parameter | Primary V1 Enclosure (`Hammond 1550Z120FBK`) | Optional V2-Display Oversized Variant (`Hammond 1550Z124FBK`) |
| :--- | :--- | :--- |
| **Dimensions (`L x W x H`)** | `171.2 x 121.2 x 55.4 mm` (`198 mm` overall across mounting flanges) | `222.5 x 146.6 x 55.1 mm` |
| **Construction & Coating** | Thick-wall die-cast aluminum alloy (`ADC12` / `A360`), textured black polyester powder coat with masked unpainted ground bosses | Identical thick-wall die-cast aluminum w/ factory welded mounting flanges |
| **Ingress & Corrosion Protection** | **IP66 / IP67 / IP68** and **NEMA 4 / 4X / 6 / 6P**; `-40 °C` to `+150 °C` molded silicone sponge tongue-and-groove gasket | **IP66 / IP67 / IP68** & **NEMA 4X** |
| **Hardware Isolation** | Captive M4 stainless steel lid screws thread **outside** the gasket perimeter (`0` screw-hole leak paths) | Captive M4 stainless steel lid screws outside gasket perimeter |
| **Target PCB Outline** | **`155 x 105 mm`** (`4-` or `6-layer` `FR-4` `TG170`, `2 oz` outer copper) | Same `155 x 105 mm` PCB or expanded V2 front-lid glass cutout carrier |

### 1.2 Condensation Prevention & Passive Class-D Cooling

1. **Pressure-Equalization Breather Vent (`V1` — `Amphenol LTW VENT-PS1NBK-O8001`):**
   * When a `4x50 W` amplifier enclosure warms up under load and is suddenly splashed with cold seawater or hosed down, internal air contraction creates strong negative vacuum pressure across seals and Deutsch wire grommets. Installing a single **`M12x1.5` IP68 / IP69K hydrophobic/oleophobic ePTFE breather vent** equalizes barometric pressure (`> 550 mL/min @ 7 kPa`) while blocking salt spray and pressurized washdowns.
2. **Passive Thermal Bridge (`TAS6584QPHDRQ1` Top-Side PowerPAD):**
   * `U12` (**`TAS6584QPHDRQ1`**, `HTQFP-64`, `14 x 14 mm`) places its exposed thermal slug on the **top** of the package.
   * Couple `U12` directly to an anodized/bare aluminum thermal pedestal bolted to the inner wall/base/lid of the `1550Z120FBK` using a **`1.5–2.0 mm` `15 x 15 mm` silicone gap pad (`>= 5.0 W/m·K`)** (`Laird Tflex HD700` or `Bergquist GP5000S35`). This turns the entire powder-coated die-cast aluminum housing into a silent, fanless marine heatsink with zero moisture-entry vents.
3. **PCB Moisture Protection:**
   * Coat both sides of the assembled PCB in **`IPC-CC-830` silicone or acrylic conformal coating** (masking internal headers `J_DBG`, `J_USB`, `J_DSI`, `J_UI`, and RF `SMA`/`U.FL` connectors).

---

## 2. Motorola-Style FM Antenna Pigtail Assembly (`W_FM` + `G_FM` + `J_FM`)

> [!IMPORTANT]
> **Why a Pigtail + Gland Instead of a Chassis-Mount Motorola Socket?**
> Standard panel-mount Motorola (`DIN 41585`) chassis sockets are non-sealed hollow metal tubes—saltwater spray travels straight down the center pin barrel into the enclosure, corroding the tuner front-end. Every commercial black-box marine stereo (`Fusion`, `Garmin`, `JL Audio`) solves this by running a continuous sealed coax **pigtail** through the chassis wall.

### 2.1 Mechanical Stack (Outside Vessel -> Inside Sealed PCB)

1. **External Boat-Side Interface:** **In-Line Female Motorola Antenna Receptacle (`DIN 41585` / `JASO D 502`)** accepting every standard passive or amplified marine AM/FM whip plug (`Shakespeare`, `Digital Antenna`, `Glomex`, `Metra`). Seal the overmold-to-jacket transition with adhesive-lined `3:1` dual-wall marine heat-shrink (`TE ATUM-12/4-0`).
2. **Continuous Marine Coax (`250–300 mm`):** **`RG-58C/U`** (`4.95 mm` OD, tinned-copper braid + stranded tinned center conductor + black UV-stabilized PVC/PE jacket, e.g., `Belden 8262` or `Times Microwave LMR-195`). *(Note: at 88–108 MHz FM broadcast wavelengths, `250 mm` of `50 Ω` `RG-58` into the `75 Ω` `TEF6686` L-match adds `< 0.08 dB` loss with negligible mismatch.)*
3. **Bulkhead Compression Gland (`G_FM`):** **`Lapp SKINTOP ST-M 12x1.5` (`53111200`)** polyamide cable gland (`3.5–7.0 mm` neoprene clamping range seals tightly around `5.0 mm` `RG-58`) + **`Lapp GMP-GL-M 12x1.5` (`53119100`)** flanged locknut (`IP68 5 bar` / `IP69K`).
4. **Internal Service Disconnect (`W_FM` -> `J_FM`):** Crimp an **`Amphenol RF 132113` Straight Male `SMA` Crimp Plug** (`50 Ω`, `RG-58`/`LMR-195`) onto the inside coax tail, mating onto a PCB-mounted **Vertical Female `SMA` Jack (`Amphenol RF 132134`)** (`J_FM`). Technicians can unthread the internal SMA connector to remove the PCB cleanly without disturbing the IP68 wall gland.
5. **Active FM Antenna Power (`12V_ANT_PWR`):** Active marine FM whips typically have either a **separate blue `12 V` lead** (routed to **`J_PWR` Pin 4**, `TPS7B7702-Q1` Ch 2 short-protected `12.0 V @ 300 mA` with `LPADC1` open/short current telemetry) or phantom coax bias (protected via optional PCB bias-tee jumper `JP_ANT_BIAS`).

### 2.2 COTS Sourcing Options for Prototype vs. Production Builders

| Build Approach | Components Used | Notes |
| :--- | :--- | :--- |
| **Production / Custom Crimp** *(Recommended)* | Cut a **`Metra 44-EC12`** (`12"` Motorola male-to-female extension cable, keeping the overmolded Female `DIN 41585` end) + slide through `Lapp 53111200` M12 gland + crimp internal **`Amphenol RF 132113`** SMA male plug | Preserves smooth round coax jacket inside the gland for true `IP68` compression; internal SMA disconnects cleanly |
| **Zero-Crimp Prototype Alternative** | **`Metra 40-EU20`** (Female `DIN 41585` Motorola to Female FAKRA-B pigtail) + `Lapp` split-seal gland or sealed bulkhead FAKRA-to-SMA adapter | Requires zero RF hex crimp tool during initial bench bring-up |

---

## 3. End-Plate Bulkhead Segregation Layout

Mounting all waterproof connectors on the two opposing **`121 x 55 mm`** vertical sidewalls keeps the top lid completely flat (zero top-face gasket cutouts in V1) and physically separates high-current `15 A` / Class-D switching harnesses (**End Plate A**) from sensitive NMEA 2000, analog RCA, FM RF, and `2.4 GHz` Bluetooth lines (**End Plate B**).

```mermaid
flowchart TB
    subgraph WALL_A["End Plate A - 121 x 55 mm (High-Current Power and Speakers)"]
        PWR["J_PWR: Deutsch DTP04-4P-L012 (25A VBAT, PGND, 12V REM_OUT, 12V ANT_PWR)"]
        SPK["J_SPK: Deutsch DT04-08PA-L012 (8-pin Zone 1 and Zone 2 BTL Speakers)"]
        VENT["V1: Amphenol LTW VENT-PS1NBK-O8001 (M12x1.5 IP68/IP69K Breather Vent)"]
    end

    subgraph BOX["Hammond 1550Z120FBK Sealed Body (171 x 121 x 55 mm) - Internal Access Under Lid"]
        PCB["155 x 105 mm PCB + TAS6584QPHDRQ1 Thermal Bridge + Internal J_USB / J_DBG / V2 J_DSI / J_UI"]
    end

    subgraph WALL_B["End Plate B - 121 x 55 mm (Isolated NMEA 2000, Audio I/O and RF)"]
        N2K["J_N2K: Amphenol LTW M12A-05PMMP-SF8001 (5-pin NMEA 2000 Micro-C Male)"]
        FM["G_FM + W_FM: Lapp SKINTOP 53111200 M12 Gland + 250mm Female Motorola Pigtail"]
        AUX["J_AUX_PRE: Deutsch DT04-6P-L012 (6-pin to 4x Gold RCA Breakout Harness)"]
        BT["J_BT_ANT: Amphenol RF 095-902-587-250 IP67 RP-SMA + TE 2.4GHz Stub Whip"]
    end

    WALL_A --- BOX
    BOX --- WALL_B
```

### 3.1 Bulkhead Cutout Schedule (`End Plate A` & `End Plate B`)

| Wall | RefDes | Connector / Gland | Panel Cutout / Drill Pattern | IP Rating |
| :--- | :--- | :--- | :--- | :--- |
| **End Plate A** | `J_PWR` | `DTP04-4P-L012` (Flanged) | `21.8 x 21.8 mm` rounded rect + `2x Ø4.5 mm` flange holes (`38.1 mm` C-to-C) + `DTP4P-L012-GKT` | `IP68` |
| **End Plate A** | `J_SPK` | `DT04-08PA-L012` (Flanged) | `36.4 x 20.8 mm` rounded rect + `2x Ø4.5 mm` flange holes (`51.8 mm` C-to-C) + `DT8P-L012-GKT` | `IP68` |
| **End Plate A** | `V1` | `VENT-PS1NBK-O8001` | `Ø12.2 mm` circular clearance hole + `Lapp 53119100` M12 locknut inside | `IP68` / `IP69K` |
| **End Plate B** | `J_N2K` | `M12A-05PMMP-SF8001` | `PG9` (`Ø15.3 mm`) circular hole with O-ring flange | `IP68` / `IP69K` |
| **End Plate B** | `G_FM` | `Lapp SKINTOP 53111200` | `Ø12.2 mm` circular clearance hole + `Lapp 53119100` M12 locknut inside | `IP68 (5 bar)` |
| **End Plate B** | `J_AUX_PRE` | `DT04-6P-L012` (Flanged) | `24.4 x 20.8 mm` rounded rect + `2x Ø4.5 mm` flange holes (`42.9 mm` C-to-C) + flange gasket | `IP68` |
| **End Plate B** | `J_BT_ANT` | `095-902-587-250` (`RP-SMA`) | `Ø6.5 mm` D-flat hole (external O-ring + lockwasher + hex nut) | `IP67` |

---

## 4. Complete Orderable Mechanical, Connector & Mating Harness BOM

*(Estimated pricing in USD for qty `1–25` prototype builds via DigiKey, Mouser, and Deutsch distributor stock; drops `~25–35%` at 100+ volume.)*

### 4.1 Enclosure, Thermal & Chassis-Mounted Bulkhead Components

| RefDes | Manufacturer | Part Number | Description | Qty | Est. Unit Cost |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`ENC1`** | Hammond Mfg | `1550Z120FBK` | Flanged die-cast aluminum enclosure, black, `171.2 x 121.2 x 55.4 mm`, IP68 silicone gasket *(Opt V2: `1550Z124FBK`)* | `1` | \$24.50 |
| **`V1`** | Amphenol LTW | `VENT-PS1NBK-O8001` | `M12x1.5` IP68 / IP69K hydrophobic ePTFE pressure-equalization breather vent | `1` | \$3.40 |
| **`TPAD1`** | Laird / Bergquist | `Tflex HD700` / `GP5000S35` | `15 x 15 x 2.0 mm` `5.0 W/m·K` thermal gap pad coupling `TAS6584QPHDRQ1` top PowerPAD to aluminum block | `1` | \$1.80 |
| **`J_PWR`** | TE Deutsch | `DTP04-4P-L012` | 4-pin flanged receptacle housing (`Size 12`, `25 A/pin`, IP68) | `1` | \$7.20 |
| **`J_PWR_G`** | TE Deutsch | `DTP4P-L012-GKT` | Closed-cell flange sealing gasket for `DTP04-4P-L012` | `1` | \$1.50 |
| **`J_PWR_W`** | TE Deutsch | `WP-4P` | Orange receptacle wedgelock for `DTP04-4P` | `1` | \$0.90 |
| **`J_PWR_C`** | TE Deutsch | `0460-204-12141` | Size 12 nickel-plated solid pin contact (`12–14 AWG`) for chassis side | `4` | \$0.75 (\$3.00) |
| **`J_SPK`** | TE Deutsch | `DT04-08PA-L012` | 8-pin A-keyed flanged receptacle housing (`Size 16`, `13 A/pin`, IP68) | `1` | \$10.50 |
| **`J_SPK_G`** | TE Deutsch | `DT8P-L012-GKT` | Flange sealing gasket for `DT04-08PA-L012` | `1` | \$1.60 |
| **`J_SPK_W`** | TE Deutsch | `W8P` | Receptacle wedgelock for `DT04-08PA` | `1` | \$1.05 |
| **`J_SPK_C`** | TE Deutsch | `0460-215-16141` | Size 16 nickel-plated solid pin contact (`14–16 AWG`) for chassis speaker side | `8` | \$0.48 (\$3.84) |
| **`J_AUX_PRE`** | TE Deutsch | `DT04-6P-L012` | 6-pin flanged receptacle kit (`Pin 1–3` RCA Line-In, `Pin 4–6` RCA Pre-Out; flange gasket included/kit) | `1` | \$8.40 |
| **`J_AUX_W`** | TE Deutsch | `W6P` | Receptacle wedgelock for `DT04-6P` | `1` | \$0.95 |
| **`J_AUX_C`** | TE Deutsch | `0460-202-16141` | Size 16 nickel-plated solid pin contact (`16–20 AWG`) for chassis audio side | `6` | \$0.45 (\$2.70) |
| **`J_N2K`** | Amphenol LTW | `M12A-05PMMP-SF8001` | M12 A-coded 5-pin Male panel receptacle (NMEA 2000 Micro-C bulkhead, IP68/IP69K) | `1` | \$5.60 |
| **`G_FM`** | Lapp | `53111200` | `SKINTOP ST-M 12x1.5` IP68 (`5 bar`) polyamide gland (`3.5–7.0 mm` cable clamp) for Motorola pigtail | `1` | \$1.95 |
| **`NUT_M12`** | Lapp | `53119100` | `SKINTOP GMP-GL-M 12x1.5` flanged locknut (`1x` for `G_FM`, `1x` for `V1`) | `2` | \$0.45 (\$0.90) |
| **`W_FM_CAB`** | Metra / Belden | `44-EC12` (cut) | `300 mm` Motorola `DIN 41585` Female in-line receptacle on `RG-58` marine tinned coax | `1` | \$5.50 |
| **`W_FM_SMA`** | Amphenol RF | `132113` | `50 Ω` Straight Male `SMA` Crimp Plug for `RG-58` / `LMR-195` (internal side of FM pigtail) | `1` | \$6.50 |
| **`J_BT_ANT`** | Amphenol RF | `095-902-587-250` | IP67 `RP-SMA` Female Bulkhead Jack to `MHF I` (`U.FL`) Right-Angle Plug (`250 mm` `1.37 mm` coax) | `1` | \$9.50 |
| **`ANT_BT`** | TE / Linx | `ANT-2.4-CW-RH-RPS` | IP67 `2.4 GHz` reduced-height quarter-wave `RP-SMA` stub antenna (`-0.9 dBi` omni) | `1` | \$6.80 |
| **Subtotal — Sealed Chassis & Bulkhead Hardware** | | | | | **~\$108.09** |

### 4.2 Internal PCB Connectors & Headers

| RefDes | Manufacturer | Part Number | Description | Qty | Est. Unit Cost |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`J_PWR_INT`** | Molex | `172065-0304` | `Mega-Fit` Slim 4-circuit vertical header (`5.70 mm` pitch, `23 A/pin`) for internal `J_PWR` harness | `1` | \$1.65 |
| **`J_SPK_INT`** | Molex | `39-28-8080` (`5566-08A`) | `Mini-Fit Jr.` 8-circuit vertical header (`4.20 mm` pitch, `9–13 A/pin`) for internal `J_SPK` harness | `1` | \$1.40 |
| **`J_AUX_INT`** | JST | `B6B-XH-A` | `JST-XH` `2.50 mm` 6-pin vertical shrouded header for internal `J_AUX_PRE` shielded harness | `1` | \$0.35 |
| **`J_FM`** | Amphenol RF | `132134` | `50 Ω` Straight PCB Through-Hole Female `SMA` Jack (mates internal `W_FM_SMA`) | `1` | \$5.20 |
| **`J_USB`** | GCT | `USB4105-GF-A` | `USB Type-C` 16-pin horizontal SMT `USB 2.0` service/SDP receptacle (inside lid) | `1` | \$0.85 |
| **`J_DBG`** | Samtec | `FTSH-105-01-L-DV-K` | 10-pin (`2x5`) `1.27 mm` keyed Cortex SWD/SWO SMT debug header | `1` | \$1.40 |
| **`J_DBG_UART`** | Generic / Molex | `22-23-2031` | 3-pin `2.54 mm` vertical header (`GND`, `TX`, `RX` Zephyr console) | `1` | \$0.25 |
| **`J_SDP`** | Amphenol / Wurth | `2x2 2.54 mm` Pin Header | 4-pin unshrouded jumper block (`BOOT_MODE0`/`1` SDP recovery straps) | `1` | \$0.20 |
| **`J_DSI`** | Molex | `54548-2271` | 22-pin `0.50 mm` pitch bottom-contact right-angle `ZIF` `FPC` receptacle *(Optional / V2 Ready)* | `1` | \$1.90 |
| **`J_UI`** | JST | `SM08B-GHS-TB` | `JST-GH` 8-pin `1.25 mm` SMT locking right-angle header *(Optional / V2 Ready)* | `1` | \$0.65 |
| **Subtotal — PCB-Mounted Connectors** | | | | | **~\$13.85** |

### 4.3 Vessel-Side Mating Harness Plugs & Sealing Accessories (User Install Kit)

| Mates With | Manufacturer | Part Number | Description | Qty | Est. Kit Cost |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`J_PWR` Mating Plug** | TE Deutsch | `DTP06-4S` + `WP-4S` + `4x 0462-203-12141` | 4-pin female plug, orange wedgelock, `4x` Size 12 sockets (`12–14 AWG`) | `1 kit` | \$6.50 |
| **`J_SPK` Mating Plug** | TE Deutsch | `DT06-08SA` + `W8S` + `8x 0462-209-16141` | 8-pin A-key female plug, wedgelock, `8x` Size 16 sockets (`14–16 AWG`) | `1 kit` | \$8.90 |
| **`J_AUX_PRE` Mating Plug** | TE Deutsch | `DT06-6S` + `W6S` + `6x 0462-201-16141` + `4x RCA` | 6-pin female plug + Size 16 sockets (`16–20 AWG`) wired to `300 mm` 4x Gold Female RCA breakout w/ silicone boots | `1 kit` | \$11.50 |
| **`J_AUX_PRE` Dust Seal** | TE Deutsch | `DT6P-DC` *(splash)* / `DT06-6S-C017` *(IP68)* | Sealing cap / sealed mating blank plug when RCA Aux/Pre-Outs are unused | `1` | \$1.60 |
| **Subtotal — Vessel Mating Harness & Caps** | | | | | **~\$28.50** |

> [!TIP]
> **Alternative Economy Mechanical Kit:** In `25–100+` unit builds, CNC machining flat `1.5 mm` aluminum end plates paired with standard non-flanged Deutsch `DT`/`DTP` panels reduces connector+gasket BOM cost by `~35%`. However, the **flange-mount `-L012` housings + gasket kit + `Hammond 1550Z120FBK`** above require **no special sheet-metal punches** beyond basic drill bits and a small jig-saw/milled rectangle, making first-article prototypes completely repeatable.
