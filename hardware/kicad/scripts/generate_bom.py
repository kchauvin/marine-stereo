#!/usr/bin/env python3
"""
100% Netlist-Synced Orderable PCBA BOM Generator for Open Marine Stereo V1.
Reads hardware/kicad/outputs/marine_stereo_v1.xml directly and writes:
  - hardware/bom/marine_stereo_v1_pcb_bom.csv
  - docs/full_electrical_bom.md
"""

import csv
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[3]
XML_PATH = ROOT_DIR / "hardware" / "kicad" / "outputs" / "marine_stereo_v1.xml"
CSV_PATH = ROOT_DIR / "hardware" / "bom" / "marine_stereo_v1_pcb_bom.csv"
MD_PATH = ROOT_DIR / "docs" / "full_electrical_bom.md"

CATEGORY_ORDER = [
    "ICs & Modules",
    "Crystals & Oscillators",
    "Power Inductors, Chokes & Ferrites",
    "Discrete Semiconductors, MOSFETs, TVS & ESD",
    "Fuses",
    "Connectors & Headers",
    "Capacitors",
    "Resistors",
    "Thermistors",
]

CONNECTOR_ALIASES = {
    "J1": "J1 [J_PWR_INT]",
    "J2": "J2 [J_SPK_INT]",
    "J3": "J3 [J_AUX_INT]",
    "J4": "J4 [J_N2K]",
    "J5": "J5 [J_FM]",
    "J6": "J6 [J_DBG]",
    "J7": "J7 [J_DBG_UART]",
    "J8": "J8 [J_USB]",
    "J9": "J9 [J_SDP]",
    "J10": "J10 [J_DSI]",
    "J11": "J11 [J_DSI_PWR]",
    "J12": "J12 [J_UI]",
    "J13": "J13 [J_ETH]",
    "JP1": "JP1 [JP_ANT_BIAS]",
}

# 100-unit distributor reference pricing (USD, rounded cleanly to $0.01)
UNIT_PRICE_100 = {
    # ICs & Modules
    "MIMXRT1176CVM8A": 12.40,
    "IS25LP128F-JBLE": 1.45,
    "FM24CL16B-GTR": 1.65,
    "ISO1042DWVR": 2.45,
    "TPS7A1650DGNR": 1.35,
    "LM74800QDRRRQ1": 1.65,
    "TLV840MADL30DBVRQ1": 0.58,
    "LM393LVQDGKRQ1": 0.48,
    "LM61460AASQRJRRQ1": 3.85,
    "TPS62903QRYTRQ1": 1.45,
    "TPS7A2033PDQNR": 0.38,
    "TPS7B7702QPWPRQ1": 2.15,
    "TAS6584QPHDRQ1": 9.80,
    "PCM5102AQPWRQ1": 2.85,
    "PCM1862DBTR": 2.75,
    "OPA1678QDGKRQ1": 0.92,
    "TEF6686HN/V205": 3.25,
    "BM83SM1-00AA": 7.95,
    "DP83825IRMQR": 1.55,
    # Crystals & Oscillators
    "ABM8-24.000MHZ-B2-T": 0.38,
    "ECS-.327-9-34B-TR": 0.42,
    "7M-9.216MEEQ-T": 0.45,
    "ABM3B-9.216MHZ-16-D4Y-T": 0.52,
    "ECS-3225MV-092-BN-TR": 1.15,
    # Power Inductors, Chokes & Ferrites
    "7448262013": 14.50,
    "PH9455.105NL": 4.85,
    "7448261004": 3.45,
    "XAL6060-472MEB": 1.85,
    "DFE252012F-1R5M=P2": 0.45,
    "XFL4020-472MEB": 1.15,
    "ACT45B-510-2P-TL003": 0.55,
    "VAMV1009AA-100MM2": 1.15,
    "DFE322520FD-1R0M=P2": 0.38,
    "LQM21PN4R7MGRD": 0.18,
    "LQW15ANR12J00D": 0.12,
    "BLM18PG121SN1D": 0.06,
    "BLM18AG601SN1D": 0.06,
    # Discrete Semiconductors, MOSFETs, TVS & ESD
    "BUK7Y7R6-100E,115": 1.10,
    "5.0SMDJ36A": 1.35,
    "BAT54HT1G": 0.08,
    "BAS21HT1G": 0.07,
    "MMSZ5231B-7-F": 0.08,
    "SMBJ18A": 0.22,
    "RB521S-30TE61": 0.08,
    "TPD2E2U06DRLR": 0.24,
    "LTST-C191KGKT": 0.09,
    "S1M-E3/61T": 0.11,
    "SMBJ36A": 0.22,
    "PESD2CAN,215": 0.28,
    "PESD5V0U1BL,315": 0.18,
    "PESD5V0S1BL,315": 0.14,
    "TPD4E05U06DQAR": 0.32,
    # Fuses
    "MF-FSMF030X-2": 0.22,
    "MF-NSMF150-2": 0.24,
    # Connectors & Headers
    "172065-0304": 1.65,
    "105310-1104": 1.45,
    "0039281083": 0.95,
    "B6B-XH-A(LF)(SN)": 0.28,
    "M12A-05PMMP-SF8001": 6.85,
    "132134": 4.10,
    "FTSH-105-01-L-DV-K": 1.65,
    "61300311121": 0.18,
    "USB4105-GF-A": 0.85,
    "61300421121": 0.22,
    "10051922-2210ELF": 1.15,
    "0532610671": 0.78,
    "SM08B-GHS-TB(LF)(SN)": 0.55,
    "ARJP11A-MASA-B-A-EMU2": 3.15,
    "61300211121": 0.14,
    # Thermistor
    "ERT-J1VG103FA": 0.12,
    # Capacitors
    "EEU-FR1H471": 0.68,
    "C1206C103KGRAC7800": 0.18,
    "C3225X7R1H106M250AC": 0.42,
    "GRM32ER61C476KE15L": 0.38,
    "GCJ31CR72A105KA01L": 0.16,
    "GCM31CR71H225KA55L": 0.18,
    "GCM21BR71H105KA03L": 0.09,
    "GCM21BR72A224KA37L": 0.11,
    "GRM21BR61E106KA73L": 0.12,
    "GCM1885C2A102JA16D": 0.04,
    "GCM188R71H224KA64D": 0.05,
    "GCM188R71H472KA37D": 0.03,
    "GCM188R72A104KA64D": 0.04,
    "GRM1885C1H103JA01D": 0.03,
    "GRM1885C1H222JA01D": 0.03,
    "GRM1885C2A331JA01D": 0.04,
    "GRM188R61A226ME15D": 0.11,
    "GRM188R61C475KAAJD": 0.06,
    "GRM188R61E225KA12D": 0.05,
    "UWP1H2R2MCL1GB": 0.24,
    "UUP1E220MCL1GS": 0.34,
    "GRM188R71C104KA01D": 0.02,
    "GRM188R71C105KA12D": 0.04,
    "GRM1555C1H120JA01D": 0.02,
    "GRM1555C1H220JA01D": 0.02,
    "GRM1555C1H330JA01D": 0.02,
    "GRM155R61A105KE15D": 0.02,
    "GRM155R61A225KE95D": 0.03,
    "GRM155R71C104KA88D": 0.01,
    "GRM155R71C224KA12D": 0.02,
}


def ref_sort_key(ref: str):
    m = re.match(r"^([A-Za-z]+)(\d+)(.*)$", ref)
    if m:
        return (m.group(1), int(m.group(2)), m.group(3))
    return (ref, 0, "")


def categorize_ref(ref: str) -> str:
    if ref.startswith("NTC"):
        return "Thermistors"
    m = re.match(r"^([A-Za-z]+)", ref)
    prefix = m.group(1) if m else ref
    if prefix in ("U", "MOD"):
        return "ICs & Modules"
    if prefix == "Y":
        return "Crystals & Oscillators"
    if prefix in ("L", "CMC", "FB"):
        return "Power Inductors, Chokes & Ferrites"
    if prefix in ("Q", "D"):
        return "Discrete Semiconductors, MOSFETs, TVS & ESD"
    if prefix == "F":
        return "Fuses"
    if prefix in ("J", "JP"):
        return "Connectors & Headers"
    if prefix == "C":
        return "Capacitors"
    if prefix == "R":
        return "Resistors"
    raise ValueError(f"Unknown component RefDes prefix for BOM classification: {ref}")


def lookup_unit_price(mpn: str) -> float:
    if mpn in UNIT_PRICE_100:
        return UNIT_PRICE_100[mpn]
    if mpn.startswith("RC0402"):
        return 0.01
    if mpn.startswith("RC0603"):
        return 0.02
    if mpn.startswith("RC0805"):
        return 0.03
    if mpn.startswith("RC1206"):
        return 0.05
    raise KeyError(f"Missing explicit 100-unit price for MPN '{mpn}'")


def shorten_footprint(fp: str) -> str:
    return fp.split(":", 1)[1] if ":" in fp else fp


def md_escape(text: str) -> str:
    return text.replace("|", "\\|").replace("$", "\\$")


def build_bom():
    root = ET.parse(XML_PATH).getroot()
    purchased_groups = defaultdict(list)
    pcb_features = defaultdict(list)
    raw_pop = 0
    raw_dnp = 0
    raw_pcb = 0

    for comp in root.findall("./components/comp"):
        ref = comp.attrib["ref"]
        if ref.startswith("#"):
            continue
        fields = {f.attrib["name"]: (f.text or "") for f in comp.findall("./fields/field")}
        mfr = fields.get("Manufacturer", "").strip()
        mpn = fields.get("MPN", "").strip()
        desc = fields.get("Description", "").strip()
        val = (comp.findtext("value") or "").strip()
        fp = (comp.findtext("footprint") or "").strip()
        if not mfr or not mpn:
            raise ValueError(f"Component {ref} missing Manufacturer or MPN in {XML_PATH}")

        if mfr == "PCB Fabrication":
            raw_pcb += 1
            pcb_features[(mfr, mpn, fp)].append((ref, val, desc))
            continue

        is_dnp = fields.get("DNP", "").strip() == "DNP"
        populate = "No (DNP)" if is_dnp else "Yes"
        if is_dnp:
            raw_dnp += 1
        else:
            raw_pop += 1

        cat = categorize_ref(ref)
        purchased_groups[(populate, cat, mfr, mpn, fp)].append((ref, val, desc))

    cat_rank = {c: i for i, c in enumerate(CATEGORY_ORDER)}
    sorted_keys = sorted(
        purchased_groups.keys(),
        key=lambda k: (
            0 if k[0] == "Yes" else 1,
            cat_rank[k[1]],
            min(ref_sort_key(x[0]) for x in purchased_groups[k]),
        ),
    )

    csv_rows = []
    pop_total = 0.0
    dnp_total = 0.0
    pop_qty_sum = 0
    dnp_qty_sum = 0

    for line_no, key in enumerate(sorted_keys, 1):
        populate, cat, mfr, mpn, fp = key
        items = sorted(purchased_groups[key], key=lambda x: ref_sort_key(x[0]))
        qty = len(items)
        designators = ", ".join(x[0] for x in items)

        # Canonical display value & concise consolidated description
        vals = sorted({x[1] for x in items}, key=lambda v: (-len(v), v))
        val_disp = vals[0]
        descs = []
        seen_d = set()
        for r, _v, d in items:
            alias = CONNECTOR_ALIASES.get(r)
            d_clean = d
            if alias and alias not in d_clean:
                d_clean = f"{alias} — {d_clean}"
            if d_clean and d_clean not in seen_d:
                seen_d.add(d_clean)
                descs.append(d_clean)
        desc_disp = descs[0] if len(descs) == 1 else f"{descs[0]} (+{len(descs) - 1} usage roles)"

        unit_usd = lookup_unit_price(mpn)
        ext_usd = round(qty * unit_usd, 2)
        if populate == "Yes":
            pop_total += ext_usd
            pop_qty_sum += qty
        else:
            dnp_total += ext_usd
            dnp_qty_sum += qty

        csv_rows.append(
            {
                "Line": line_no,
                "Category": cat,
                "Populate": populate,
                "Qty": qty,
                "Designators": designators,
                "Value": val_disp,
                "Footprint": shorten_footprint(fp),
                "Manufacturer": mfr,
                "MPN": mpn,
                "Description": desc_disp,
                "Unit_USD_100": f"{unit_usd:.2f}",
                "Ext_USD_100": f"{ext_usd:.2f}",
            }
        )

    assert pop_qty_sum == raw_pop, f"POP qty mismatch: {pop_qty_sum} != {raw_pop}"
    assert dnp_qty_sum == raw_dnp, f"DNP qty mismatch: {dnp_qty_sum} != {raw_dnp}"

    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    with CSV_PATH.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "Line", "Category", "Populate", "Qty", "Designators",
                "Value", "Footprint", "Manufacturer", "MPN", "Description",
                "Unit_USD_100", "Ext_USD_100",
            ],
        )
        writer.writeheader()
        writer.writerows(csv_rows)

    pop_rows = [r for r in csv_rows if r["Populate"] == "Yes"]
    dnp_rows = [r for r in csv_rows if r["Populate"] != "Yes"]

    # System cost rollup (100-unit estimates)
    bare_pcb_usd = 18.50
    enclosure_bulkhead_usd = 108.09  # docs/enclosure_and_connector_bom.md Section 5
    internal_harnesses_usd = 13.85   # docs/enclosure_and_connector_bom.md Section 5
    external_pigtails_usd = 28.50    # docs/enclosure_and_connector_bom.md Section 5
    pcba_only_usd = round(pop_total + bare_pcb_usd, 2)
    unit_in_box_usd = round(pcba_only_usd + enclosure_bulkhead_usd + internal_harnesses_usd, 2)
    full_kit_usd = round(unit_in_box_usd + external_pigtails_usd, 2)

    # Compute populated subtotals per category
    cat_subtotals = {}
    for cat in CATEGORY_ORDER:
        c_rows = [r for r in pop_rows if r["Category"] == cat]
        c_qty = sum(int(r["Qty"]) for r in c_rows)
        c_ext = sum(float(r["Ext_USD_100"]) for r in c_rows)
        cat_subtotals[cat] = (len(c_rows), c_qty, c_ext)

    lines = [
        "# Open Marine Stereo V1 — Full Electrical & Orderable PCBA BOM",
        "",
        "100% netlist-synchronized Bill of Materials exported directly from "
        "[`hardware/kicad/outputs/marine_stereo_v1.xml`](../hardware/kicad/outputs/marine_stereo_v1.xml) "
        "by [`hardware/kicad/scripts/generate_bom.py`](../hardware/kicad/scripts/generate_bom.py). "
        "Every Reference Designator, Value, Footprint, Manufacturer, MPN, and DNP attribute matches the 7-sheet KiCad 10 schematic capture.",
        "",
        "- **Orderable CSV Export:** [`hardware/bom/marine_stereo_v1_pcb_bom.csv`](../hardware/bom/marine_stereo_v1_pcb_bom.csv)",
        f"- **Populated V1 Electronic Parts:** `{pop_qty_sum}` placements across `{len(pop_rows)}` unique consolidated line items",
        f"- **V1 DNP Parts (Protected Footprints):** `{dnp_qty_sum}` placements across `{len(dnp_rows)}` consolidated line items (`U16`, `J13`, Ethernet passives, split N2K termination, optional `0 Ω` straps)",
        f"- **PCB Artwork Features (No Component):** `{raw_pcb}` non-BOM features (`H1..H4` chassis mounting pads, `TP1..TP8` SMD test points)",
        f"- **Total Placed/DNP Schematic Symbols (excl. `#PWR*`/`#FLG*`):** `{pop_qty_sum + dnp_qty_sum + raw_pcb}` (`{pop_qty_sum + dnp_qty_sum}` purchased BOM parts)",
        "",
        "---",
        "",
        "## 1. Executive BOM & System Cost Rollup (100-Unit Estimates, USD)",
        "",
        "> [!NOTE]",
        "> Electronic unit prices below are 100-unit distributor planning estimates. Mechanical enclosure, marine bulkhead connectors, internal flying-lead harnesses, and external mating pigtails come directly from [`docs/enclosure_and_connector_bom.md`](./enclosure_and_connector_bom.md).",
        "",
        "| Cost Bucket | Line Items | Qty / Board | Est. Subtotal (100-Unit) | Source |",
        "|---|---:|---:|---:|---|",
    ]
    for cat in CATEGORY_ORDER:
        n_lines, n_qty, c_ext = cat_subtotals[cat]
        lines.append(f"| Populated PCBA — {cat} | {n_lines} | {n_qty} | \\${c_ext:.2f} | `marine_stereo_v1_pcb_bom.csv` |")

    lines.extend([
        f"| **Populated V1 Electronic Components Subtotal** | **{len(pop_rows)}** | **{pop_qty_sum}** | **\\${pop_total:.2f}** | **XML Netlist Exact Match** |",
        f"| 4-Layer Marine Bare PCB Fabrication (2 oz outer / 1 oz inner, ENIG) | — | 1 | \\${bare_pcb_usd:.2f} | Fab estimate (~110 x 150 mm) |",
        f"| **Assembled V1 Electronics + Bare PCB** | **{len(pop_rows)}** | **{pop_qty_sum + 1}** | **\\${pcba_only_usd:.2f}** | *(Excl. SMT/THT labor)* |",
        f"| Sealed Die-Cast Enclosure & Bulkhead Connectors | 13 | 17 | \\${enclosure_bulkhead_usd:.2f} | [`enclosure_and_connector_bom.md`](./enclosure_and_connector_bom.md) |",
        f"| Internal Sealed Harness Assemblies (`J1`, `J2`, `J3`, `J_N2K`, `J_FM`) | 5 | 5 | \\${internal_harnesses_usd:.2f} | [`enclosure_and_connector_bom.md`](./enclosure_and_connector_bom.md) |",
        f"| **Sealed Black-Box Marine Unit (Enclosure + Harnesses + PCBA)** | — | — | **\\${unit_in_box_usd:.2f}** | **V1 Headless Shipped Box** |",
        f"| External Boat-Side Mating Pigtails (Deutsch DT + Motorola FM + RCA) | 5 | 5 | \\${external_pigtails_usd:.2f} | [`enclosure_and_connector_bom.md`](./enclosure_and_connector_bom.md) |",
        f"| **Complete Boat-Ready Kit (Sealed Unit + Boat-Side Pigtails)** | — | — | **\\${full_kit_usd:.2f}** | **Full Retail/DIY Kit** |",
        f"| *Optional Delta: Populate All V1 DNP Ethernet & Service Straps* | *{len(dnp_rows)}* | *{dnp_qty_sum}* | *+\\${dnp_total:.2f}* | *Populates `U16` + `J13` RJ45* |",
        "",
        "---",
        "",
        "## 2. Design Refinements Locked During Schematic Capture",
        "",
        "| RefDes | Schematic / Datasheet Verification Update | Rationale |",
        "|---|---|---|",
        "| `U5` | Updated from `TPS7A1633DGNR` (`3V3_N2K`) to **`TPS7A1650DGNR` (`5V0_N2K`)** | `U4` (`ISO1042DWVR` pin 8 `VCC2`) requires `4.5–5.5 V` recommended operating voltage on the isolated bus side. |",
        "| `U9` | Selected exact adjustable VQFN-9 **`TPS62903QRYTRQ1`** with `R22 = 11.0 kΩ` on `MODE/S-CONF` | Sets `1.0 MHz` Auto-PFM external feedback mode with `45.3 kΩ / 10.0 kΩ` dividing `3V3_DIG` to `3.318 V`. |",
        "| `U10` | Exact X2SON-4 pinout **`TPS7A2033PDQNR`** (`1:OUT, 2:GND, 3:EN, 4:IN, 5:EP`) | Sequenced from `5V_PG` (`U8.5`), filtered via `FB1` (`120 Ω`) into ultra-low-noise `3V3_AVDD`. |",
        "| `U11` | **`TPS7B7702QPWPRQ1`** with `SENSE_EN/SENSE_SEL = GND` & `SENSE2` `750 Ω / 750 Ω` divider | Caps `ADC_ANT_ISENSE` at `<= 1.65 V` (safe for `1.8 V` `LPADC1`), protects `12V_REM_OUT` / `12V_ANT_PWR` at `295 mA` (`887 Ω`). |",
        "| `U12` | **`TAS6584QPHDRQ1`** (`I2C_ADDR = GND -> 0x60`), `9:GPIO_1`=`/WARN`, `59:PD_N`, `60:STBY_N`, `61:FAULT_N` + 8x `SLOA337` LC | Dual-stage `10 µH (12 A) / 1 µF (100 V)` + `1.0 µH (7.5 A) / 220 nF (100 V)` + `10 Ω / 330 pF` snubbers feeding `J2 [J_SPK_INT]`. |",
        "| `J1`, `CMC1` | **`172065-0304`** Mega-Fit Slim (`23 A/pin`) + **`PH9455.105NL`** (`22 A`, `1.0 mH`, `30×19 mm` vertical toroid, pins `1/4` & `2/3`) + `J3.6` `PRE_OUT_RET` ground lift (`10 Ω || 100 nF`) | Matches stock `L_CommonMode_PulseElectronics_PH9455x105NL_1` (`Ø 2.1 mm` drills, 70% smaller area; RTV retention); `R174 || C208` prevents external-amp DC return from bypassing `CMC1`. |",
        "| `U6`, `U7`, `D2` | **`LM393LVQDGKRQ1`** (`VSSOP-8`, `600 ns` open-drain) + **`BAS21HT1G`** + **`R173 = 1.0 MΩ`** hysteresis (`PF_FAST` ↔ `/HW_MUTE`), **`R10 = 133 kΩ`**, **`R169 = 48.7 kΩ`**, **`R7 = 24.9 kΩ`** | Adds `~27 mV` (`~0.30 V` input) snap hysteresis, widens fast-droop threshold to `~23%` (`> 200 mΩ` bass margin at `15 A`), and sets floor to `6.49 V` fall / `6.79 V` rise (`> 0.68 V` above `LM74800` max UVLO-falling `5.81 V`). |",
        "| `U14`, `U17` | **`U14` (`PCM1862DBTR`, `0x4A`)** + **`U17` (`OPA1678QDGKRQ1`, `VSSOP-8`, `5V_AVDD`)** as **`0.357×` (`-8.94 dB`, `28 kΩ / 10 kΩ`) diff stage** on **`2.15 V` `OPA_VBIAS`** (`13.3 kΩ / 10 kΩ`) with **`22 µF 25 V` `105 °C` bi-polar AC-coupling** (`UUP1E220MCL1GS`) | Satisfies both guaranteed `OPA1678` `V_CM` (`[0.50, 3.00] V`) and `V_OUT` (`[0.80, 4.20] V`) at full `2.1 Vrms` (`2.29 Vrms` max), lowers HPF corners to `0.19–0.26 Hz` (`> 56 dB` 50/60 Hz CMRR), upgrades to `105 °C` caps (`+9 dB` PGA restores unity). |",
        "| `U15`, `Y3` | **`TEF6686HN/V205`** (`SOT617-3` `5x5 mm` QFN-32, `0x64`) clocked by **`Y3` `9.216 MHz` fundamental `5.0×3.2 mm` SMD crystal** (`ABM3B-9.216MHZ-16-D4Y-T`, `-40 to +85 °C`, `ESR <= 100 Ω`) | Wired `32:XTAL_IN ↔ 1:VDDA_IFADC` per NXP `TEF668X` Rev. 4 Fig. 4 & Table 14, isolated onto **`TEF_VDDA_3V3`** via **`FB7` (`BLM18PG121SN1D`) + `C207` (`10 µF`) + `C152` (`100 nF`)** to block shared `3V3_AVDD` audio rail noise. |",
        "| `MOD1` | **`BM83SM1-00AA`** 52-pad Bluetooth 5.0 module with onboard `U.FL` RF jack (Pin 25 `VDD_IO` left `NC` per DS70005402) | Hosts HCI UART2 (`CTS/RTS`), PCM I2S (`3:BCLK, 2:LRCK, 4:DR0`), `RST_N`, `MFB`, and `P0_0` status indicator. |",
        "| `U16`, `J13` | **`DP83825IRMQR`** + **`ARJP11A-MASA-B-A-EMU2`** (DNP in V1); `R133..R136` (`47 kΩ` PDs) populated | Always populates `BT_CFG08..11` strap pull-downs on `GPIO_DISP_B2_02..05` while leaving Ethernet zero-cost in V1. |",
        "",
        "---",
        "",
        "## 3. Populated V1 PCBA BOM Tables (Grouped by Subsystem Category)",
        "",
    ])

    for cat in CATEGORY_ORDER:
        c_rows = [r for r in pop_rows if r["Category"] == cat]
        if not c_rows:
            continue
        c_qty = sum(int(r["Qty"]) for r in c_rows)
        c_ext = sum(float(r["Ext_USD_100"]) for r in c_rows)
        lines.extend([
            f"### 3.{CATEGORY_ORDER.index(cat) + 1} {cat} ({len(c_rows)} Lines / {c_qty} Parts — \\${c_ext:.2f})",
            "",
            "| Line | Qty | Designators | Value | Footprint | Manufacturer | MPN | Description | Unit | Ext |",
            "|---:|---:|---|---|---|---|---|---|---:|---:|",
        ])
        for r in c_rows:
            lines.append(
                f"| {r['Line']} | {r['Qty']} | `{r['Designators']}` | `{r['Value']}` | "
                f"`{r['Footprint']}` | {md_escape(r['Manufacturer'])} | `{r['MPN']}` | "
                f"{md_escape(r['Description'])} | \\${r['Unit_USD_100']} | \\${r['Ext_USD_100']} |"
            )
        lines.append("")

    lines.extend([
        "---",
        "",
        f"## 4. V1 DNP (Do Not Populate) BOM & PCB Artwork Features",
        "",
        f"### 4.1 V1 DNP Protected Footprints ({len(dnp_rows)} Lines / {dnp_qty_sum} Parts — Optional +\\${dnp_total:.2f})",
        "",
        "| Line | Qty | Designators | Value | Footprint | Manufacturer | MPN | Description | Unit | Ext |",
        "|---:|---:|---|---|---|---|---|---|---:|---:|",
    ])
    for r in dnp_rows:
        lines.append(
            f"| {r['Line']} | {r['Qty']} | `{r['Designators']}` | `{r['Value']}` | "
            f"`{r['Footprint']}` | {md_escape(r['Manufacturer'])} | `{r['MPN']}` | "
            f"{md_escape(r['Description'])} | \\${r['Unit_USD_100']} | \\${r['Ext_USD_100']} |"
        )

    lines.extend([
        "",
        f"### 4.2 PCB Artwork / Non-BOM Features ({raw_pcb} Placements — \\$0.00 Purchased)",
        "",
        "| Qty | Designators | Footprint | MPN | Description |",
        "|---:|---|---|---|---|",
    ])
    for (mfr, mpn, fp), items in sorted(pcb_features.items()):
        items_s = sorted(items, key=lambda x: ref_sort_key(x[0]))
        refs = ", ".join(x[0] for x in items_s)
        lines.append(f"| {len(items_s)} | `{refs}` | `{shorten_footprint(fp)}` | `{mpn}` | {md_escape(items_s[0][2])} |")

    lines.extend([
        "",
        "---",
        "",
        "## 5. PCB Fabrication, DFM & Marine Conformal Coating Rules",
        "",
        "- **Stackup & Copper Weight:** 4-layer FR-4 (`Tg >= 170 °C`), ENIG surface finish, **`2 oz` outer / `1 oz` inner** copper weight (`L1` Signal/Power -> `L2` Split Ground `GND` / `PGND` / `AGND` -> `L3` Power Rails + Impedance Signals -> `L4` Secondary Signal/Thermal). `2 oz` outer copper limits Class-D BTL output trace heating and provides wide low-inductance high-current pours around `J1`, `Q1/Q2`, `U8`, and `U12` (`SLOA337` LC stages).",
        "- **NMEA 2000 Galvanic Isolation Moat (`Sheet 03`):** Maintain **`>= 2.5 mm`** copper-free keepout across all 4 layers beneath `U4` (`ISO1042DWVR`, `SOIC-8 Wide` `8.0 mm` creepage) separating MCU `GND`/`3V3_DIG` from isolated bus `GND_ISO`/`5V0_N2K`. Only `U4` crosses the moat; `C1` (`10 nF 2 kV`) + `R3` (`1 MΩ`) and `C88` (`10 nF 2 kV`) + `R94` (`1 MΩ`) bridge `GND`/`N2K_SHIELD` to `CHASSIS_GND` with >= `2.0 mm` clearance.",
        "- **BGA Escape (`U1` `MIMXRT1176CVM8A`, `0.8 mm` pitch `17x17` MAPBGA-289):** `0.35 mm` NSMD ball pads, `0.20 mm` finished drill / `0.40 mm` microvia/through-via capture pad, `0.10 mm` (`4 mil`) trace/space under BGA breakout; internal `DCDC_ANA` / `VDD_SOC` / `VDD_LPSR` decoupling caps on `L4` directly beneath the BGA courtyard.",
        "- **Controlled Impedance Targets:** MIPI-DSI `100 Ω` differential (`J10`), USB 2.0 `90 Ω` differential (`J8`), NMEA 2000 `120 Ω` differential (`U4`–`L4`–`J4`), FM RF antenna `75 Ω` single-ended coplanar waveguide (`J5`–`L22`–`U15`), QSPI `50 Ω` single-ended length-matched within `±1.5 mm` (`U1`–`U2`, series `R74 = 22 Ω` close to `U1`).",
        "- **Thermal Management & Marine Conformal Coating:** `U12` (`TAS6584QPHDRQ1`, `HTQFP-64` **Top-Side Exposed Pad**) couples directly upward via `Laird Tflex HD90000` (`1.5 mm`, `7.5 W/m·K`) gap pad to an internal aluminum boss milled onto the `Hammond 1550Z120FBK` lid (`RθJC_top` heat path). Mask `J1..J13`, `JP1`, and the top exposed copper pad of `U12`, then apply **MG Chemicals `419D` acrylic conformal coating** (MIL-I-46058C / IPC-CC-830B) across both sides of the PCBA for salt-fog corrosion immunity.",
        "",
    ])

    MD_PATH.parent.mkdir(parents=True, exist_ok=True)
    MD_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"Generated CSV BOM ({len(csv_rows)} lines, {pop_qty_sum} POP + {dnp_qty_sum} DNP = {pop_qty_sum + dnp_qty_sum} parts; plus {raw_pcb} PCB features)")
    print(f"  -> {CSV_PATH}")
    print(f"  -> {MD_PATH}")
    print(f"Rollup USD (100u): Populated Elec=${pop_total:.2f}, PCBA+BarePCB=${pcba_only_usd:.2f}, SealedUnit=${unit_in_box_usd:.2f}, FullKit=${full_kit_usd:.2f}, DNP_Delta=${dnp_total:.2f}")


if __name__ == "__main__":
    build_bom()
