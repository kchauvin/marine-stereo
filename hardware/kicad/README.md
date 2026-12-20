# Open Marine Stereo V1 — KiCad 10 Schematic Project

Hierarchical schematic capture for the **Open Marine Stereo V1** PCB (`marine_stereo_v1`), maintained by hand in **KiCad 10** (`10.0.9`, file format `20260306`).

> [!IMPORTANT]
> The `.kicad_sch` files are now the source of truth. They were originally produced by `scripts/generate_schematic.py` (KiCad 7), then upgraded to KiCad 10 and cleaned up for legibility. **Do not re-run the generator** — it would overwrite every hand edit. It is kept only as a legacy reference for the original part/pin data. KiCad 7 can no longer open these files.

## Hierarchy & Sheets (7 Pages)

| Page | Sheet File | Domain / Contents | Paper |
|---|---|---|---|
| 1 | `marine_stereo_v1.kicad_sch` | Root architecture blocks, star-ground `0 Ω` domain bridges (`R1`, `R2`), `CHASSIS_GND` `10 nF 2 kV` / `1 MΩ` (`C1`, `R3`), M3 mounting holes (`H1..H4`) | A3 |
| 2 | `01_Power_Protection.kicad_sch` | `J1 [J_PWR_INT]` 7–36 V marine input, `CMC1` (`PH9455.105NL`), `5.0SMDJ36A`, `U6` `LM74800-Q1` (`5.67 V` UVLO) + back-to-back `Q1/Q2`, `U7` `LM393LVQDGKRQ1` zero-pop `/HW_MUTE` droop + `6.49 V` floor supervisor w/ `1 MΩ` hysteresis (`D2` `BAS21HT1G`), `U8` `LM61460` (`5V_SYS`), `U9` `TPS62903` (`3V3_DIG`), `U10` `TPS7A2033` (`3V3_AVDD`) + `5V_AVDD`, `U11` `TPS7B7702-Q1` (`12V_REM_OUT` / `12V_ANT_PWR`) | A3 |
| 3 | `02_MCU_Memory_Debug.kicad_sch` | All 289 balls / 12 units of `U1` (`MIMXRT1176CVM8A`), internal DCDC `L3` + decoupling, `Y1` (`24 MHz`), `Y2` (`32.768 kHz`), `U2` (`IS25LP128F-JBLE` QSPI NOR), `U3` (`FM24CL16B-GTR` FRAM), `BT_CFG00..07` PDs, `R54..R73` series termination, `J6` SWD, `J7` UART, `J8` USB-C, `J9` SDP, `TP1..TP8`, `D8` status LED | A2 |
| 4 | `03_NMEA2000_Isolated_CAN.kicad_sch` | Galvanically isolated (`>= 2.5 mm` moat) `U4` `ISO1042DWVR`, `U5` `TPS7A1650DGNR` (`5V0_N2K`), `L4` `ACT45B-510`, `D11` `PESD2CAN`, optional DNP split termination, `J4 [J_N2K]` M12 5-pin | A3 |
| 5 | `04_ClassD_Amp_PreOut.kicad_sch` | `U12` `TAS6584QPHDRQ1` (`0x60`) + 8x `SLOA337` 4th-order LC filters (`L5..L20`) -> `J2 [J_SPK_INT]`, `NTC1` amp thermal monitor, `U13` `PCM5102AQPWRQ1` RCA pre-out DAC (`2.1 Vrms`) | A3 |
| 6 | `05_Radio_BT_AuxIn.kicad_sch` | `J5 [J_FM]` SMA + `JP1` 12 V phantom bias, `Y3` `9.216 MHz` `5032` crystal (`ABM3B-9.216MHZ-16-D4Y-T`, `TEF_VDDA_3V3` via `FB7`+`C207`), `U15` `TEF6686HN/V205` (`5x5` QFN-32), `MOD1` `BM83SM1-00AA` Bluetooth 5.0 (`VDD_IO` NC), `J3 [J_AUX_INT]` (`PRE_OUT_RET` `10 Ω || 100 nF` lift) -> `0.357×` `U17` `OPA1678QDGKRQ1` (`VSSOP-8`, `2.15 V` `OPA_VBIAS`, `22 µF 105 °C BP` caps) -> `U14` `PCM1862DBTR` ADC (`0x4A`, isolated `VREF`) | A3 |
| 7 | `06_Ethernet_DSI_UI.kicad_sch` | V1 DNP 10/100 Ethernet (`U16` `DP83825IRMQR`, `J13 [J_ETH]`) + always-populated `BT_CFG08..11` `47 kΩ` PDs; V2 fused & ESD-protected `J10 [J_DSI]` 22-pin FPC, `J11 [J_DSI_PWR]`, `J12 [J_UI]` helm rotary/button header | A3 |

## Directory Structure

- `marine_stereo_v1.kicad_pro` — KiCad project configuration
- `sym-lib-table` — Project symbol library table mapping `marine_stereo_lib`
- `symbols/marine_stereo_lib.kicad_sym` — Custom verified symbol library (`76` symbols)
- `outputs/marine_stereo_v1_schematics.pdf` — Vector multi-page schematic PDF (7 sheets)
- `outputs/marine_stereo_v1.xml` — KiCad XML netlist (`kicad-cli sch export netlist --format kicadxml`)
- `tools/declutter_schematics.py` — Netlist-safe layout cleanup (stub lengths, label/power orientation, field placement, small part shifts, same-net pin buses). Uses [kicad-mcp-server](https://github.com/mixelpixx/kicad-mcp-server)'s geometry; always diff the netlist afterwards.
- `scripts/`:
  - `kicad7_builder.py` — **Legacy** KiCad 7 S-expression builder (`(version 20230121)`)
  - `parts_catalog.py` — Verified pinouts, footprints, and orderable MPN metadata (reference)
  - `generate_schematic.py` — **Legacy, do not run** — original procedural 7-sheet generator (`463` placed/DNP parts, `478` nets)
  - `verify_netlist.py` — Automated XML verifier (`289/289` `U1` balls vs [`docs/pinmux_and_netlist.md`](../../docs/pinmux_and_netlist.md), 1-pin net / 2-pin short checks, NMEA 2000 galvanic isolation moat check)
  - `generate_bom.py` — Netlist-synced BOM exporter generating `../bom/marine_stereo_v1_pcb_bom.csv` and `../../docs/full_electrical_bom.md`

## Export & Verify

Edit the sheets in KiCad 10 (Schematic Editor), then:

```bash
kicad-cli sch export netlist --format kicadxml -o hardware/kicad/outputs/marine_stereo_v1.xml hardware/kicad/marine_stereo_v1.kicad_sch
kicad-cli sch export pdf -o hardware/kicad/outputs/marine_stereo_v1_schematics.pdf hardware/kicad/marine_stereo_v1.kicad_sch
python3 hardware/kicad/scripts/verify_netlist.py
python3 hardware/kicad/scripts/generate_bom.py
```

On macOS `kicad-cli` lives at `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli`.
