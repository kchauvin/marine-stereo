#!/usr/bin/env python3
"""
Programmatic 7-Sheet Hierarchical KiCad 7 Schematic Generator
for Open Marine Stereo V1 (MIMXRT1176CVM8A + TAS6584-Q1 + NMEA 2000).
All RefDes end strictly in digits (J1..J13, U1..U17, MOD1, L1..L22, D1..D13,
F1..F2, FB1..FB6) so KiCad reports zero annotation warnings.
"""

import json
import sys
from pathlib import Path

# LEGACY: the .kicad_sch files are hand-maintained in KiCad 10 now. Running this
# would overwrite every manual edit (and write KiCad 7 files).
if "--overwrite-hand-edits" not in sys.argv:
    sys.exit("generate_schematic.py is retired: the KiCad 10 sheets are the source of truth. "
             "Pass --overwrite-hand-edits only if you really mean to regenerate from scratch.")
from typing import Dict

from kicad7_builder import PROJECT_NAME, SchCanvas, det_uuid
from parts_catalog import build_symbol_library

REPO_ROOT = Path(__file__).resolve().parents[3]
KICAD_DIR = REPO_ROOT / "hardware" / "kicad"
SYM_DIR = KICAD_DIR / "symbols"
OUT_DIR = KICAD_DIR / "outputs"
RT1176_SRC_SYM = "/tmp/ds_check/MIMXRT1176.kicad_sym"

MFR_YAGEO = "Yageo"
MFR_MURATA = "Murata Electronics"
MFR_KEMET = "KEMET"

FP_R04 = "Resistor_SMD:R_0402_1005Metric"
FP_R06 = "Resistor_SMD:R_0603_1608Metric"
FP_R08 = "Resistor_SMD:R_0805_2012Metric"
FP_R12 = "Resistor_SMD:R_1206_3216Metric"
FP_C04 = "Capacitor_SMD:C_0402_1005Metric"
FP_C06 = "Capacitor_SMD:C_0603_1608Metric"
FP_C08 = "Capacitor_SMD:C_0805_2012Metric"
FP_C1206 = "Capacitor_SMD:C_1206_3216Metric"
FP_C1210 = "Capacitor_SMD:C_1210_3225Metric"
FP_CPOL = "Capacitor_THT:CP_Radial_D12.5mm_P5.00mm"


def res_mpn(val: str, pkg: str = "0603") -> tuple:
    table = {
        ("0R", "0603"): ("RC0603JR-070RL", FP_R06),
        ("0R", "0805"): ("RC0805JR-070RL", FP_R08),
        ("0R", "0402"): ("RC0402JR-070RL", FP_R04),
        ("10R", "0805"): ("RC0805FR-0710RL", FP_R08),
        ("10R", "0603"): ("RC0603FR-0710RL", FP_R06),
        ("22R", "0402"): ("RC0402FR-0722RL", FP_R04),
        ("33R", "0402"): ("RC0402FR-0733RL", FP_R04),
        ("49R9", "0603"): ("RC0603FR-0749R9L", FP_R06),
        ("60R4", "0805"): ("RC0805FR-0760R4L", FP_R08),
        ("100R", "0603"): ("RC0603FR-07100RL", FP_R06),
        ("330R", "0603"): ("RC0603FR-07330RL", FP_R06),
        ("470R", "0603"): ("RC0603FR-07470RL", FP_R06),
        ("750R", "0603"): ("RC0603FR-07750RL", FP_R06),
        ("887R", "0603"): ("RC0603FR-07887RL", FP_R06),
        ("1k0", "0603"): ("RC0603FR-071KL", FP_R06),
        ("1k5", "0603"): ("RC0603FR-071K5L", FP_R06),
        ("2k2", "0603"): ("RC0603FR-072K2L", FP_R06),
        ("4k7", "0603"): ("RC0603FR-074K7L", FP_R06),
        ("5k1", "0603"): ("RC0603FR-075K1L", FP_R06),
        ("6k49", "0603"): ("RC0603FR-076K49L", FP_R06),
        ("10k", "0603"): ("RC0603FR-0710KL", FP_R06),
        ("10k", "0402"): ("RC0402FR-0710KL", FP_R04),
        ("10k2", "0603"): ("RC0603FR-0710K2L", FP_R06),
        ("11k0", "0603"): ("RC0603FR-0711KL", FP_R06),
        ("22k1", "0603"): ("RC0603FR-0722K1L", FP_R06),
        ("24k9", "0603"): ("RC0603FR-0724K9L", FP_R06),
        ("33k2", "0603"): ("RC0603FR-0733K2L", FP_R06),
        ("45k3", "0603"): ("RC0603FR-0745K3L", FP_R06),
        ("47k", "0603"): ("RC0603FR-0747KL", FP_R06),
        ("47k", "0402"): ("RC0402FR-0747KL", FP_R04),
        ("88k7", "0603"): ("RC0603FR-0788K7L", FP_R06),
        ("100k", "0603"): ("RC0603FR-07100KL", FP_R06),
        ("100k", "0402"): ("RC0402FR-07100KL", FP_R04),
        ("240k", "0805"): ("RC0805FR-07240KL", FP_R08),
        ("294k", "0805"): ("RC0805FR-07294KL", FP_R08),
        ("1M0", "1206"): ("RC1206FR-071ML", FP_R12),
    }
    return table[(val, pkg)]


def cap_mpn(val: str) -> tuple:
    table = {
        "12pF 50V": ("GRM1555C1H120JA01D", FP_C04, MFR_MURATA, "12 pF 50 V C0G Crystal Load Cap"),
        "22pF 50V": ("GRM1555C1H220JA01D", FP_C04, MFR_MURATA, "22 pF 50 V C0G Feedforward Cap"),
        "33pF 50V": ("GRM1555C1H330JA01D", FP_C04, MFR_MURATA, "33 pF 50 V C0G FM Match Cap"),
        "330pF 100V": ("GRM1885C2A331JA01D", FP_C06, MFR_MURATA, "330 pF 100 V C0G Class-D Snubber Cap"),
        "1nF 100V": ("GCM1885C2A102JA16D", FP_C06, MFR_MURATA, "1 nF 100 V C0G AEC-Q200 RF DC-Block Cap"),
        "2.2nF 50V": ("GRM1885C1H222JA01D", FP_C06, MFR_MURATA, "2.2 nF 50 V C0G Audio RC Filter Cap"),
        "4.7nF 50V": ("GCM188R71H472KA37D", FP_C06, MFR_MURATA, "4.7 nF 50 V X7R Soft-Start / Split Term Cap"),
        "10nF 50V": ("GRM1885C1H103JA01D", FP_C06, MFR_MURATA, "10 nF 50 V C0G Filter / Debounce Cap"),
        "10nF 2kV": ("C1206C103KGRAC7800", FP_C1206, MFR_KEMET, "10 nF 2 kV X7R Shield-to-Chassis Isolation Cap"),
        "100nF 16V 0402": ("GRM155R71C104KA88D", FP_C04, MFR_MURATA, "100 nF 16 V X7R 0402 Logic Decoupling Cap"),
        "100nF 16V 0603": ("GRM188R71C104KA01D", FP_C06, MFR_MURATA, "100 nF 16 V X7R 0603 Decoupling Cap"),
        "100nF 100V 0603": ("GCM188R72A104KA64D", FP_C06, MFR_MURATA, "100 nF 100 V X7R Automotive Bypass Cap"),
        "220nF 16V 0402": ("GRM155R71C224KA12D", FP_C04, MFR_MURATA, "220 nF 16 V X7R SoC Array Cap"),
        "220nF 50V 0603": ("GCM188R71H224KA64D", FP_C06, MFR_MURATA, "220 nF 50 V X7R TAS6584 Bootstrap Cap"),
        "220nF 100V 0805": ("GCM21BR72A224KA37L", FP_C08, MFR_MURATA, "220 nF 100 V X7R SLOA337 LC Stage-2 Cap"),
        "1uF 10V 0402": ("GRM155R61A105KE15D", FP_C04, MFR_MURATA, "1 uF 10 V X5R 0402 LDO Decoupling Cap"),
        "1uF 16V 0603": ("GRM188R71C105KA12D", FP_C06, MFR_MURATA, "1 uF 16 V X7R Bypass Cap"),
        "1uF 50V 0805": ("GCM21BR71H105KA03L", FP_C08, MFR_MURATA, "1 uF 50 V X7R Automotive Input Cap"),
        "1uF 100V 1206": ("GCJ31CR72A105KA01L", FP_C1206, MFR_MURATA, "1 uF 100 V X7S Soft-Term SLOA337 LC Stage-1 Cap"),
        "2.2uF 10V 0402": ("GRM155R61A225KE95D", FP_C04, MFR_MURATA, "2.2 uF 10 V X5R 0402 Bulk Cap"),
        "2.2uF 25V 0603": ("GRM188R61E225KA12D", FP_C06, MFR_MURATA, "2.2 uF 25 V X5R Charge-Pump / GVDD Cap"),
        "2.2uF 50V 1206": ("GCM31CR71H225KA55L", FP_C1206, MFR_MURATA, "2.2 uF 50 V X7R TAS6584 PVDD High-Freq Cap"),
        "4.7uF 16V 0603": ("GRM188R61C475KAAJD", FP_C06, MFR_MURATA, "4.7 uF 16 V X5R Bulk Cap"),
        "10uF 25V 0805": ("GRM21BR61E106KA73L", FP_C08, MFR_MURATA, "10 uF 25 V X5R Rail Filter Cap"),
        "10uF 50V 1210": ("C3225X7R1H106M250AC", FP_C1210, "TDK", "10 uF 50 V X7R Buck Input Cap"),
        "22uF 10V 0603": ("GRM188R61A226ME15D", FP_C06, MFR_MURATA, "22 uF 10 V X5R 0603 Core/Buck Cap"),
        "47uF 16V 1210": ("GRM32ER61C476KE15L", FP_C1210, MFR_MURATA, "47 uF 16 V X5R 5V_SYS Output Bulk Cap"),
        "470uF 50V ELEC": ("EEU-FR1H471", FP_CPOL, "Panasonic", "470 uF 50 V Low-ESR Radial Electrolytic Holdup Cap"),
    }
    return table[val]


class Counter:
    def __init__(self):
        self.counts: Dict[str, int] = {}

    def nxt(self, prefix: str) -> str:
        n = self.counts.get(prefix, 0) + 1
        self.counts[prefix] = n
        return f"{prefix}{n}"


def add_res(c: SchCanvas, cnt: Counter, val_key: str, pkg: str, x: float, y: float,
            n1: str, n2: str, desc: str = "1% Thick-Film Resistor", dnp: bool = False,
            rot: int = 0, ref: str = None) -> str:
    mpn, fp = res_mpn(val_key, pkg)
    r = ref or cnt.nxt("R")
    c.place_shunt("R", r, val_key, x, y, n1, n2, fp, mpn, MFR_YAGEO, desc, dnp=dnp, rot=rot)
    return r


def add_cap(c: SchCanvas, cnt: Counter, val_key: str, disp: str, x: float, y: float,
            n1: str, n2: str, dnp: bool = False, rot: int = 0, sym: str = "C", ref: str = None) -> str:
    mpn, fp, mfg, desc = cap_mpn(val_key)
    r = ref or cnt.nxt("C")
    c.place_shunt(sym, r, disp, x, y, n1, n2, fp, mpn, mfg, desc, dnp=dnp, rot=rot)
    return r


def build_schematics():
    lib = build_symbol_library(RT1176_SRC_SYM)
    cnt = Counter()

    root_uuid = det_uuid("root")
    s_uuids = {i: det_uuid(f"sheet_{i}") for i in range(1, 7)}
    inst_uuids = {i: det_uuid(f"sheet_inst_{i}") for i in range(1, 7)}

    # =========================================================================
    # SHEET 1: ROOT ARCHITECTURE & STAR GROUND / CHASSIS ISOLATION
    # =========================================================================
    s0 = SchCanvas("marine_stereo_v1.kicad_sch", "Open Marine Stereo V1 - System Architecture & Grounding",
                   root_uuid, "/", 1, paper="A3", lib=lib)
    s0.add_text("OPEN MARINE STEREO V1 — HIERARCHICAL SYSTEM ARCHITECTURE (REV A)", 20, 18, 2.5)
    s0.add_text("MCU: MIMXRT1176CVM8A | AMP: TAS6584-Q1 4x50W | CAN: ISO1042 NMEA 2000 | ZERO SDRAM | QSPI XIP", 20, 24, 1.4, False)

    sheets_meta = [
        (1, "01 Power & Surge Protection", "01_Power_Protection.kicad_sch", 25, 36, 110, 62,
         "J1 [J_PWR_INT] | CMC1 + 5.0SMDJ36A | U6 LM74800 + Q1/Q2 | U7 TLV840 /HW_MUTE | U8..U11 Power Rails"),
        (2, "02 MCU, Memory & Debug", "02_MCU_Memory_Debug.kicad_sch", 150, 36, 110, 62,
         "U1 MIMXRT1176CVM8A (289 balls) | U2 IS25LP128F QSPI NOR | U3 FM24CL16B FRAM | J6..J9 SWD/USB-C"),
        (3, "03 NMEA 2000 Isolated CAN", "03_NMEA2000_Isolated_CAN.kicad_sch", 275, 36, 110, 62,
         "Galvanically Isolated Island (>2.5 mm moat) | U5 TPS7A1650 | U4 ISO1042 | L20 ACT45B | J4 [J_N2K]"),
        (4, "04 Class-D Amp & Pre-Out DAC", "04_ClassD_Amp_PreOut.kicad_sch", 25, 116, 110, 62,
         "U12 TAS6584QPHDRQ1 4x50W + SLOA337 4th-Order LC (L3..L18) | J2 [J_SPK_INT] | U13 PCM5102A Pre-Out"),
        (5, "05 FM Tuner, BT & Aux-In ADC", "05_Radio_BT_AuxIn.kicad_sch", 150, 116, 110, 62,
         "J5 [J_FM] + U15 TEF6686 (9.216MHz Y3) | MOD1 BM83SM1 | J3 [J_AUX_INT] + U17 OPA1678 + U14 PCM1862"),
        (6, "06 DNP Ethernet, V2 DSI & UI", "06_Ethernet_DSI_UI.kicad_sch", 275, 116, 110, 62,
         "U16 DP83825I + J13 [J_ETH] (V1 DNP) | Populated BT_CFG08..11 PDs | J10 [J_DSI], J11 [J_DSI_PWR], J12 [J_UI]"),
    ]
    for idx, sname, sfile, sx, sy, sw, sh, desc in sheets_meta:
        s0.add_sheet_box(sname, sfile, inst_uuids[idx], idx + 1, sx, sy, sw, sh)
        s0.add_text(desc[:58], sx + 2, sy + 14, 1.15, False)
        if len(desc) > 58:
            s0.add_text(desc[58:116], sx + 2, sy + 19, 1.15, False)

    s0.add_box(25, 195, 385, 275)
    s0.add_text("GROUND DOMAIN ARCHITECTURE & CHASSIS MOUNTING HOLES (HAMMOND 1550Z120FBK)", 28, 202, 1.6)
    s0.add_text("Star-Tie PGND<->GND & AGND<->GND via 0R 0805 bridges; CHASSIS_GND via 10nF 2kV || 1M; GND_ISO STRICTLY FLOATING", 28, 207, 1.2, False)

    add_res(s0, cnt, "0R", "0805", 60, 232, "PGND", "GND", "Star Ground Tie PGND to Digital GND (Single Point)")
    add_res(s0, cnt, "0R", "0805", 105, 232, "AGND", "GND", "Star Ground Tie AGND to Digital GND (Single Point)")
    add_cap(s0, cnt, "10nF 2kV", "10nF 2kV", 155, 232, "GND", "CHASSIS_GND")
    add_res(s0, cnt, "1M0", "1206", 175, 232, "GND", "CHASSIS_GND", "Chassis ESD Static Bleed Resistor")

    for i, mx in enumerate([230, 265, 300, 335], 1):
        mh = s0.place_sym("MountingHole", f"H{i}", f"M3_MOUNT_{i}", mx, 232, rot=0)
        s0.connect(mh, "1", "CHASSIS_GND", stub=2.54)

    # =========================================================================
    # SHEET 2 (Page 2): 01_Power_Protection
    # =========================================================================
    s1 = SchCanvas("01_Power_Protection.kicad_sch", "01 - Marine Power Input, Surge Protection, /HW_MUTE & Rails",
                   s_uuids[1], f"/{root_uuid}", 2, paper="A3", lib=lib)
    s1.add_text("01 - MARINE 7-36V INPUT (J1), IDEAL DIODE + 37.4V OVP (U6), /HW_MUTE (U7) & RAILS (U8..U11)", 15, 14, 1.7)

    j1 = s1.place_sym("CONN_4P", "J1", "J_PWR_INT_MegaFit4p", 30, 50, rot=0)
    s1.connect(j1, "1", "VIN_RAW")
    s1.connect(j1, "2", "PGND")
    s1.connect(j1, "3", "12V_REM_OUT")
    s1.connect(j1, "4", "12V_ANT_PWR")

    add_cap(s1, cnt, "100nF 100V 0603", "100nF 100V", 52, 52, "VIN_RAW", "PGND")
    d1 = s1.place_sym("D_TVS", "D1", "5.0SMDJ36A", 65, 52, rot=0,
                      footprint="Diode_SMD:D_DO-214AB", manufacturer="Littelfuse",
                      mpn="5.0SMDJ36A", description="5000 W 36 V Automotive Load-Dump TVS Diode (D_TVS_MAIN)")
    s1.connect(d1, "1", "VIN_RAW", stub=2.54)
    s1.connect(d1, "2", "PGND", stub=2.54)

    cmc1 = s1.place_sym("CMC_PWR", "CMC1", "7448261004", 92, 50, rot=0)
    s1.connect(cmc1, "1", "VIN_RAW")
    s1.connect(cmc1, "4", "PGND")
    s1.connect(cmc1, "2", "VIN_FILT")
    s1.connect(cmc1, "3", "PGND")

    add_cap(s1, cnt, "10uF 50V 1210", "10uF 50V", 118, 52, "VIN_FILT", "PGND")
    add_cap(s1, cnt, "100nF 100V 0603", "100nF 100V", 132, 52, "VIN_FILT", "PGND")

    q1 = s1.place_sym("Q_NMOS_LFPAK", "Q1", "BUK7Y7R6-100E", 160, 42, rot=0)
    for sp in ("1", "2", "3"):
        s1.connect(q1, sp, "VIN_FILT")
    s1.connect(q1, "4", "LM_DGATE")
    s1.connect(q1, "5", "LM_VMID")

    q2 = s1.place_sym("Q_NMOS_LFPAK", "Q2", "BUK7Y7R6-100E", 205, 42, rot=0)
    for sp in ("1", "2", "3"):
        s1.connect(q2, sp, "PVDD")
    s1.connect(q2, "4", "LM_HGATE")
    s1.connect(q2, "5", "LM_VMID")

    u6 = s1.place_sym("LM74800QDRRRQ1", "U6", "LM74800QDRRRQ1", 180, 95, rot=0)
    s1.connect(u6, "2", "VIN_FILT")
    s1.connect(u6, "3", "VIN_FILT")
    s1.connect(u6, "4", "LM_SW")
    s1.connect(u6, "5", "LM_OVP")
    s1.connect(u6, "6", "LM_UVLO")
    s1.connect(u6, "11", "LM_CAP")
    s1.connect(u6, "1", "LM_DGATE")
    s1.connect(u6, "10", "LM_VMID")
    s1.connect(u6, "12", "LM_VMID")
    s1.connect(u6, "8", "LM_HGATE")
    s1.connect(u6, "9", "PVDD")
    s1.connect(u6, "7", "PGND")
    s1.connect(u6, "13", "NC")

    add_cap(s1, cnt, "100nF 100V 0603", "100nF 100V", 225, 92, "LM_CAP", "LM_VMID")
    add_cap(s1, cnt, "100nF 100V 0603", "100nF 100V", 240, 92, "LM_VMID", "PGND")
    add_res(s1, cnt, "294k", "0805", 130, 88, "LM_SW", "LM_OVP", "OVP Ladder Top (37.4V Rising Trip)")
    add_res(s1, cnt, "10k", "0603", 130, 106, "LM_OVP", "PGND", "OVP Ladder Bottom")
    add_res(s1, cnt, "100k", "0603", 145, 88, "VIN_FILT", "LM_UVLO", "UVLO Ladder Top (6.8V Rise / 6.25V Fall)")
    add_res(s1, cnt, "22k1", "0603", 145, 106, "LM_UVLO", "PGND", "UVLO Ladder Bottom")

    # U7: TLV840MADL30DBVRQ1 Upstream Hard-Breaker /HW_MUTE Detector
    s1.add_box(18, 130, 174, 200)
    s1.add_text("ZERO-POP /HW_MUTE BREAKER SUPERVISOR (6.22V TRIP)", 22, 136, 1.3)
    d2 = s1.place_sym("D_SCHOTTKY", "D2", "BAT54HT1G", 35, 152, rot=90,
                      footprint="Diode_SMD:D_SOD-323", manufacturer="onsemi",
                      mpn="BAT54HT1G", description="30 V 200 mA Schottky Reverse Block for /HW_MUTE (D_PF_REV)")
    s1.connect(d2, "1", "VIN_RAW", stub=2.54)
    s1.connect(d2, "2", "PF_REV_NODE", stub=2.54)
    add_res(s1, cnt, "100k", "0603", 55, 152, "PF_REV_NODE", "PF_VDD", "Power-Fail Divider Top", rot=90)
    add_res(s1, cnt, "100k", "0603", 68, 174, "PF_VDD", "PGND", "Power-Fail Divider Bottom")
    d3 = s1.place_sym("D_ZENER", "D3", "MMSZ5231B-7-F", 80, 174, rot=180,
                      footprint="Diode_SMD:D_SOD-123", manufacturer="onsemi",
                      mpn="MMSZ5231B-7-F", description="5.1 V 500 mW Zener Clamp Protecting TLV840 VDD (D_PF_CLAMP)")
    s1.connect(d3, "1", "PGND", stub=2.54)
    s1.connect(d3, "2", "PF_VDD", stub=2.54)
    add_cap(s1, cnt, "10nF 50V", "10nF 50V", 92, 174, "PF_VDD", "PGND")

    u7 = s1.place_sym("TLV840MADL30DBVRQ1", "U7", "TLV840MADL30DBVRQ1", 108, 154, rot=0)
    s1.connect(u7, "2", "PF_VDD")
    s1.connect(u7, "4", "PF_MR")
    s1.connect(u7, "5", "NC")
    s1.connect(u7, "1", "/HW_MUTE")
    s1.connect(u7, "3", "PGND")
    add_res(s1, cnt, "10k", "0603", 80, 152, "PF_VDD", "PF_MR", "TLV840 /MR Pull-Up")
    add_res(s1, cnt, "47k", "0603", 122, 184, "/HW_MUTE", "GND", "Default Mute Pull-Down at /HW_MUTE")
    add_res(s1, cnt, "4k7", "0603", 156, 154, "MCU_UNMUTE", "/HW_MUTE", "MCU Unmute Drive Limiting Resistor", rot=90)

    # VBAT_MON Divider
    add_res(s1, cnt, "240k", "0805", 260, 48, "PVDD", "ADC_VBAT_MON", "VBAT Monitor Divider Top (0-43.2V)")
    add_res(s1, cnt, "10k", "0603", 260, 68, "ADC_VBAT_MON", "GND", "VBAT Monitor Divider Bottom")
    add_cap(s1, cnt, "10nF 50V", "10nF 50V", 275, 68, "ADC_VBAT_MON", "GND")

    # U8: LM61460AASQRJRRQ1 (PVDD -> 5V_SYS)
    u8 = s1.place_sym("LM61460AASQRJRRQ1", "U8", "LM61460AASQRJRRQ1", 315, 72, rot=0)
    for pn, nn in [("8", "PVDD"), ("12", "PVDD"), ("7", "U8_EN"), ("6", "U8_RT"), ("2", "U8_VCC"),
                   ("14", "U8_CBOOT"), ("13", "U8_RBOOT"), ("10", "U8_SW"), ("1", "5V_SYS"),
                   ("4", "U8_FB"), ("5", "5V_PG"), ("3", "GND"), ("9", "PGND"), ("11", "PGND")]:
        s1.connect(u8, pn, nn)

    add_cap(s1, cnt, "10uF 50V 1210", "10uF 50V", 285, 92, "PVDD", "PGND")
    add_cap(s1, cnt, "10uF 50V 1210", "10uF 50V", 297, 92, "PVDD", "PGND")
    add_cap(s1, cnt, "100nF 100V 0603", "100nF 100V", 309, 92, "PVDD", "PGND")
    add_res(s1, cnt, "100k", "0603", 282, 112, "PVDD", "U8_EN", "LM61460 EN Pull-Up")
    add_res(s1, cnt, "33k2", "0603", 295, 112, "U8_RT", "GND", "LM61460 405 kHz RT Resistor")
    add_cap(s1, cnt, "1uF 16V 0603", "1uF 16V", 308, 112, "U8_VCC", "GND")
    add_res(s1, cnt, "0R", "0603", 350, 56, "U8_RBOOT", "U8_CBOOT", "RBOOT 0R Bridge", rot=90)
    add_cap(s1, cnt, "100nF 16V 0603", "100nF 16V", 365, 56, "U8_CBOOT", "U8_SW", rot=90)
    l1 = s1.place_sym("L", "L1", "4.7uH 6.5A", 365, 76, rot=90,
                      footprint="Inductor_SMD:L_Coilcraft_XAL6060", manufacturer="Coilcraft",
                      mpn="XAL6060-472MEB", description="4.7 uH 6.5 A Shielded Power Inductor (L_5V / 5V_SYS)")
    s1.connect(l1, "1", "U8_SW", stub=2.54)
    s1.connect(l1, "2", "5V_SYS", stub=2.54)
    add_cap(s1, cnt, "47uF 16V 1210", "47uF 16V", 385, 92, "5V_SYS", "PGND")
    add_cap(s1, cnt, "47uF 16V 1210", "47uF 16V", 397, 92, "5V_SYS", "PGND")
    add_cap(s1, cnt, "100nF 16V 0603", "100nF 16V", 408, 92, "5V_SYS", "PGND")
    add_res(s1, cnt, "100k", "0603", 355, 112, "5V_SYS", "U8_FB", "5V_SYS Feedback Top")
    add_res(s1, cnt, "1k0", "0603", 367, 112, "5V_SYS", "U8_CFF_N", "Feedforward Series R")
    add_cap(s1, cnt, "22pF 50V", "22pF 50V", 379, 112, "U8_CFF_N", "U8_FB")
    add_res(s1, cnt, "24k9", "0603", 355, 130, "U8_FB", "GND", "5V_SYS Feedback Bottom (5.016V)")
    add_res(s1, cnt, "10k", "0603", 392, 112, "5V_SYS", "5V_PG", "5V_PG Open-Drain Pull-Up")

    # U9: TPS62903QRYTRQ1 (5V_SYS -> 3V3_DIG)
    u9 = s1.place_sym("TPS62903QRYTRQ1", "U9", "TPS62903QRYTRQ1", 178, 178, rot=0)
    for pn, nn in [("6", "5V_SYS"), ("5", "5V_PG"), ("7", "U9_MODE"), ("8", "U9_SS"),
                   ("2", "U9_SW"), ("3", "3V3_DIG"), ("9", "U9_FB"), ("1", "3V3_DIG_PG"), ("4", "GND")]:
        s1.connect(u9, pn, nn)
    add_cap(s1, cnt, "10uF 25V 0805", "10uF 25V", 145, 198, "5V_SYS", "GND")
    add_cap(s1, cnt, "100nF 16V 0603", "100nF 16V", 157, 198, "5V_SYS", "GND")
    add_res(s1, cnt, "11k0", "0603", 145, 218, "U9_MODE", "GND", "TPS62903 1.0 MHz Ext-FB Auto-PFM Strap")
    add_cap(s1, cnt, "4.7nF 50V", "4.7nF 50V", 157, 218, "U9_SS", "GND")
    l2 = s1.place_sym("L", "L2", "1.5uH 5.5A", 215, 170, rot=90,
                      footprint="Inductor_SMD:L_1008_2520Metric", manufacturer=MFR_MURATA,
                      mpn="DFE252012F-1R5M=P2", description="1.5 uH 5.5 A Power Inductor (L_3V3 / 3V3_DIG)")
    s1.connect(l2, "1", "U9_SW", stub=2.54)
    s1.connect(l2, "2", "3V3_DIG", stub=2.54)
    add_cap(s1, cnt, "22uF 10V 0603", "22uF 10V", 215, 198, "3V3_DIG", "GND")
    add_cap(s1, cnt, "22uF 10V 0603", "22uF 10V", 227, 198, "3V3_DIG", "GND")
    add_cap(s1, cnt, "100nF 16V 0603", "100nF 16V", 239, 198, "3V3_DIG", "GND")
    add_res(s1, cnt, "45k3", "0603", 215, 218, "3V3_DIG", "U9_FB", "3V3_DIG Feedback Top")
    add_res(s1, cnt, "10k", "0603", 227, 218, "U9_FB", "GND", "3V3_DIG Feedback Bottom (3.318V)")
    add_res(s1, cnt, "10k", "0603", 239, 218, "3V3_DIG", "3V3_DIG_PG", "3V3_DIG Power-Good Pull-Up")

    # U10: TPS7A2033PDQNR (5V_SYS -> 3V3_AVDD) + 5V_AVDD RC filter
    u10 = s1.place_sym("TPS7A2033PDQNR", "U10", "TPS7A2033PDQNR", 62, 238, rot=0)
    fb1 = s1.place_sym("FB", "FB1", "120R", 35, 236, rot=90,
                       footprint="Inductor_SMD:L_0603_1608Metric", manufacturer=MFR_MURATA,
                       mpn="BLM18PG121SN1D", description="120 Ohm @ 100MHz Analog Supply Ferrite Bead (FB_AVDD)")
    s1.connect(fb1, "1", "5V_SYS", stub=2.54)
    s1.connect(fb1, "2", "U10_VIN", stub=2.54)
    for pn, nn in [("4", "U10_VIN"), ("3", "5V_PG"), ("1", "3V3_AVDD"), ("2", "AGND"), ("5", "AGND")]:
        s1.connect(u10, pn, nn)
    add_cap(s1, cnt, "10uF 25V 0805", "10uF 25V", 35, 258, "U10_VIN", "AGND")
    add_cap(s1, cnt, "10uF 25V 0805", "10uF 25V", 92, 258, "3V3_AVDD", "AGND")
    add_cap(s1, cnt, "100nF 16V 0603", "100nF 16V", 104, 258, "3V3_AVDD", "AGND")
    add_res(s1, cnt, "10R", "0603", 125, 238, "5V_SYS", "5V_AVDD", "Filtered 5V_AVDD Supply for OPA1678", rot=90)
    add_cap(s1, cnt, "10uF 25V 0805", "10uF 25V", 142, 258, "5V_AVDD", "AGND")
    add_cap(s1, cnt, "100nF 16V 0603", "100nF 16V", 154, 258, "5V_AVDD", "AGND")

    # U11: TPS7B7702QPWPRQ1 (Dual 12V Protected LDO)
    u11 = s1.place_sym("TPS7B7702QPWPRQ1", "U11", "TPS7B7702QPWPRQ1", 315, 172, rot=0)
    for pn, nn in [
        ("1", "PVDD"), ("4", "U11_VCC"), ("2", "REM_OUT_EN"), ("3", "ANT_PWR_EN"),
        ("10", "U11_LIM1"), ("11", "U11_LIM2"), ("7", "GND"), ("8", "GND"),
        ("16", "12V_REM_OUT"), ("15", "U11_FB1"), ("14", "12V_ANT_PWR"), ("13", "U11_FB2"),
        ("5", "GND"), ("6", "U11_SENSE2"), ("9", "REM_FAULT_N"), ("12", "GND"), ("17", "GND"),
    ]:
        s1.connect(u11, pn, nn)

    add_cap(s1, cnt, "10uF 50V 1210", "10uF 50V", 272, 210, "PVDD", "GND")
    add_cap(s1, cnt, "100nF 100V 0603", "100nF 100V", 284, 210, "PVDD", "GND")
    add_cap(s1, cnt, "1uF 16V 0603", "1uF 16V", 296, 210, "U11_VCC", "GND")
    add_res(s1, cnt, "10k", "0603", 272, 230, "REM_OUT_EN", "GND", "Boot Pull-Down on REM_OUT_EN")
    add_res(s1, cnt, "10k", "0603", 284, 230, "ANT_PWR_EN", "GND", "Boot Pull-Down on ANT_PWR_EN")
    add_res(s1, cnt, "887R", "0603", 296, 230, "U11_LIM1", "GND", "Ch1 Current Limit = 295 mA")
    add_res(s1, cnt, "887R", "0603", 308, 230, "U11_LIM2", "GND", "Ch2 Current Limit = 295 mA")
    add_res(s1, cnt, "88k7", "0603", 355, 204, "12V_REM_OUT", "U11_FB1", "Ch1 12.0V Feedback Top")
    add_res(s1, cnt, "10k2", "0603", 355, 224, "U11_FB1", "GND", "Ch1 12.0V Feedback Bottom")
    add_res(s1, cnt, "88k7", "0603", 367, 204, "12V_ANT_PWR", "U11_FB2", "Ch2 12.0V Feedback Top")
    add_res(s1, cnt, "10k2", "0603", 367, 224, "U11_FB2", "GND", "Ch2 12.0V Feedback Bottom")
    add_cap(s1, cnt, "10uF 25V 0805", "10uF 25V", 380, 204, "12V_REM_OUT", "GND")
    add_cap(s1, cnt, "10uF 25V 0805", "10uF 25V", 392, 204, "12V_ANT_PWR", "GND")
    for ref_t, rail, tx in [("D4", "12V_REM_OUT", 380), ("D5", "12V_ANT_PWR", 392)]:
        tv = s1.place_sym("D_TVS", ref_t, "SMBJ18A", tx, 224, rot=0,
                          footprint="Diode_SMD:D_SMB", manufacturer="Littelfuse",
                          mpn="SMBJ18A", description="18 V 600 W Output Protection TVS")
        s1.connect(tv, "1", rail, stub=2.54)
        s1.connect(tv, "2", "GND", stub=2.54)

    add_cap(s1, cnt, "1uF 16V 0603", "1uF 16V", 225, 264, "U11_SENSE2", "GND")
    add_res(s1, cnt, "750R", "0603", 240, 260, "U11_SENSE2", "ADC_ANT_ISENSE", "SENSE2 2:1 Divider Top (0-1.65V Safe)", rot=90)
    add_res(s1, cnt, "750R", "0603", 256, 264, "ADC_ANT_ISENSE", "GND", "SENSE2 2:1 Divider Bottom")
    add_cap(s1, cnt, "100nF 16V 0603", "100nF 16V", 270, 264, "ADC_ANT_ISENSE", "GND")
    add_res(s1, cnt, "10k", "0603", 284, 264, "3V3_DIG", "REM_FAULT_N", "TPS7B7702 /ERR Open-Drain Pull-Up")

    # =========================================================================
    # SHEET 3 (Page 3): 02_MCU_Memory_Debug (A2 Paper: 594 x 420 mm)
    # =========================================================================
    s2 = SchCanvas("02_MCU_Memory_Debug.kicad_sch", "02 - MIMXRT1176CVM8A (289 Balls), QSPI NOR, FRAM & Debug",
                   s_uuids[2], f"/{root_uuid}", 3, paper="A2", lib=lib)
    s2.add_text("02 - MIMXRT1176CVM8A (MAPBGA-289), U2 IS25LP128F QSPI NOR, U3 FM24CL16B FRAM, J6 SWD, J7 UART, J8 USB-C, J9 SDP", 15, 14, 1.9)

    unit_coords = {
        1: (70, 82), 2: (70, 172),
        3: (190, 48), 4: (190, 102), 5: (190, 158), 6: (190, 214),
        7: (325, 52), 8: (325, 114), 9: (325, 172), 10: (325, 228),
        11: (465, 56), 12: (465, 118),
    }
    u1_units = {uid: s2.place_sym("MIMXRT1176CVM8A", "U1", "MIMXRT1176CVM8A", ux, uy, rot=0, unit=uid)
                for uid, (ux, uy) in unit_coords.items()}

    pwr_map = {
        "M5": "3V3_DIG", "N5": "3V3_DIG", "L5": "3V3_DIG", "R12": "3V3_DIG", "U12": "3V3_DIG",
        "D12": "3V3_DIG", "E7": "3V3_DIG", "F6": "3V3_DIG", "F7": "3V3_DIG", "G6": "3V3_DIG",
        "H6": "3V3_DIG", "J6": "3V3_DIG", "M12": "3V3_DIG", "P7": "3V3_DIG", "D14": "3V3_DIG",
        "G13": "3V3_DIG", "G12": "3V3_DIG",
        "T3": "DCDC_SW_P", "U3": "DCDC_SW_P", "T4": "DCDC_SW_N", "U4": "DCDC_SW_N",
        "M7": "1V8_ANA", "M8": "1V8_ANA", "M6": "1V8_ANA", "M11": "1V8_ANA",
        "K8": "VDD_SOC_CAP", "K9": "VDD_SOC_CAP", "L8": "VDD_SOC_CAP", "L7": "VDD_SOC_CAP",
        "H8": "VDD_SOC_CAP", "H9": "VDD_SOC_CAP", "H10": "VDD_SOC_CAP",
        "J8": "VDD_SOC_CAP", "J9": "VDD_SOC_CAP", "J10": "VDD_SOC_CAP", "K10": "VDD_SOC_CAP",
        "P12": "VDD_LPSR_ANA_CAP", "P11": "VDD_LPSR_DIG_CAP",
        "U14": "1V8_SNVS_CAP", "U11": "1V8_SNVS_CAP", "T14": "VDD_SNVS_DIG_CAP",
        "N11": "1V0_LDO_CAP", "F10": "1V0_LDO_CAP",
        "K15": "1V8_ADC_FILT", "J13": "3V3_ADC_FILT", "F9": "1V8_MIPI_FILT", "H12": "1V8_USB_FILT",
    }
    for ball, net in pwr_map.items():
        s2.connect(u1_units[1], ball, net, stub=2.54)
    for p in lib["MIMXRT1176CVM8A"].get_unit_pins(2):
        s2.connect(u1_units[2], p.number, "GND", stub=2.54)
    for u_idx in (3, 4):
        for p in lib["MIMXRT1176CVM8A"].get_unit_pins(u_idx):
            s2.connect(u1_units[u_idx], p.number, "NC")

    u5_map = {
        "K2": "AUD_I2C2_SCL", "K4": "AUD_I2C2_SDA",
        "K3": "TP_GPIO0", "R1": "TP_GPIO1", "M1": "TP_GPIO2", "M4": "TP_GPIO3",
        "N1": "BT_I2S_LRCK_RT", "T1": "BT_I2S_BCLK_RT", "M3": "BT_I2S_DOUT_RT",
        "P1": "PREOUT_I2S_DIN_RT", "N2": "PREOUT_I2S_BCK_RT", "R2": "PREOUT_I2S_LRCK_RT",
        "L4": "FM_I2S_WS_RT", "M2": "FM_I2S_BCK_RT", "K5": "FM_I2S_SD_RT",
    }
    for p in lib["MIMXRT1176CVM8A"].get_unit_pins(5):
        s2.connect(u1_units[5], p.number, u5_map.get(p.number, "NC"), stub=2.54)

    u6_map = {
        "E14": "QSPI_DQS", "F17": "QSPI_CS_N", "G14": "QSPI_CLK_RT",
        "F15": "QSPI_IO0", "H15": "QSPI_IO1", "H14": "QSPI_IO2", "F16": "QSPI_IO3",
    }
    for p in lib["MIMXRT1176CVM8A"].get_unit_pins(6):
        s2.connect(u1_units[6], p.number, u6_map.get(p.number, "NC"), stub=2.54)

    u7_map = {
        "E13": "UI_ENC_A", "D13": "UI_ENC_B",
        "D11": "DSI_I2C3_SCL", "E11": "DSI_I2C3_SDA", "E10": "DSI_DISP_EN", "C11": "DSI_TOUCH_INT_N",
        "D10": "BT_CFG00", "E12": "BT_CFG01", "A15": "BT_CFG02", "C13": "BT_CFG03", "B14": "BT_CFG04", "A14": "BT_CFG05",
        "E8": "TAS_SDOUT_DNP", "F8": "BT_CFG07",
        "E9": "ETH_RMII_TXD0", "D7": "ETH_RMII_TXD1", "C7": "ETH_RMII_TX_EN", "C9": "ETH_RMII_REF_CLK_RT",
        "C6": "ETH_RMII_RXD0", "D6": "ETH_RMII_RXD1", "B5": "ETH_RMII_CRS_DV", "D8": "ETH_RMII_RX_ER",
        "D9": "BT_UART2_TX", "A6": "BT_UART2_RX", "B6": "BT_UART2_CTS_N", "A5": "BT_UART2_RTS_N",
        "A7": "ETH_PHY_RST_N", "A4": "ETH_PHY_INT_N",
    }
    for p in lib["MIMXRT1176CVM8A"].get_unit_pins(7):
        s2.connect(u1_units[7], p.number, u7_map[p.number], stub=2.54)

    u8_map = {
        "A9": "DSI_CLK_N", "B9": "DSI_CLK_P", "A8": "DSI_D0_N", "B8": "DSI_D0_P", "A10": "DSI_D1_N", "B10": "DSI_D1_P",
        "E16": "USB1_DN", "E17": "USB1_DP", "D17": "USB1_VBUS", "D16": "GND",
    }
    for p in lib["MIMXRT1176CVM8A"].get_unit_pins(8):
        s2.connect(u1_units[8], p.number, u8_map.get(p.number, "NC"), stub=2.54)

    u910_map = {
        "N12": "/HW_MUTE", "R14": "MCU_UNMUTE", "R13": "AMP_PD_N", "P15": "REM_OUT_EN",
        "M13": "DSI_BL_PWM", "P13": "ANT_PWR_EN", "N13": "ADC_VBAT_MON", "T17": "ADC_ANT_ISENSE",
        "R15": "FRAM_I2C1_SCL", "R16": "FRAM_I2C1_SDA", "R17": "ADC_AMP_TEMP", "P16": "REM_FAULT_N",
        "P17": "UI_BTN_PWR_MUTE_N", "L12": "UI_BTN_SRC_N", "N14": "UI_BTN_ZONE_N", "M14": "UI_BTN_BACK_N",
        "N15": "AUD_MCLK_12M288_RT", "M16": "AMP_FAULT_N", "L16": "AMP_WARN_N",
        "K13": "ADC_I2S_DOUT_RT", "K14": "AMP_TDM_SDIN_RT", "K12": "AMP_ADC_BCLK_RT", "J12": "AMP_ADC_FSYNC_RT",
        "L13": "DBG_UART1_TX", "M15": "DBG_UART1_RX",
        "L14": "BT_RST_N", "N16": "BT_MFB", "L17": "BT_STATUS_IND", "M17": "FM_RST_N",
        "K17": "ADC_INT_N", "J17": "STATUS_LED",
        "K16": "ETH_MDC", "H17": "ETH_MDIO", "J16": "DSI_TOUCH_RST_N", "G17": "UI_ENC_SW_N",
    }
    for u_idx in (9, 10):
        for p in lib["MIMXRT1176CVM8A"].get_unit_pins(u_idx):
            s2.connect(u1_units[u_idx], p.number, u910_map.get(p.number, "NC"), stub=2.54)

    u11_map = {
        "N6": "N2K_CAN_TX", "R6": "N2K_CAN_RX", "P6": "BOOT_MODE0", "T7": "BOOT_MODE1",
        "R5": "JTAG_TRST_N", "T5": "SWD_SWO_RT", "U6": "JTAG_MOD", "T6": "SWD_CLK", "U7": "SWD_DIO",
    }
    for p in lib["MIMXRT1176CVM8A"].get_unit_pins(11):
        s2.connect(u1_units[11], p.number, u11_map.get(p.number, "NC"), stub=2.54)

    u12_map = {
        "G16": "1V8_ADC_FILT", "N4": "DCDC_MODE", "P3": "DCDC_PSWITCH",
        "U10": "TP_ONOFF", "T10": "MCU_POR_B", "T13": "RTC_32K_IN", "U13": "RTC_32K_OUT",
        "T11": "GND", "U16": "XTAL_24M_IN", "T16": "XTAL_24M_OUT",
    }
    for p in lib["MIMXRT1176CVM8A"].get_unit_pins(12):
        s2.connect(u1_units[12], p.number, u12_map.get(p.number, "NC"), stub=2.54)

    s2.add_box(18, 250, 462, 404)
    s2.add_box(462, 250, 575, 370)
    s2.add_text("SOC DECOUPLING, CRYSTALS, BOOT STRAPS, U2 QSPI FLASH, U3 FRAM, J6 SWD, J7 UART & J8 USB-C", 22, 257, 1.5)

    l3 = s2.place_sym("L", "L3", "4.7uH 2.6A", 35, 282, rot=90,
                      footprint="Inductor_SMD:L_Coilcraft_XFL4020", manufacturer="Coilcraft",
                      mpn="XFL4020-472MEB", description="4.7 uH 2.6 A Shielded DCDC Inductor (L_DCDC)")
    s2.connect(l3, "1", "DCDC_SW_P", stub=2.54)
    s2.connect(l3, "2", "DCDC_SW_N", stub=2.54)
    add_res(s2, cnt, "10k", "0402", 58, 282, "DCDC_MODE", "GND", "Autonomous PWM/PFM Config")
    add_res(s2, cnt, "100k", "0402", 72, 274, "3V3_DIG", "DCDC_PSWITCH", "DCDC Startup RC PU (tau=10ms)")
    add_cap(s2, cnt, "100nF 16V 0402", "100nF", 72, 292, "DCDC_PSWITCH", "GND")

    cx = 92
    for vkey, disp, rail in [
        ("22uF 10V 0603", "22uF", "VDD_SOC_CAP"), ("22uF 10V 0603", "22uF", "VDD_SOC_CAP"),
        ("22uF 10V 0603", "22uF", "VDD_SOC_CAP"), ("4.7uF 16V 0603", "4.7uF", "VDD_SOC_CAP"),
        ("220nF 16V 0402", "220nF", "VDD_SOC_CAP"), ("220nF 16V 0402", "220nF", "VDD_SOC_CAP"),
        ("100nF 16V 0402", "100nF", "VDD_SOC_CAP"), ("100nF 16V 0402", "100nF", "VDD_SOC_CAP"),
        ("22uF 10V 0603", "22uF", "1V8_ANA"), ("22uF 10V 0603", "22uF", "1V8_ANA"),
        ("4.7uF 16V 0603", "4.7uF", "1V8_ANA"), ("100nF 16V 0402", "100nF", "1V8_ANA"),
        ("1uF 10V 0402", "1uF", "1V8_SNVS_CAP"), ("1uF 10V 0402", "1uF", "VDD_SNVS_DIG_CAP"),
        ("1uF 10V 0402", "1uF", "VDD_LPSR_ANA_CAP"), ("1uF 10V 0402", "1uF", "VDD_LPSR_DIG_CAP"),
        ("1uF 10V 0402", "1uF", "1V0_LDO_CAP"), ("100nF 16V 0402", "100nF", "1V0_LDO_CAP"),
        ("4.7uF 16V 0603", "4.7uF", "3V3_DIG"), ("2.2uF 10V 0402", "2.2uF", "3V3_DIG"),
    ]:
        add_cap(s2, cnt, vkey, disp, cx, 282, rail, "GND")
        cx += 11
    for _ in range(8):
        add_cap(s2, cnt, "100nF 16V 0402", "100nF", cx, 282, "3V3_DIG", "GND")
        cx += 11

    for idx_f, (fb_ref, src, dst) in enumerate([
        ("FB2", "1V8_ANA", "1V8_ADC_FILT"),
        ("FB3", "3V3_AVDD", "3V3_ADC_FILT"),
        ("FB4", "1V8_ANA", "1V8_MIPI_FILT"),
        ("FB5", "1V8_ANA", "1V8_USB_FILT"),
    ]):
        fx = 35 + idx_f * 45
        fb = s2.place_sym("FB", fb_ref, "120R", fx, 318, rot=90,
                          footprint="Inductor_SMD:L_0603_1608Metric", manufacturer=MFR_MURATA,
                          mpn="BLM18PG121SN1D", description=f"120 Ohm @ 100MHz Filter Bead ({dst})")
        s2.connect(fb, "1", src, stub=2.54)
        s2.connect(fb, "2", dst, stub=2.54)
        add_cap(s2, cnt, "1uF 10V 0402", "1uF", fx + 14, 336, dst, "GND")
        add_cap(s2, cnt, "100nF 16V 0402", "100nF", fx + 24, 336, dst, "GND")

    y1 = s2.place_sym("XTAL4", "Y1", "24.000MHz", 235, 326, rot=0)
    for pn, nn in [("1", "XTAL_24M_IN"), ("3", "XTAL_24M_OUT"), ("2", "GND"), ("4", "GND")]:
        s2.connect(y1, pn, nn, stub=2.54)
    add_cap(s2, cnt, "12pF 50V", "12pF", 220, 350, "XTAL_24M_IN", "GND")
    add_cap(s2, cnt, "12pF 50V", "12pF", 232, 350, "XTAL_24M_OUT", "GND")
    add_res(s2, cnt, "1M0", "1206", 248, 350, "XTAL_24M_IN", "XTAL_24M_OUT", "DNP Crystal Feedback Bias", dnp=True)

    y2 = s2.place_sym("XTAL2", "Y2", "32.768kHz", 278, 326, rot=0)
    s2.connect(y2, "1", "RTC_32K_IN", stub=2.54)
    s2.connect(y2, "2", "RTC_32K_OUT", stub=2.54)
    add_cap(s2, cnt, "12pF 50V", "12pF", 272, 350, "RTC_32K_IN", "GND")
    add_cap(s2, cnt, "12pF 50V", "12pF", 284, 350, "RTC_32K_OUT", "GND")

    add_res(s2, cnt, "10k", "0603", 312, 326, "BOOT_MODE0", "GND", "BOOT_MODE0 Normal Internal Boot=0")
    add_res(s2, cnt, "10k", "0603", 324, 326, "3V3_DIG", "BOOT_MODE1", "BOOT_MODE1 Normal Internal Boot=1")
    j9 = s2.place_sym("CONN_4P_SDP", "J9", "J_SDP_Recovery_2x02", 348, 328, rot=0)
    for pn, nn in [("1", "BOOT_MODE0"), ("2", "SDP_3V3_BM0"), ("3", "BOOT_MODE1"), ("4", "SDP_GND_BM1")]:
        s2.connect(j9, pn, nn)
    add_res(s2, cnt, "1k0", "0603", 374, 326, "3V3_DIG", "SDP_3V3_BM0", "SDP Recovery Pull-Up")
    add_res(s2, cnt, "1k0", "0603", 386, 326, "SDP_GND_BM1", "GND", "SDP Recovery Pull-Down")
    add_res(s2, cnt, "4k7", "0603", 398, 326, "JTAG_MOD", "GND", "JTAG_MOD=0 SWD Debug Select Pull-Down")

    for i_bt, bt_net in enumerate(["BT_CFG00", "BT_CFG01", "BT_CFG02", "BT_CFG03", "BT_CFG04", "BT_CFG05", "TAS_SDOUT_DNP", "BT_CFG07"]):
        add_res(s2, cnt, "47k", "0402", 35 + i_bt * 12, 376, bt_net, "GND", f"BT_CFG0{i_bt} FlexSPI Boot Strap PD")

    for i_pu, i2c_net in enumerate(["FRAM_I2C1_SCL", "FRAM_I2C1_SDA", "AUD_I2C2_SCL", "AUD_I2C2_SDA", "DSI_I2C3_SCL", "DSI_I2C3_SDA"]):
        add_res(s2, cnt, "2k2", "0603", 142 + i_pu * 12, 376, "3V3_DIG", i2c_net, "I2C Bus Pull-Up")

    sai_pairs = [
        ("AUD_MCLK_12M288_RT", "AUD_MCLK_12M288"), ("AMP_ADC_BCLK_RT", "AMP_ADC_BCLK"),
        ("AMP_ADC_FSYNC_RT", "AMP_ADC_FSYNC"), ("AMP_TDM_SDIN_RT", "AMP_TDM_SDIN"),
        ("ADC_I2S_DOUT_RT", "ADC_I2S_DOUT"), ("BT_I2S_BCLK_RT", "BT_I2S_BCLK"),
        ("BT_I2S_LRCK_RT", "BT_I2S_LRCK"), ("BT_I2S_DOUT_RT", "BT_I2S_DOUT"),
        ("PREOUT_I2S_BCK_RT", "PREOUT_I2S_BCK"), ("PREOUT_I2S_LRCK_RT", "PREOUT_I2S_LRCK"),
        ("PREOUT_I2S_DIN_RT", "PREOUT_I2S_DIN"), ("FM_I2S_BCK_RT", "FM_I2S_BCK"),
        ("FM_I2S_WS_RT", "FM_I2S_WS"), ("FM_I2S_SD_RT", "FM_I2S_SD"),
    ]
    for i_s, (rn1, rn2) in enumerate(sai_pairs):
        add_res(s2, cnt, "33R", "0402", 225 + i_s * 12, 376, rn1, rn2, "SAI Series Source Termination")

    u2 = s2.place_sym("IS25LP128F-JBLE", "U2", "IS25LP128F-JBLE", 438, 286, rot=0)
    for pn, nn in [("1", "QSPI_CS_N"), ("6", "QSPI_CLK"), ("5", "QSPI_IO0"), ("2", "QSPI_IO1"),
                   ("8", "3V3_DIG"), ("3", "QSPI_IO2"), ("7", "QSPI_IO3"), ("4", "GND")]:
        s2.connect(u2, pn, nn)
    add_res(s2, cnt, "22R", "0402", 412, 280, "QSPI_CLK_RT", "QSPI_CLK", "QSPI Clock Series Damping", rot=90)
    add_res(s2, cnt, "47k", "0402", 412, 298, "QSPI_DQS", "GND", "QSPI Dummy DQS Loopback Pull-Down")
    add_res(s2, cnt, "10k", "0402", 464, 274, "3V3_DIG", "QSPI_CS_N", "QSPI CS Pull-Up")
    add_res(s2, cnt, "10k", "0402", 476, 274, "3V3_DIG", "QSPI_IO2", "QSPI IO2/WP Pull-Up")
    add_res(s2, cnt, "10k", "0402", 488, 274, "3V3_DIG", "QSPI_IO3", "QSPI IO3/HOLD Pull-Up")
    add_cap(s2, cnt, "4.7uF 16V 0603", "4.7uF", 464, 298, "3V3_DIG", "GND")
    add_cap(s2, cnt, "100nF 16V 0402", "100nF", 476, 298, "3V3_DIG", "GND")

    u3 = s2.place_sym("FM24CL16B-GTR", "U3", "FM24CL16B-GTR", 528, 286, rot=0)
    for pn, nn in [("1", "NC"), ("2", "NC"), ("3", "NC"), ("7", "FRAM_WP"),
                   ("8", "3V3_DIG"), ("6", "FRAM_I2C1_SCL"), ("5", "FRAM_I2C1_SDA"), ("4", "GND")]:
        s2.connect(u3, pn, nn)
    add_res(s2, cnt, "10k", "0603", 554, 274, "FRAM_WP", "GND", "FRAM Write Enable PD")
    add_cap(s2, cnt, "100nF 16V 0402", "100nF", 554, 298, "3V3_DIG", "GND")

    j6 = s2.place_sym("CONN_10P_SWD", "J6", "J_DBG_SWD_10p", 435, 360, rot=0)
    for pn, nn in [("1", "DBG_VREF"), ("2", "SWD_DIO"), ("3", "GND"), ("4", "SWD_CLK"), ("5", "GND"),
                   ("6", "SWD_SWO"), ("7", "NC"), ("8", "NC"), ("9", "GND"), ("10", "SWD_NRST")]:
        s2.connect(j6, pn, nn)
    add_res(s2, cnt, "100R", "0603", 408, 344, "3V3_DIG", "DBG_VREF", "SWD VTref Protection R")
    add_res(s2, cnt, "10k", "0402", 408, 360, "3V3_DIG", "SWD_DIO", "SWDIO Pull-Up")
    add_res(s2, cnt, "10k", "0402", 408, 376, "SWD_CLK", "GND", "SWCLK Pull-Down")
    add_res(s2, cnt, "22R", "0402", 420, 344, "SWD_SWO_RT", "SWD_SWO", "SWO Series Damping")
    add_res(s2, cnt, "10k", "0402", 420, 376, "3V3_DIG", "JTAG_TRST_N", "JTAG TRSTB Pull-Up")
    d6 = s2.place_sym("D_SCHOTTKY", "D6", "RB521S-30", 448, 320, rot=90,
                      footprint="Diode_SMD:D_SOD-523", manufacturer="ROHM",
                      mpn="RB521S-30TE61", description="1.8V SNVS Isolation Schottky for POR_B (D_RST)")
    s2.connect(d6, "1", "MCU_POR_B", stub=2.54)
    s2.connect(d6, "2", "SWD_NRST", stub=2.54)
    add_res(s2, cnt, "100k", "0402", 448, 342, "1V8_SNVS_CAP", "MCU_POR_B", "POR_B 1.8V Pull-Up")

    j7 = s2.place_sym("CONN_3P_UART", "J7", "J_DBG_UART_3p", 485, 324, rot=0)
    s2.connect(j7, "1", "GND")
    s2.connect(j7, "2", "DBG_UART1_TX")
    s2.connect(j7, "3", "DBG_UART1_RX")
    add_res(s2, cnt, "10k", "0402", 508, 324, "3V3_DIG", "DBG_UART1_RX", "UART1 RX Idle Pull-Up")

    j8 = s2.place_sym("CONN_USBC", "J8", "J_USB_USB4105", 538, 330, rot=0)
    for pn, nn in [("1", "USB_VBUS_EXT"), ("2", "GND"), ("3", "USB1_DN"), ("4", "USB1_DP"),
                   ("5", "USB_CC1"), ("6", "USB_CC2"), ("7", "GND"), ("8", "CHASSIS_GND")]:
        s2.connect(j8, pn, nn)
    add_res(s2, cnt, "100R", "0603", 512, 356, "USB_VBUS_EXT", "USB1_VBUS", "USB1 VBUS Sense Series R")
    add_res(s2, cnt, "5k1", "0603", 524, 356, "USB_CC1", "GND", "USB-C UFP Sink CC1")
    add_res(s2, cnt, "5k1", "0603", 536, 356, "USB_CC2", "GND", "USB-C UFP Sink CC2")
    d7 = s2.place_sym("TPD2E2U06", "D7", "TPD2E2U06DRLR", 562, 356, rot=0)
    for pn, nn in [("1", "USB1_DP"), ("2", "USB1_DN"), ("3", "GND"), ("4", "NC")]:
        s2.connect(d7, pn, nn)

    add_res(s2, cnt, "330R", "0603", 510, 178, "STATUS_LED", "LED_ANODE", "Status LED Current Limit")
    d8 = s2.place_sym("D", "D8", "LTST-C191KGKT", 510, 198, rot=0,
                      footprint="LED_SMD:LED_0603_1608Metric", manufacturer="Lite-On",
                      mpn="LTST-C191KGKT", description="Green 0603 Internal Heartbeat Status LED (D_STATUS)")
    s2.connect(d8, "1", "LED_ANODE", stub=2.54)
    s2.connect(d8, "2", "GND", stub=2.54)

    for tp_i, (tp_name, tp_net) in enumerate([
        ("TP_GPIO0", "TP_GPIO0"), ("TP_GPIO1", "TP_GPIO1"), ("TP_GPIO2", "TP_GPIO2"), ("TP_GPIO3", "TP_GPIO3"),
        ("TP_DQS", "QSPI_DQS"), ("TP_ONOFF", "TP_ONOFF"), ("TP_TRST", "JTAG_TRST_N"), ("TP_JTAG_MOD", "JTAG_MOD"),
    ]):
        tp = s2.place_sym("TP", f"TP{tp_i+1}", tp_name, 545, 160 + tp_i * 11, rot=0)
        s2.connect(tp, "1", tp_net, stub=2.54)

    # =========================================================================
    # SHEET 4 (Page 4): 03_NMEA2000_Isolated_CAN
    # =========================================================================
    s3 = SchCanvas("03_NMEA2000_Isolated_CAN.kicad_sch", "03 - Galvanically Isolated NMEA 2000 CAN Bus (>2.5 mm Moat)",
                   s_uuids[3], f"/{root_uuid}", 4, paper="A3", lib=lib)
    s3.add_text("03 - GALVANICALLY ISOLATED NMEA 2000 (U4 ISO1042DWVR + U5 TPS7A1650 + L4 ACT45B + J4 M12 5p)", 15, 14, 1.7)
    s3.add_line(195, 30, 195, 275, width=0.508, stroke_type="dash_dot")
    s3.add_text("<-- MCU DIGITAL DOMAIN (GND / 3V3_DIG) | >= 2.5 mm ISOLATION MOAT | N2K BUS DOMAIN (GND_ISO / 5V0_N2K) -->", 75, 26, 1.3)

    u4 = s3.place_sym("ISO1042DWVR", "U4", "ISO1042DWVR", 195, 110, rot=0)
    for pn, nn in [("1", "3V3_DIG"), ("2", "N2K_CAN_TX"), ("3", "N2K_CAN_RX"), ("4", "GND"),
                   ("8", "5V0_N2K"), ("7", "N2K_CANH_INT"), ("6", "N2K_CANL_INT"), ("5", "GND_ISO")]:
        s3.connect(u4, pn, nn)
    add_cap(s3, cnt, "1uF 16V 0603", "1uF 16V", 132, 102, "3V3_DIG", "GND")
    add_cap(s3, cnt, "100nF 16V 0402", "100nF", 144, 102, "3V3_DIG", "GND")
    add_res(s3, cnt, "10k", "0603", 156, 102, "3V3_DIG", "N2K_CAN_TX", "Fail-Safe Dominant-Timeout TXD Pull-Up")
    add_cap(s3, cnt, "4.7uF 16V 0603", "4.7uF", 232, 102, "5V0_N2K", "GND_ISO")
    add_cap(s3, cnt, "100nF 16V 0603", "100nF", 244, 102, "5V0_N2K", "GND_ISO")

    d9 = s3.place_sym("D", "D9", "S1M-E3/61T", 252, 178, rot=90,
                      footprint="Diode_SMD:D_SMA", manufacturer="Vishay",
                      mpn="S1M-E3/61T", description="1000 V 1 A Reverse Polarity Blocking Diode (D_N2K_REV)")
    s3.connect(d9, "1", "N2K_NET_S", stub=2.54)
    s3.connect(d9, "2", "N2K_VIN_PROT", stub=2.54)
    d10 = s3.place_sym("D_TVS", "D10", "SMBJ36A", 272, 198, rot=0,
                       footprint="Diode_SMD:D_SMB", manufacturer="Littelfuse",
                       mpn="SMBJ36A", description="36 V 600 W NMEA 2000 Bus Surge TVS (D_N2K_TVS)")
    s3.connect(d10, "1", "N2K_VIN_PROT", stub=2.54)
    s3.connect(d10, "2", "GND_ISO", stub=2.54)
    add_cap(s3, cnt, "1uF 100V 1206", "1uF 100V", 286, 198, "N2K_VIN_PROT", "GND_ISO")
    add_cap(s3, cnt, "100nF 100V 0603", "100nF 100V", 298, 198, "N2K_VIN_PROT", "GND_ISO")

    u5 = s3.place_sym("TPS7A1650DGNR", "U5", "TPS7A1650DGNR", 332, 178, rot=0)
    for pn, nn in [("8", "N2K_VIN_PROT"), ("5", "N2K_VIN_PROT"), ("7", "NC"), ("6", "NC"),
                   ("1", "5V0_N2K"), ("2", "NC"), ("3", "NC"), ("4", "GND_ISO"), ("9", "GND_ISO")]:
        s3.connect(u5, pn, nn)
    add_cap(s3, cnt, "4.7uF 16V 0603", "4.7uF", 365, 198, "5V0_N2K", "GND_ISO")

    l4 = s3.place_sym("CMC_CAN", "L4", "ACT45B-510", 282, 108, rot=0)
    for pn, nn in [("1", "N2K_CANH_INT"), ("4", "N2K_CANL_INT"), ("2", "N2K_CANH"), ("3", "N2K_CANL")]:
        s3.connect(l4, pn, nn)

    add_res(s3, cnt, "60R4", "0805", 322, 95, "N2K_CANH", "N2K_TERM_MID", "Optional Bench Split Termination R1 (DNP)", dnp=True)
    add_res(s3, cnt, "60R4", "0805", 322, 115, "N2K_TERM_MID", "N2K_CANL", "Optional Bench Split Termination R2 (DNP)", dnp=True)
    add_cap(s3, cnt, "4.7nF 50V", "4.7nF", 336, 115, "N2K_TERM_MID", "GND_ISO", dnp=True)

    d11 = s3.place_sym("PESD2CAN", "D11", "PESD2CAN", 358, 105, rot=0)
    for pn, nn in [("1", "N2K_CANH"), ("2", "N2K_CANL"), ("3", "GND_ISO")]:
        s3.connect(d11, pn, nn)

    j4 = s3.place_sym("CONN_5P_N2K", "J4", "J_N2K_M12_5p", 392, 105, rot=0)
    for pn, nn in [("1", "N2K_SHIELD"), ("2", "N2K_NET_S"), ("3", "GND_ISO"), ("4", "N2K_CANH"), ("5", "N2K_CANL")]:
        s3.connect(j4, pn, nn)
    add_cap(s3, cnt, "10nF 2kV", "10nF 2kV", 376, 62, "N2K_SHIELD", "CHASSIS_GND")
    add_res(s3, cnt, "1M0", "1206", 390, 62, "N2K_SHIELD", "CHASSIS_GND", "N2K Shield Bleed Resistor")

    # =========================================================================
    # SHEET 5 (Page 5): 04_ClassD_Amp_PreOut
    # =========================================================================
    s4 = SchCanvas("04_ClassD_Amp_PreOut.kicad_sch", "04 - TAS6584-Q1 4x50W Class-D + SLOA337 LC + PCM5102A",
                   s_uuids[4], f"/{root_uuid}", 5, paper="A3", lib=lib)
    s4.add_text("04 - U12 TAS6584-Q1 4x50W CLASS-D + SLOA337 4TH-ORDER LC FILTERS -> J2 [J_SPK_INT] & U13 PCM5102A", 15, 14, 1.7)

    u12 = s4.place_sym("TAS6584QPHDRQ1", "U12", "TAS6584QPHDRQ1", 105, 118, rot=0)
    u12_ctrl = {
        "4": "3V3_DIG", "3": "U12_DVDD_BYP", "2": "GND",
        "5": "AMP_ADC_BCLK", "6": "AMP_ADC_FSYNC", "7": "AMP_TDM_SDIN", "8": "TAS_SDOUT_SRC",
        "13": "AUD_I2C2_SCL", "12": "AUD_I2C2_SDA", "11": "GND",
        "59": "AMP_PD_N", "60": "/HW_MUTE", "61": "AMP_FAULT_N",
        "9": "AMP_WARN_N", "10": "U12_GPIO2", "62": "U12_GPIO3",
        "14": "U12_VREG_BYP", "15": "PGND", "16": "U12_AVDD_BYP", "19": "U12_GVDD_BYP",
        "63": "U12_PLL_BYP", "64": "GND", "21": "U12_VBAT", "22": "U12_PVDD_SNS", "58": "NC",
    }
    for pin_n, net_n in u12_ctrl.items():
        s4.connect(u12, pin_n, net_n, stub=2.54)
    for pv_p in ("23", "24", "32", "33", "40", "41", "48", "49", "57"):
        s4.connect(u12, pv_p, "PVDD", stub=2.54)
    for g_p in ("1", "17", "18", "20", "27", "28", "29", "36", "37", "44", "45", "52", "53", "54", "65"):
        s4.connect(u12, g_p, "PGND", stub=2.54)

    add_res(s4, cnt, "0R", "0402", 42, 68, "TAS_SDOUT_SRC", "TAS_SDOUT_DNP", "Optional SDOUT Diagnostics Jumper (DNP)", dnp=True, rot=90)
    add_res(s4, cnt, "47k", "0603", 42, 132, "AMP_PD_N", "GND", "Mandatory Boot Pull-Down on TAS6584 PD_N")
    add_res(s4, cnt, "10k", "0603", 54, 132, "3V3_DIG", "AMP_FAULT_N", "Open-Drain FAULT_N Pull-Up")
    add_res(s4, cnt, "10k", "0603", 66, 132, "3V3_DIG", "AMP_WARN_N", "Open-Drain WARN Pull-Up")
    add_res(s4, cnt, "10k", "0402", 30, 148, "U12_GPIO2", "GND", "GPIO_2 Idle Pull-Down")
    add_res(s4, cnt, "10k", "0402", 42, 148, "U12_GPIO3", "GND", "GPIO_3 Idle Pull-Down")
    add_res(s4, cnt, "10R", "0603", 54, 148, "PVDD", "U12_VBAT", "VBAT Filter Series Resistor")
    add_res(s4, cnt, "100R", "0603", 66, 148, "PVDD", "U12_PVDD_SNS", "PVDD Sense Isolation R")

    for bx, (ckey, disp, rn, gn) in enumerate([
        ("1uF 16V 0603", "1uF", "U12_DVDD_BYP", "GND"),
        ("1uF 16V 0603", "1uF", "U12_PLL_BYP", "GND"),
        ("1uF 16V 0603", "1uF", "U12_VREG_BYP", "PGND"),
        ("1uF 16V 0603", "1uF", "U12_AVDD_BYP", "PGND"),
        ("2.2uF 25V 0603", "2.2uF", "U12_GVDD_BYP", "PGND"),
        ("1uF 50V 0805", "1uF 50V", "U12_VBAT", "PGND"),
        ("10uF 25V 0805", "10uF", "3V3_DIG", "GND"),
        ("100nF 16V 0603", "100nF", "3V3_DIG", "GND"),
    ]):
        add_cap(s4, cnt, ckey, disp, 22 + bx * 12, 178, rn, gn)

    for k in range(2):
        add_cap(s4, cnt, "470uF 50V ELEC", "470uF 50V", 24 + k * 16, 206, "PVDD", "PGND", sym="C_POL")
    for k in range(4):
        add_cap(s4, cnt, "2.2uF 50V 1206", "2.2uF 50V", 58 + k * 13, 206, "PVDD", "PGND")
        add_cap(s4, cnt, "100nF 100V 0603", "100nF 100V", 58 + k * 13, 224, "PVDD", "PGND")

    add_res(s4, cnt, "10k", "0603", 125, 210, "1V8_ADC_FILT", "ADC_AMP_TEMP", "NTC Reference Divider Top (1V8_ADC_FILT)")
    ntc = s4.place_sym("R", "NTC1", "10k_NTC", 140, 224, rot=0, footprint=FP_R06,
                       manufacturer="Panasonic", mpn="ERT-J1VG103FA", description="10 kOhm +/-1% B=3435 NTC Near TAS6584")
    s4.connect(ntc, "1", "ADC_AMP_TEMP", stub=2.54)
    s4.connect(ntc, "2", "GND", stub=2.54)
    add_cap(s4, cnt, "100nF 16V 0603", "100nF", 154, 224, "ADC_AMP_TEMP", "GND")

    hb_list = [
        ("1M", "25", "26", "SPK_Z1_L-", 2), ("1P", "31", "30", "SPK_Z1_L+", 1),
        ("2M", "34", "35", "SPK_Z1_R-", 4), ("2P", "39", "38", "SPK_Z1_R+", 3),
        ("3M", "42", "43", "SPK_Z2_L-", 6), ("3P", "47", "46", "SPK_Z2_L+", 5),
        ("4M", "50", "51", "SPK_Z2_R-", 8), ("4P", "56", "55", "SPK_Z2_R+", 7),
    ]
    j2 = s4.place_sym("CONN_8P_MF", "J2", "J_SPK_INT_MiniFit8p", 388, 95, rot=0)
    l_idx = 5  # L1=5V, L2=3V3, L3=DCDC, L4=CAN_CMC
    for idx_h, (tag, out_p, bst_p, spk_net, j_pin) in enumerate(hb_list):
        raw_net, bst_net, mid_net, snb_net = f"AMP_SW_{tag}", f"AMP_BST_{tag}", f"AMP_LC1_{tag}", f"AMP_SNB_{tag}"
        y_row = 36 + idx_h * 20
        s4.connect(u12, out_p, raw_net, stub=2.54)
        s4.connect(u12, bst_p, bst_net, stub=2.54)
        add_cap(s4, cnt, "220nF 50V 0603", "220nF", 168, y_row, bst_net, raw_net)
        la = s4.place_sym("L", f"L{l_idx}", "10uH 12A", 192, y_row, rot=90,
                          footprint="Inductor_SMD:L_10x10_Shielded", manufacturer="Cyntec",
                          mpn="VAMV1009AA-100MM2", description="10 uH 12 A Class-D Output Inductor Stage 1 (SLOA337)")
        l_idx += 1
        s4.connect(la, "1", raw_net, stub=2.54)
        s4.connect(la, "2", mid_net, stub=2.54)
        add_cap(s4, cnt, "1uF 100V 1206", "1uF 100V", 214, y_row + 8, mid_net, "PGND")
        lb = s4.place_sym("L", f"L{l_idx}", "1.0uH 7.5A", 242, y_row, rot=90,
                          footprint="Inductor_SMD:L_1210_3225Metric", manufacturer=MFR_MURATA,
                          mpn="DFE322520FD-1R0M=P2", description="1.0 uH 7.5 A Class-D Output Inductor Stage 2 (SLOA337)")
        l_idx += 1
        s4.connect(lb, "1", mid_net, stub=2.54)
        s4.connect(lb, "2", spk_net, stub=2.54)
        add_cap(s4, cnt, "220nF 100V 0805", "220nF 100V", 268, y_row + 8, spk_net, "PGND")
        add_res(s4, cnt, "10R", "0805", 286, y_row + 4, spk_net, snb_net, "Output RC Snubber R")
        add_cap(s4, cnt, "330pF 100V", "330pF", 300, y_row + 8, snb_net, "PGND")
        s4.connect(j2, str(j_pin), spk_net)

    s4.add_box(215, 198, 405, 245)
    s4.add_text("U13 PCM5102A-Q1 RCA PRE-OUT DAC (2.1 Vrms CAPLESS)", 220, 204, 1.3)
    u13 = s4.place_sym("PCM5102AQPWRQ1", "U13", "PCM5102AQPWRQ1", 285, 224, rot=0)
    for p, net in {
        "20": "3V3_DIG", "18": "U13_LDOO", "12": "GND", "13": "PREOUT_I2S_BCK",
        "14": "PREOUT_I2S_DIN", "15": "PREOUT_I2S_LRCK", "16": "GND", "17": "/HW_MUTE",
        "11": "GND", "10": "GND", "1": "3V3_AVDD", "8": "3V3_AVDD",
        "2": "U13_CAPP", "4": "U13_CAPM", "5": "U13_VNEG",
        "6": "U13_OUTL", "7": "U13_OUTR", "3": "AGND", "9": "AGND", "19": "GND",
    }.items():
        s4.connect(u13, p, net, stub=2.54)
    add_cap(s4, cnt, "100nF 16V 0402", "100nF", 224, 218, "3V3_DIG", "GND")
    add_cap(s4, cnt, "2.2uF 10V 0402", "2.2uF", 224, 236, "U13_LDOO", "GND")
    add_cap(s4, cnt, "100nF 16V 0402", "100nF", 238, 236, "U13_LDOO", "GND")
    add_cap(s4, cnt, "10uF 25V 0805", "10uF", 340, 210, "3V3_AVDD", "AGND")
    add_cap(s4, cnt, "100nF 16V 0603", "100nF", 354, 210, "3V3_AVDD", "AGND")
    add_cap(s4, cnt, "2.2uF 25V 0603", "2.2uF", 368, 210, "U13_CAPP", "U13_CAPM")
    add_cap(s4, cnt, "2.2uF 25V 0603", "2.2uF", 382, 210, "U13_VNEG", "AGND")
    add_res(s4, cnt, "470R", "0603", 342, 226, "U13_OUTL", "PRE_OUT_L", "Pre-Out L EMI Series R", rot=90)
    add_res(s4, cnt, "470R", "0603", 342, 238, "U13_OUTR", "PRE_OUT_R", "Pre-Out R EMI Series R", rot=90)
    add_cap(s4, cnt, "2.2nF 50V", "2.2nF", 368, 232, "PRE_OUT_L", "AGND")
    add_cap(s4, cnt, "2.2nF 50V", "2.2nF", 382, 232, "PRE_OUT_R", "AGND")

    # =========================================================================
    # SHEET 6 (Page 6): 05_Radio_BT_AuxIn
    # =========================================================================
    s5 = SchCanvas("05_Radio_BT_AuxIn.kicad_sch", "05 - TEF6686 FM+RDS, BM83 Bluetooth 5.0 & PCM1862 Aux-In",
                   s_uuids[5], f"/{root_uuid}", 6, paper="A3", lib=lib)
    s5.add_text("05 - J5 [J_FM] + U15 TEF6686 (Y3 9.216MHz), MOD1 BM83SM1, J3 [J_AUX_INT] + U17 OPA1678 + U14 PCM1862", 15, 14, 1.7)

    j5 = s5.place_sym("CONN_SMA", "J5", "J_FM_SMA_132134", 26, 62, rot=0)
    s5.connect(j5, "1", "FM_ANT_BIAS_NODE")
    s5.connect(j5, "2", "AGND")
    jp1 = s5.place_sym("CONN_2P", "JP1", "JP_ANT_BIAS", 58, 38, rot=0)
    s5.connect(jp1, "1", "12V_ANT_PWR")
    s5.connect(jp1, "2", "FM_ANT_CHOKE_TOP")
    l21 = s5.place_sym("L", "L21", "4.7uH", 78, 52, rot=0,
                       footprint="Inductor_SMD:L_0805_2012Metric", manufacturer=MFR_MURATA,
                       mpn="LQM21PN4R7MGRD", description="4.7 uH Active FM Antenna Phantom Bias Choke (L_FM_CHOKE)")
    s5.connect(l21, "1", "FM_ANT_CHOKE_TOP", stub=2.54)
    s5.connect(l21, "2", "FM_ANT_BIAS_NODE", stub=2.54)
    add_cap(s5, cnt, "1nF 100V", "1nF 100V C0G", 54, 70, "FM_ANT_BIAS_NODE", "FM_RF_DCBLK", rot=90)
    d12 = s5.place_sym("D_ESD2", "D12", "PESD5V0U1BL", 68, 88, rot=0,
                       footprint="Diode_SMD:D_DFN1006-2", manufacturer="Nexperia",
                       mpn="PESD5V0U1BL,315", description="0.4 pF Ultra-Low-Cap FM Antenna ESD Diode (D_FM_ESD)")
    s5.connect(d12, "1", "FM_RF_DCBLK", stub=2.54)
    s5.connect(d12, "2", "AGND", stub=2.54)
    l22 = s5.place_sym("L", "L22", "120nH", 84, 70, rot=90,
                       footprint="Inductor_SMD:L_0402_1005Metric", manufacturer=MFR_MURATA,
                       mpn="LQW15ANR12J00D", description="120 nH FM 75-Ohm RF Input Match Inductor (L_FM_MATCH)")
    s5.connect(l22, "1", "FM_RF_DCBLK", stub=2.54)
    s5.connect(l22, "2", "FM_IN_P_NODE", stub=2.54)
    add_cap(s5, cnt, "33pF 50V", "33pF", 102, 88, "FM_IN_P_NODE", "AGND")
    add_cap(s5, cnt, "33pF 50V", "33pF", 114, 88, "FM_IN_M_NODE", "AGND")

    y3 = s5.place_sym("OSC4", "Y3", "9.216MHz", 70, 118, rot=0)
    for pn, nn in [("1", "3V3_DIG"), ("2", "GND"), ("4", "3V3_DIG"), ("3", "TEF_CLK_OUT")]:
        s5.connect(y3, pn, nn)
    add_cap(s5, cnt, "100nF 16V 0402", "100nF", 98, 108, "3V3_DIG", "GND")
    add_res(s5, cnt, "33R", "0402", 98, 124, "TEF_CLK_OUT", "TEF_CLK_DAMP", "9.216 MHz Clock Series R", rot=90)
    add_cap(s5, cnt, "1nF 100V", "1nF", 116, 124, "TEF_CLK_DAMP", "TEF_XTAL_IN", rot=90)

    fb6 = s5.place_sym("FB", "FB6", "600R", 116, 40, rot=90,
                       footprint="Inductor_SMD:L_0603_1608Metric", manufacturer=MFR_MURATA,
                       mpn="BLM18AG601SN1D", description="600 Ohm @ 100MHz TEF6686 RF Supply Bead (FB_TEF_RF)")
    s5.connect(fb6, "1", "3V3_AVDD", stub=2.54)
    s5.connect(fb6, "2", "TEF_VDDA_RF", stub=2.54)
    add_cap(s5, cnt, "10uF 25V 0805", "10uF", 136, 40, "TEF_VDDA_RF", "AGND")
    add_cap(s5, cnt, "100nF 16V 0402", "100nF", 148, 40, "TEF_VDDA_RF", "AGND")

    u15 = s5.place_sym("TEF6686HN_V205", "U15", "TEF6686HN/V205", 168, 92, rot=0)
    for p, n in {
        "7": "TEF_VDDA_RF", "1": "3V3_AVDD", "6": "FM_IN_P_NODE", "5": "FM_IN_M_NODE",
        "4": "TEF_FM_CAP", "9": "TEF_AM_IN", "10": "TEF_AM_CAP", "3": "TEF_VBGP",
        "32": "TEF_XTAL_IN", "8": "AGND", "2": "AGND", "31": "AGND", "33": "AGND",
        "11": "NC", "12": "NC", "13": "NC", "14": "NC", "15": "NC", "20": "NC",
        "22": "3V3_DIG", "24": "AUD_I2C2_SDA", "25": "AUD_I2C2_SCL",
        "18": "FM_I2S_BCK", "17": "FM_I2S_WS", "16": "FM_I2S_SD", "19": "NC",
        "28": "TEF_GPIO0_RST", "27": "NC", "26": "NC", "30": "NC", "29": "NC",
        "21": "GND", "23": "GND",
    }.items():
        s5.connect(u15, p, n, stub=2.54)
    add_res(s5, cnt, "0R", "0402", 206, 98, "FM_RST_N", "TEF_GPIO0_RST", "TEF6686 Optional Reset Strap (DNP)", dnp=True, rot=90)
    add_cap(s5, cnt, "100nF 16V 0402", "100nF", 125, 146, "TEF_FM_CAP", "AGND")
    add_cap(s5, cnt, "100nF 16V 0402", "100nF", 136, 146, "TEF_VBGP", "AGND")
    add_cap(s5, cnt, "1nF 100V", "1nF", 147, 146, "TEF_AM_IN", "AGND")
    add_cap(s5, cnt, "100nF 16V 0402", "100nF", 158, 146, "TEF_AM_CAP", "AGND")
    add_cap(s5, cnt, "100nF 16V 0402", "100nF", 169, 146, "3V3_AVDD", "AGND")
    add_cap(s5, cnt, "10uF 25V 0805", "10uF", 180, 146, "3V3_DIG", "GND")
    add_cap(s5, cnt, "100nF 16V 0402", "100nF", 191, 146, "3V3_DIG", "GND")

    mod1 = s5.place_sym("BM83SM1-00AA", "MOD1", "BM83SM1-00AA", 322, 85, rot=0)
    mod1_map = {
        "23": "3V3_DIG", "24": "MOD1_SYS_PWR", "25": "3V3_DIG", "22": "NC",
        "43": "BT_RST_N", "26": "BT_MFB",
        "29": "BT_UART2_TX", "30": "BT_UART2_RX", "31": "BT_UART2_CTS_N", "48": "BT_UART2_RTS_N",
        "49": "BT_STATUS_IND",
        "3": "BT_I2S_BCLK", "2": "BT_I2S_LRCK", "4": "BT_I2S_DOUT", "1": "GND",
        "16": "GND", "50": "GND", "56": "GND", "57": "GND",
    }
    for p in lib["BM83SM1-00AA"].get_unit_pins(1):
        s5.connect(mod1, p.number, mod1_map.get(p.number, "NC"), stub=2.54)
    add_cap(s5, cnt, "22uF 10V 0603", "22uF", 268, 152, "3V3_DIG", "GND")
    add_cap(s5, cnt, "100nF 16V 0402", "100nF", 280, 152, "3V3_DIG", "GND")
    add_cap(s5, cnt, "10uF 25V 0805", "10uF", 292, 152, "MOD1_SYS_PWR", "GND")
    add_res(s5, cnt, "10k", "0402", 304, 152, "BT_RST_N", "GND", "BM83 RST_N Boot PD")
    add_res(s5, cnt, "10k", "0402", 316, 152, "BT_MFB", "GND", "BM83 MFB Boot PD")
    add_res(s5, cnt, "10k", "0402", 328, 152, "3V3_DIG", "BT_STATUS_IND", "BM83 P0_0 Status PU")
    add_res(s5, cnt, "10k", "0402", 340, 152, "3V3_DIG", "BT_UART2_RX", "UART2 RX Pull-Up")
    add_res(s5, cnt, "10k", "0402", 352, 152, "3V3_DIG", "BT_UART2_CTS_N", "UART2 CTS Pull-Up")

    j3 = s5.place_sym("CONN_6P_XH", "J3", "J_AUX_INT_JST-XH_6p", 26, 214, rot=0)
    for pn, nn in [("1", "AUX_IN_L"), ("2", "AUX_IN_R"), ("3", "AUX_IN_SHIELD"),
                   ("4", "PRE_OUT_L"), ("5", "PRE_OUT_R"), ("6", "AGND")]:
        s5.connect(j3, pn, nn)
    for ref_e, net_e, ex in [("D13", "AUX_IN_L", 62), ("D14", "AUX_IN_R", 74)]:
        es = s5.place_sym("D_ESD2", ref_e, "PESD5V0S1BL", ex, 244, rot=0,
                          footprint="Diode_SMD:D_SOD-882", manufacturer="Nexperia",
                          mpn="PESD5V0S1BL,315", description="Aux RCA Line-In Bidir ESD Clamp")
        s5.connect(es, "1", net_e, stub=2.54)
        s5.connect(es, "2", "AGND", stub=2.54)
    add_res(s5, cnt, "100R", "0603", 52, 268, "AUX_IN_SHIELD", "AGND", "Aux RCA Ground-Loop Isolation R")
    add_cap(s5, cnt, "100nF 16V 0603", "100nF", 64, 268, "AUX_IN_SHIELD", "AGND")
    add_cap(s5, cnt, "2.2uF 25V 0603", "2.2uF", 86, 200, "AUX_IN_L", "AUX_AC_L", rot=90)
    add_cap(s5, cnt, "2.2uF 25V 0603", "2.2uF", 86, 224, "AUX_IN_R", "AUX_AC_R", rot=90)
    add_res(s5, cnt, "10k", "0603", 104, 200, "AUX_AC_L", "OPA_INP_L", "Left Input Series R", rot=90)
    add_res(s5, cnt, "10k", "0603", 104, 224, "AUX_AC_R", "OPA_INP_R", "Right Input Series R", rot=90)
    add_res(s5, cnt, "10k", "0603", 118, 252, "OPA_INP_L", "ADC_VREF_MID", "Mid-Rail Bias L (VREF=1.65V)")
    add_res(s5, cnt, "10k", "0603", 130, 252, "OPA_INP_R", "ADC_VREF_MID", "Mid-Rail Bias R (VREF=1.65V)")
    add_res(s5, cnt, "10k", "0603", 112, 276, "AUX_IN_SHIELD", "OPA_INN_L", "Pseudo-Diff Sense L", rot=0)
    add_res(s5, cnt, "10k", "0603", 136, 276, "AUX_IN_SHIELD", "OPA_INN_R", "Pseudo-Diff Sense R", rot=0)
    add_res(s5, cnt, "10k", "0603", 158, 198, "OPA_INN_L", "OPA_OUT_L", "Unity Gain Feedback L", rot=90)
    add_res(s5, cnt, "10k", "0603", 158, 232, "OPA_INN_R", "OPA_OUT_R", "Unity Gain Feedback R", rot=90)

    u17 = s5.place_sym("OPA1678Q", "U17", "OPA1678QDGKRQ1", 158, 214, rot=0)
    for pn, nn in [("3", "OPA_INP_L"), ("2", "OPA_INN_L"), ("5", "OPA_INP_R"), ("6", "OPA_INN_R"),
                   ("8", "5V_AVDD"), ("1", "OPA_OUT_L"), ("7", "OPA_OUT_R"), ("4", "AGND")]:
        s5.connect(u17, pn, nn)
    add_cap(s5, cnt, "100nF 16V 0603", "100nF", 180, 198, "5V_AVDD", "AGND")
    add_res(s5, cnt, "100R", "0603", 204, 210, "OPA_OUT_L", "ADC_VINL1", "Anti-Aliasing R Left", rot=90)
    add_res(s5, cnt, "100R", "0603", 204, 224, "OPA_OUT_R", "ADC_VINR1", "Anti-Aliasing R Right", rot=90)
    add_cap(s5, cnt, "2.2nF 50V", "2.2nF", 220, 244, "ADC_VINL1", "AGND")
    add_cap(s5, cnt, "2.2nF 50V", "2.2nF", 232, 244, "ADC_VINR1", "AGND")

    u14 = s5.place_sym("PCM1862DBTR", "U14", "PCM1862DBTR", 295, 224, rot=0)
    for p, n in {
        "3": "ADC_VINL1", "4": "ADC_VINR1",
        "1": "ADC_UNUSED_IN2L", "2": "ADC_UNUSED_IN2R",
        "29": "ADC_UNUSED_IN3L", "30": "ADC_UNUSED_IN3R",
        "27": "ADC_UNUSED_IN4L", "28": "ADC_UNUSED_IN4R",
        "5": "NC", "6": "ADC_VREF_MID", "8": "3V3_AVDD", "7": "AGND",
        "10": "GND", "9": "NC", "25": "GND",
        "13": "3V3_DIG", "14": "3V3_DIG", "11": "ADC_LDO_1V8",
        "15": "AUD_MCLK_12M288", "16": "AMP_ADC_FSYNC", "17": "AMP_ADC_BCLK", "18": "ADC_I2S_DOUT",
        "23": "AUD_I2C2_SDA", "24": "AUD_I2C2_SCL", "26": "GND", "22": "GND",
        "21": "ADC_INT_N", "20": "NC", "19": "NC", "12": "GND",
    }.items():
        s5.connect(u14, p, n, stub=2.54)
    for k_u, u_in in enumerate(["ADC_UNUSED_IN2L", "ADC_UNUSED_IN2R", "ADC_UNUSED_IN3L", "ADC_UNUSED_IN3R", "ADC_UNUSED_IN4L", "ADC_UNUSED_IN4R"]):
        add_cap(s5, cnt, "100nF 16V 0402", "100nF", 242 + k_u * 10, 272, u_in, "AGND")
    add_cap(s5, cnt, "1uF 16V 0603", "1uF", 342, 196, "ADC_VREF_MID", "AGND")
    add_cap(s5, cnt, "100nF 16V 0402", "100nF", 353, 196, "ADC_VREF_MID", "AGND")
    add_cap(s5, cnt, "10uF 25V 0805", "10uF", 364, 196, "3V3_AVDD", "AGND")
    add_cap(s5, cnt, "100nF 16V 0402", "100nF", 375, 196, "3V3_AVDD", "AGND")
    add_cap(s5, cnt, "10uF 25V 0805", "10uF", 386, 196, "ADC_LDO_1V8", "GND")
    add_cap(s5, cnt, "100nF 16V 0402", "100nF", 397, 196, "ADC_LDO_1V8", "GND")
    add_cap(s5, cnt, "10uF 25V 0805", "10uF", 386, 220, "3V3_DIG", "GND")
    add_cap(s5, cnt, "100nF 16V 0402", "100nF", 397, 220, "3V3_DIG", "GND")
    add_res(s5, cnt, "10k", "0402", 364, 220, "3V3_DIG", "ADC_INT_N", "PCM1862 INTA Pull-Up")

    # =========================================================================
    # SHEET 7 (Page 7): 06_Ethernet_DSI_UI
    # =========================================================================
    s6 = SchCanvas("06_Ethernet_DSI_UI.kicad_sch", "06 - DNP 10/100 Ethernet + V2 MIPI-DSI & Helm UI",
                   s_uuids[6], f"/{root_uuid}", 7, paper="A3", lib=lib)
    s6.add_text("06 - V1 DNP ETHERNET (U16/J13 + POPULATED BT_CFG08..11 PDs) + V2 J10 [J_DSI], J11 [J_DSI_PWR], J12 [J_UI]", 15, 14, 1.7)

    s6.add_box(18, 28, 220, 178)
    s6.add_text("10/100 RMII ETHERNET FOOTPRINT (DNP IN V1, EXCEPT BT_CFG08..11 47k PDs ALWAYS POPULATED)", 22, 34, 1.25)
    for idx_b, bt_eth in enumerate(["ETH_RMII_TXD0", "ETH_RMII_TXD1", "ETH_RMII_TX_EN", "ETH_RMII_REF_CLK_RT"]):
        add_res(s6, cnt, "47k", "0402", 32 + idx_b * 13, 56, bt_eth, "GND", f"Always-Populated BT_CFG{8+idx_b} Boot Strap PD")

    add_res(s6, cnt, "22R", "0402", 32, 82, "ETH_RMII_REF_CLK_RT", "ETH_RMII_REF_CLK", "DNP 50MHz RMII Clock Series R", dnp=True, rot=90)
    add_res(s6, cnt, "0R", "0402", 32, 98, "3V3_DIG", "ETH_3V3", "DNP PHY Supply Isolation Jumper", dnp=True, rot=90)
    add_res(s6, cnt, "6k49", "0603", 52, 88, "ETH_RBIAS", "GND", "DNP DP83825I RBIAS 1% Ref Resistor", dnp=True)
    add_res(s6, cnt, "1k5", "0603", 64, 88, "3V3_DIG", "ETH_MDIO", "DNP MDIO Pull-Up", dnp=True)
    add_res(s6, cnt, "10k", "0603", 76, 88, "ETH_PHY_RST_N", "GND", "DNP PHY Reset Pull-Down", dnp=True)
    add_res(s6, cnt, "10k", "0603", 88, 88, "3V3_DIG", "ETH_PHY_INT_N", "DNP PHY Int Pull-Up", dnp=True)
    add_cap(s6, cnt, "100nF 16V 0402", "100nF", 52, 114, "ETH_3V3", "GND", dnp=True)
    add_cap(s6, cnt, "100nF 16V 0402", "100nF", 64, 114, "ETH_3V3", "GND", dnp=True)
    add_cap(s6, cnt, "4.7uF 16V 0603", "4.7uF", 76, 114, "ETH_3V3", "GND", dnp=True)

    u16 = s6.place_sym("DP83825IRMQR", "U16", "DP83825IRMQR", 122, 112, rot=0, dnp=True)
    for p, n in {
        "6": "ETH_3V3", "19": "ETH_3V3", "13": "ETH_RMII_REF_CLK", "12": "NC",
        "1": "ETH_RMII_TX_EN", "23": "ETH_RMII_TXD0", "24": "ETH_RMII_TXD1",
        "18": "ETH_RMII_RXD0", "17": "ETH_RMII_RXD1", "20": "ETH_RMII_CRS_DV", "22": "ETH_RMII_RX_ER",
        "16": "ETH_MDC", "15": "ETH_MDIO",
        "11": "ETH_TD+", "10": "ETH_TD-", "8": "ETH_RD+", "7": "ETH_RD-",
        "5": "ETH_PHY_RST_N", "3": "ETH_PHY_INT_N", "14": "ETH_RBIAS", "4": "ETH_LED0", "2": "NC",
        "9": "GND", "21": "GND", "25": "GND",
    }.items():
        s6.connect(u16, p, n, stub=2.54)

    j13 = s6.place_sym("RJ45_MAG", "J13", "J_ETH_ARJP11A_DNP", 198, 108, rot=0, dnp=True)
    for pn, nn in [("1", "ETH_TD+"), ("2", "ETH_TD-"), ("4", "ETH_TCT"), ("3", "ETH_RD+"),
                   ("6", "ETH_RD-"), ("5", "ETH_RCT"), ("9", "ETH_LED_A"), ("10", "GND"), ("8", "CHASSIS_GND")]:
        s6.connect(j13, pn, nn)
    add_res(s6, cnt, "470R", "0603", 164, 150, "ETH_LED0", "ETH_LED_A", "DNP Link LED Series R", dnp=True)
    add_cap(s6, cnt, "100nF 16V 0603", "100nF", 178, 150, "ETH_TCT", "GND", dnp=True)
    add_cap(s6, cnt, "100nF 16V 0603", "100nF", 192, 150, "ETH_RCT", "GND", dnp=True)
    for k_t, tnet in enumerate(["ETH_TD+", "ETH_TD-", "ETH_RD+", "ETH_RD-"]):
        add_res(s6, cnt, "49R9", "0603", 150 + k_t * 11, 168, tnet, "ETH_3V3" if k_t < 2 else "ETH_RCT", "DNP MDI 49.9 Ohm Termination", dnp=True)

    s6.add_box(232, 28, 405, 198)
    s6.add_text("V2 22-PIN MIPI-DSI FPC J10 [J_DSI] + J11 [J_DSI_PWR]", 236, 34, 1.3)
    f1 = s6.place_sym("F_PTC", "F1", "300mA_PTC", 252, 54, rot=90,
                      footprint="Fuse:Fuse_0805_2012Metric", manufacturer="Bourns",
                      mpn="MF-FSMF030X-2", description="300 mA 6 V Resettable PTC Polyfuse (DSI 3V3)")
    s6.connect(f1, "1", "3V3_DIG", stub=2.54)
    s6.connect(f1, "2", "DSI_3V3_FUSED", stub=2.54)
    f2 = s6.place_sym("F_PTC", "F2", "1.5A_PTC", 252, 72, rot=90,
                      footprint="Fuse:Fuse_1206_3216Metric", manufacturer="Bourns",
                      mpn="MF-NSMF150-2", description="1.5 A 6 V Resettable PTC Polyfuse (DSI Backlight 5V)")
    s6.connect(f2, "1", "5V_SYS", stub=2.54)
    s6.connect(f2, "2", "DSI_5V_FUSED", stub=2.54)

    d15 = s6.place_sym("TPD4E05U06", "D15", "TPD4E05U06DQAR", 275, 106, rot=0)
    for pin_n, net_n in [("1", "DSI_D0_N"), ("2", "DSI_D0_P"), ("4", "DSI_D1_N"), ("5", "DSI_D1_P"),
                         ("10", "DSI_D0_N"), ("9", "DSI_D0_P"), ("7", "DSI_D1_N"), ("6", "DSI_D1_P"),
                         ("3", "GND"), ("8", "GND")]:
        s6.connect(d15, pin_n, net_n, stub=2.54)
    d16 = s6.place_sym("TPD4E05U06", "D16", "TPD4E05U06DQAR", 275, 148, rot=0)
    for pin_n, net_n in [("1", "DSI_CLK_N"), ("2", "DSI_CLK_P"), ("4", "DSI_I2C3_SCL"), ("5", "DSI_I2C3_SDA"),
                         ("10", "DSI_CLK_N"), ("9", "DSI_CLK_P"), ("7", "DSI_I2C3_SCL"), ("6", "DSI_I2C3_SDA"),
                         ("3", "GND"), ("8", "GND")]:
        s6.connect(d16, pin_n, net_n, stub=2.54)

    add_res(s6, cnt, "10k", "0402", 242, 180, "DSI_DISP_EN", "GND", "DISP_EN Boot Pull-Down")
    add_res(s6, cnt, "10k", "0402", 254, 180, "DSI_BL_PWM", "GND", "BL_PWM Boot Pull-Down")
    add_res(s6, cnt, "10k", "0402", 266, 180, "3V3_DIG", "DSI_TOUCH_INT_N", "Touch INT Pull-Up")
    add_res(s6, cnt, "10k", "0402", 278, 180, "3V3_DIG", "DSI_TOUCH_RST_N", "Touch RST Pull-Up")
    add_res(s6, cnt, "0R", "0402", 290, 180, "DSI_TOUCH_INT_N", "DSI_FPC_P14_DNP", "Optional RPi Pin14 Touch INT (DNP)", dnp=True)
    add_res(s6, cnt, "0R", "0402", 302, 180, "DSI_TOUCH_RST_N", "DSI_FPC_P15_DNP", "Optional RPi Pin15 Touch RST (DNP)", dnp=True)

    j10 = s6.place_sym("CONN_22P_DSI", "J10", "J_DSI_FPC22p", 365, 92, rot=0)
    for p, n in {
        "1": "GND", "2": "DSI_D0_N", "3": "DSI_D0_P", "4": "GND",
        "5": "DSI_D1_N", "6": "DSI_D1_P", "7": "GND", "8": "DSI_CLK_N",
        "9": "DSI_CLK_P", "10": "GND", "11": "NC", "12": "NC", "13": "GND",
        "14": "DSI_FPC_P14_DNP", "15": "DSI_FPC_P15_DNP", "16": "GND",
        "17": "DSI_DISP_EN", "18": "DSI_BL_PWM", "19": "GND",
        "20": "DSI_I2C3_SCL", "21": "DSI_I2C3_SDA", "22": "DSI_3V3_FUSED",
    }.items():
        s6.connect(j10, p, n, stub=2.54)

    j11 = s6.place_sym("CONN_6P_PB", "J11", "J_DSI_PWR_PicoBlade6p", 365, 174, rot=0)
    for p, n in [("1", "DSI_5V_FUSED"), ("2", "GND"), ("3", "DSI_TOUCH_INT_N"),
                 ("4", "DSI_TOUCH_RST_N"), ("5", "DSI_DISP_EN"), ("6", "DSI_BL_PWM")]:
        s6.connect(j11, p, n, stub=2.54)

    s6.add_box(18, 204, 293, 286)
    s6.add_box(298, 204, 405, 243)
    s6.add_text("V2 HELM UI J12 [J_UI]: 1k/10nF RC + 10k PU + TPD4E05U06 ESD", 22, 210, 1.3)
    j12 = s6.place_sym("CONN_8P_GH", "J12", "J_UI_JST-GH_8p", 365, 222, rot=0)
    s6.connect(j12, "1", "GND", stub=2.54)
    for idx_u, (mcu_n, ext_n, jp) in enumerate([
        ("UI_ENC_A", "UI_ENC_A_EXT", 2), ("UI_ENC_B", "UI_ENC_B_EXT", 3), ("UI_ENC_SW_N", "UI_ENC_SW_EXT", 4),
        ("UI_BTN_PWR_MUTE_N", "UI_BTN_PWR_EXT", 5), ("UI_BTN_SRC_N", "UI_BTN_SRC_EXT", 6),
        ("UI_BTN_ZONE_N", "UI_BTN_ZONE_EXT", 7), ("UI_BTN_BACK_N", "UI_BTN_BACK_EXT", 8),
    ]):
        ux = 34 + idx_u * 28
        add_res(s6, cnt, "10k", "0402", ux, 232, "3V3_DIG", mcu_n, "Helm UI Pull-Up")
        add_res(s6, cnt, "1k0", "0603", ux + 12, 232, mcu_n, ext_n, "Helm UI ESD/Debounce Series R", rot=90)
        add_cap(s6, cnt, "10nF 50V", "10nF", ux, 260, mcu_n, "GND")
        s6.connect(j12, str(jp), ext_n, stub=2.54)

    d17 = s6.place_sym("TPD4E05U06", "D17", "TPD4E05U06DQAR", 236, 250, rot=0)
    for p, n in [("1", "UI_ENC_A_EXT"), ("2", "UI_ENC_B_EXT"), ("4", "UI_ENC_SW_EXT"), ("5", "UI_BTN_PWR_EXT"),
                 ("10", "UI_ENC_A_EXT"), ("9", "UI_ENC_B_EXT"), ("7", "UI_ENC_SW_EXT"), ("6", "UI_BTN_PWR_EXT"),
                 ("3", "GND"), ("8", "GND")]:
        s6.connect(d17, p, n, stub=2.54)
    d18 = s6.place_sym("TPD4E05U06", "D18", "TPD4E05U06DQAR", 274, 250, rot=0)
    for p, n in [("1", "UI_BTN_SRC_EXT"), ("2", "UI_BTN_ZONE_EXT"), ("4", "UI_BTN_BACK_EXT"), ("5", "NC"),
                 ("10", "UI_BTN_SRC_EXT"), ("9", "UI_BTN_ZONE_EXT"), ("7", "UI_BTN_BACK_EXT"), ("6", "NC"),
                 ("3", "GND"), ("8", "GND")]:
        s6.connect(d18, p, n, stub=2.54)

    SYM_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tpl_pro = Path("/usr/share/kicad/template/kicad.kicad_pro")
    pro_data = json.loads(tpl_pro.read_text(encoding="utf-8")) if tpl_pro.exists() else {"meta": {"filename": f"{PROJECT_NAME}.kicad_pro", "version": 1}}
    pro_data.setdefault("meta", {})["filename"] = f"{PROJECT_NAME}.kicad_pro"
    (KICAD_DIR / f"{PROJECT_NAME}.kicad_pro").write_text(json.dumps(pro_data, indent=2) + "\n", encoding="utf-8")

    sym_body = "\n".join(lib[k].to_sexpr(prefix_lib=False) for k in sorted(lib))
    (SYM_DIR / "marine_stereo_lib.kicad_sym").write_text(
        f'(kicad_symbol_lib (version 20220914) (generator kicad_symbol_editor)\n{sym_body}\n)\n',
        encoding="utf-8",
    )
    (KICAD_DIR / f"{PROJECT_NAME}.kicad_sch").write_text(s0.render(is_root=True), encoding="utf-8")
    for c in (s1, s2, s3, s4, s5, s6):
        (KICAD_DIR / c.filename).write_text(c.render(is_root=False), encoding="utf-8")

    print(f"Generated 7 KiCad 7 sheets + {len(lib)} symbols cleanly in {KICAD_DIR}")


if __name__ == "__main__":
    build_schematics()
