#!/usr/bin/env python3
"""
Verified KiCad 7 Symbol & Orderable MPN Catalog for Open Marine Stereo V1.
Every IC pinout matches the manufacturer datasheet / verified ECAD reference.
"""

from typing import Dict
from kicad7_builder import (
    PinDef,
    SymbolDef,
    convert_rt1176_symbol,
    make_ic_symbol,
    make_power_symbol,
)


def make_2pin_passive(
    name: str,
    ref_prefix: str,
    default_val: str,
    footprint: str,
    p1_name: str = "1",
    p2_name: str = "2",
    kind: str = "R",
) -> SymbolDef:
    polys = {}
    rects = {}
    if kind == "R":
        rects = {1: [(-1.016, 2.54, 1.016, -2.54, "none")]}
    elif kind == "C":
        polys = {
            1: [
                ([(-1.778, 0.508), (1.778, 0.508)], "none"),
                ([(-1.778, -0.508), (1.778, -0.508)], "none"),
                ([(0, 2.54), (0, 0.508)], "none"),
                ([(0, -2.54), (0, -0.508)], "none"),
            ]
        }
    elif kind == "C_POL":
        polys = {
            1: [
                ([(-1.778, 0.508), (1.778, 0.508)], "none"),
                ([(-1.778, -0.508), (1.778, -0.508)], "none"),
                ([(0, 2.54), (0, 0.508)], "none"),
                ([(0, -2.54), (0, -0.508)], "none"),
                ([(-1.524, 1.524), (-0.762, 1.524)], "none"),
                ([(-1.143, 1.905), (-1.143, 1.143)], "none"),
            ]
        }
    elif kind in ("L", "FB"):
        rects = {1: [(-1.016, 2.54, 1.016, -2.54, "background" if kind == "FB" else "none")]}
    elif kind in ("D", "D_SCHOTTKY", "D_ZENER"):
        polys = {
            1: [
                ([(-1.27, 1.27), (1.27, 1.27), (0, -1.27), (-1.27, 1.27)], "none"),
                ([(-1.27, -1.27), (1.27, -1.27)], "none"),
            ]
        }
    elif kind == "F_PTC":
        rects = {1: [(-1.016, 2.54, 1.016, -2.54, "none")]}
        polys = {1: [([(-0.635, -1.27), (0.635, 1.27)], "none")]}

    pins = {
        1: [
            PinDef("1", p1_name, "passive", 0, 3.81, 270, 1.27),
            PinDef("2", p2_name, "passive", 0, -3.81, 90, 1.27),
        ]
    }
    return SymbolDef(
        name=name,
        ref_prefix=ref_prefix,
        default_value=default_val,
        footprint=footprint,
        hide_pin_numbers=True,
        hide_pin_names=True,
        pin_name_offset=0.0,
        body_rects=rects,
        body_polys=polys,
        pins=pins,
    )


def build_symbol_library(rt1176_sym_path: str) -> Dict[str, SymbolDef]:
    lib: Dict[str, SymbolDef] = {}

    def add(sym: SymbolDef) -> None:
        lib[sym.name] = sym

    # 1. Power Rails & Grounds
    for pwr, is_gnd in [
        ("VIN_RAW", False),
        ("PVDD", False),
        ("5V_SYS", False),
        ("3V3_DIG", False),
        ("3V3_AVDD", False),
        ("5V_AVDD", False),
        ("1V8_ADC_FILT", False),
        ("5V0_N2K", False),
        ("12V_REM_OUT", False),
        ("12V_ANT_PWR", False),
        ("1V8_ANA", False),
        ("VDD_SOC_CAP", False),
        ("3V3_ADC_FILT", False),
        ("1V8_MIPI_FILT", False),
        ("1V8_USB_FILT", False),
        ("1V0_LDO_CAP", False),
        ("1V8_SNVS_CAP", False),
        ("GND", True),
        ("PGND", True),
        ("AGND", True),
        ("GND_ISO", True),
        ("CHASSIS_GND", True),
    ]:
        add(make_power_symbol(pwr, is_gnd=is_gnd))

    # 2. Core Generic Passives & 2-pin Semiconductors
    add(make_2pin_passive("R", "R", "10k", "Resistor_SMD:R_0603_1608Metric", kind="R"))
    add(make_2pin_passive("C", "C", "100nF", "Capacitor_SMD:C_0603_1608Metric", kind="C"))
    add(make_2pin_passive("C_POL", "C", "470uF", "Capacitor_THT:CP_Radial_D12.5mm_P5.00mm", "+", "-", kind="C_POL"))
    add(make_2pin_passive("L", "L", "4.7uH", "Inductor_SMD:L_6.3x6.3_H3", kind="L"))
    add(make_2pin_passive("FB", "FB", "120R", "Inductor_SMD:L_0603_1608Metric", kind="FB"))
    add(make_2pin_passive("D", "D", "D", "Diode_SMD:D_SMA", "A", "K", kind="D"))
    add(make_2pin_passive("D_SCHOTTKY", "D", "BAT54", "Diode_SMD:D_SOD-323", "A", "K", kind="D_SCHOTTKY"))
    add(make_2pin_passive("D_ZENER", "D", "5V1", "Diode_SMD:D_SOD-123", "A", "K", kind="D_ZENER"))
    add(make_2pin_passive("F_PTC", "F", "PTC", "Fuse:Fuse_1206_3216Metric", "1", "2", kind="F_PTC"))

    # 2-pin TVS (Bi-directional / Uni-directional SMB/DO-214AB)
    add(make_2pin_passive("D_TVS", "D", "TVS", "Diode_SMD:D_DO-214AB", "K", "A", kind="D_ZENER"))
    # 2-pin ESD DFN-2
    add(make_2pin_passive("D_ESD2", "D", "PESD5V0U1BL", "Diode_SMD:D_DFN1006-2", "1", "2", kind="D_ZENER"))
    # TestPoint (1-pin copper pad, non-purchased PCB feature)
    add(
        SymbolDef(
            name="TP",
            ref_prefix="TP",
            default_value="TP",
            footprint="TestPoint:TestPoint_Pad_D1.0mm",
            manufacturer="PCB Fabrication",
            mpn="TP-SMD-1.0MM",
            description="1.0 mm Test Point Copper Pad (No Component)",
            is_power=False,
            hide_pin_numbers=True,
            body_polys={1: [([(-0.762, 0), (0, 0.762), (0.762, 0), (0, -0.762), (-0.762, 0)], "none")]},
            pins={1: [PinDef("1", "1", "passive", -2.54, 0, 0, 1.778)]},
        )
    )
    # 1-pin M3 Mounting Hole
    add(
        SymbolDef(
            name="MountingHole",
            ref_prefix="H",
            default_value="M3",
            footprint="MountingHole:MountingHole_3.2mm_M3_Pad_Via",
            manufacturer="PCB Fabrication",
            mpn="MH-M3-3.2MM",
            description="3.2 mm M3 Mounting Pad stitched to CHASSIS_GND (No Component)",
            body_rects={1: [(-2.54, 2.54, 2.54, -2.54, "none")]},
            pins={1: [PinDef("1", "CHASSIS", "passive", -5.08, 0, 0, 2.54)]},
        )
    )

    # 3. U1: MIMXRT1176CVM8A (289 balls across 12 units)
    add(convert_rt1176_symbol(rt1176_sym_path))

    # 4. U2..U16 + MOD1 Verified Multi-Pin ICs
    add(
        make_ic_symbol(
            "IS25LP128F-JBLE", "U", "IS25LP128F-JBLE",
            "Package_SO:SOIC-8_5.23x5.23mm_P1.27mm",
            "ISSI", "IS25LP128F-JBLE", "128 Mbit (16 MB) 166 MHz QSPI NOR Flash (XIP)",
            left_pins=[("1", "~{CS}", "input"), ("6", "SCK", "input"), ("5", "SI/IO0", "bidirectional"), ("2", "SO/IO1", "bidirectional")],
            right_pins=[("8", "VCC", "power_in"), ("3", "~{WP}/IO2", "bidirectional"), ("7", "~{HOLD}/IO3", "bidirectional"), ("4", "GND", "power_in")],
        )
    )
    add(
        make_ic_symbol(
            "FM24CL16B-GTR", "U", "FM24CL16B-GTR",
            "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
            "Infineon Technologies", "FM24CL16B-GTR", "16 Kbit 1 MHz I2C FRAM (Non-Volatile Settings)",
            left_pins=[("1", "NC_1", "no_connect"), ("2", "NC_2", "no_connect"), ("3", "NC_3", "no_connect"), ("7", "WP", "input")],
            right_pins=[("8", "VDD", "power_in"), ("6", "SCL", "input"), ("5", "SDA", "bidirectional"), ("4", "VSS", "power_in")],
        )
    )
    add(
        make_ic_symbol(
            "ISO1042DWVR", "U", "ISO1042DWVR",
            "Package_SO:SOIC-8_7.5x5.85mm_P1.27mm",
            "Texas Instruments", "ISO1042DWVR", "5 kVrms Galvanically Isolated CAN FD Transceiver (SOIC-8W)",
            left_pins=[("1", "VCC1", "power_in"), ("2", "TXD", "input"), ("3", "RXD", "output"), ("4", "GND1", "power_in")],
            right_pins=[("8", "VCC2", "power_in"), ("7", "CANH", "bidirectional"), ("6", "CANL", "bidirectional"), ("5", "GND2", "power_in")],
        )
    )
    add(
        make_ic_symbol(
            "TPS7A1650DGNR", "U", "TPS7A1650DGNR",
            "Package_SO:MSOP-8-1EP_3x3mm_P0.65mm_EP1.68x1.88mm",
            "Texas Instruments", "TPS7A1650DGNR", "60 V Ultra-Low-Iq 5.0 V LDO for Isolated NMEA 2000 CAN",
            left_pins=[("8", "IN", "power_in"), ("5", "EN", "input"), ("7", "DELAY", "passive"), ("6", "NC", "no_connect")],
            right_pins=[("1", "OUT", "power_out"), ("2", "FB/DNC", "no_connect"), ("3", "PG", "open_collector")],
            bottom_pins=[("4", "GND", "power_in"), ("9", "EP", "power_in")],
        )
    )
    add(
        make_ic_symbol(
            "LM74800QDRRRQ1", "U", "LM74800QDRRRQ1",
            "Package_SON:WSON-12-1EP_3x3mm_P0.5mm_EP1.65x2.4mm",
            "Texas Instruments", "LM74800QDRRRQ1", "Ideal Diode Controller with Load Dump / Overvoltage Cutoff",
            left_pins=[("2", "A", "input"), ("3", "VSNS", "input"), ("4", "SW", "output"), ("5", "OV", "input"), ("6", "EN/UVLO", "input"), ("11", "CAP", "passive")],
            right_pins=[("1", "DGATE", "output"), ("10", "VS", "power_in"), ("12", "C", "input"), ("8", "HGATE", "output"), ("9", "OUT", "input")],
            bottom_pins=[("7", "GND", "power_in"), ("13", "EP/RTN", "no_connect")],
        )
    )
    add(
        make_ic_symbol(
            "LM393LVQDGKRQ1", "U", "LM393LVQDGKRQ1",
            "Package_SO:VSSOP-8_3x3mm_P0.65mm",
            "Texas Instruments", "LM393LVQDGKRQ1", "Automotive Dual Rail-to-Rail Open-Drain Comparator (600 ns, 1.65-5.5 V, VSSOP-8)",
            left_pins=[("3", "IN1+", "input"), ("2", "IN1-", "input"), ("5", "IN2+", "input"), ("6", "IN2-", "input")],
            right_pins=[("8", "V+", "power_in"), ("1", "OUT1", "open_collector"), ("7", "OUT2", "open_collector"), ("4", "GND", "power_in")],
        )
    )
    add(
        make_ic_symbol(
            "LM61460AASQRJRRQ1", "U", "LM61460AASQRJRRQ1",
            "Package_DFN_QFN:VQFN-14_3.5x4mm_P0.5mm",
            "Texas Instruments", "LM61460AASQRJRRQ1", "3-36 V (42 V Max) 6 A Synchronous Buck Converter (5V_SYS @ 400 kHz)",
            left_pins=[("8", "VIN1", "power_in"), ("12", "VIN2", "power_in"), ("7", "EN/SYNC", "input"), ("6", "RT", "passive"), ("2", "VCC", "passive")],
            right_pins=[("14", "CBOOT", "passive"), ("13", "RBOOT", "passive"), ("10", "SW", "output"), ("1", "BIAS", "power_in"), ("4", "FB", "input"), ("5", "PGOOD", "open_collector")],
            bottom_pins=[("3", "AGND", "power_in"), ("9", "PGND1", "power_in"), ("11", "PGND2", "power_in")],
        )
    )
    add(
        make_ic_symbol(
            "TPS62903QRYTRQ1", "U", "TPS62903QRYTRQ1",
            "Package_DFN_QFN:VQFN-9_1.5x2mm_P0.5mm",
            "Texas Instruments", "TPS62903QRYTRQ1", "17 V 3 A High-Efficiency Synchronous Buck (3V3_DIG @ 1.0 MHz)",
            left_pins=[("6", "VIN", "power_in"), ("5", "EN", "input"), ("7", "MODE/S-CONF", "input"), ("8", "SS/TR", "passive")],
            right_pins=[("2", "SW", "output"), ("3", "VOS", "input"), ("9", "FB/VSET", "input"), ("1", "PG", "open_collector")],
            bottom_pins=[("4", "GND", "power_in")],
        )
    )
    add(
        make_ic_symbol(
            "TPS7A2033PDQNR", "U", "TPS7A2033PDQNR",
            "Package_DFN_QFN:DFN-4-1EP_1x1mm_P0.65mm_EP0.48x0.48mm",
            "Texas Instruments", "TPS7A2033PDQNR", "300 mA 7 uVrms Ultra-Low-Noise Analog LDO (3V3_AVDD, X2SON-4)",
            left_pins=[("4", "IN", "power_in"), ("3", "EN", "input")],
            right_pins=[("1", "OUT", "power_out")],
            bottom_pins=[("2", "GND", "power_in"), ("5", "EP", "power_in")],
        )
    )
    add(
        make_ic_symbol(
            "TPS7B7702QPWPRQ1", "U", "TPS7B7702QPWPRQ1",
            "Package_SO:HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm",
            "Texas Instruments", "TPS7B7702QPWPRQ1", "Dual 300 mA Protected 12 V Antenna & Remote LDO w/ Current Sense",
            left_pins=[
                ("1", "IN", "power_in"),
                ("4", "VCC", "passive"),
                ("2", "EN1", "input"),
                ("3", "EN2", "input"),
                ("10", "LIM1", "passive"),
                ("11", "LIM2", "passive"),
                ("7", "SENSE_SEL", "input"),
                ("8", "SENSE_EN", "input"),
            ],
            right_pins=[
                ("16", "OUT1", "power_out"),
                ("15", "FB1", "input"),
                ("14", "OUT2", "power_out"),
                ("13", "FB2", "input"),
                ("5", "SENSE1", "output"),
                ("6", "SENSE2", "output"),
                ("9", "~{ERR}", "open_collector"),
            ],
            bottom_pins=[("12", "GND", "power_in"), ("17", "EP", "power_in")],
        )
    )
    add(
        make_ic_symbol(
            "TAS6584QPHDRQ1", "U", "TAS6584QPHDRQ1",
            "Package_QFP:HTQFP-64-1EP_14x14mm_P0.8mm_EP8x8mm_TopEP",
            "Texas Instruments", "TAS6584QPHDRQ1", "4.5-45 V 4x50 W Digital TDM Class-D Amplifier (Top PowerPAD)",
            left_pins=[
                ("4", "DVDD_IO", "power_in"),
                ("3", "DVDD_BYP", "passive"),
                ("2", "DVDD_RET", "power_in"),
                ("5", "SCLK", "input"),
                ("6", "FSYNC", "input"),
                ("7", "SDIN_1", "input"),
                ("8", "SDOUT_1", "output"),
                ("13", "SCL", "input"),
                ("12", "SDA", "bidirectional"),
                ("11", "I2C_ADDR", "input"),
                ("59", "~{PD}", "input"),
                ("60", "~{STBY}", "input"),
                ("61", "~{FAULT}", "open_collector"),
                ("9", "GPIO_1", "bidirectional"),
                ("10", "GPIO_2", "bidirectional"),
                ("62", "GPIO_3", "bidirectional"),
                ("14", "VREG_BYP", "passive"),
                ("15", "VREG_RET", "power_in"),
                ("16", "AVDD_BYP", "passive"),
                ("19", "GVDD_BYP", "passive"),
                ("63", "PLL_BYP", "passive"),
                ("64", "PLL_RET", "power_in"),
                ("21", "VBAT", "power_in"),
                ("22", "PVDD_SNS", "input"),
                ("58", "NC", "no_connect"),
            ],
            right_pins=[
                ("26", "BST_1M", "passive"),
                ("25", "OUT_1M", "output"),
                ("30", "BST_1P", "passive"),
                ("31", "OUT_1P", "output"),
                ("35", "BST_2M", "passive"),
                ("34", "OUT_2M", "output"),
                ("38", "BST_2P", "passive"),
                ("39", "OUT_2P", "output"),
                ("43", "BST_3M", "passive"),
                ("42", "OUT_3M", "output"),
                ("46", "BST_3P", "passive"),
                ("47", "OUT_3P", "output"),
                ("51", "BST_4M", "passive"),
                ("50", "OUT_4M", "output"),
                ("55", "BST_4P", "passive"),
                ("56", "OUT_4P", "output"),
            ],
            top_pins=[
                ("23", "PVDD_23", "power_in"),
                ("24", "PVDD_24", "power_in"),
                ("32", "PVDD_32", "power_in"),
                ("33", "PVDD_33", "power_in"),
                ("40", "PVDD_40", "power_in"),
                ("41", "PVDD_41", "power_in"),
                ("48", "PVDD_48", "power_in"),
                ("49", "PVDD_49", "power_in"),
                ("57", "PVDD_57", "power_in"),
            ],
            bottom_pins=[
                ("1", "GND_1", "power_in"),
                ("17", "GND_17", "power_in"),
                ("18", "GND_18", "power_in"),
                ("20", "GND_20", "power_in"),
                ("27", "GND_27", "power_in"),
                ("28", "GND_28", "power_in"),
                ("29", "GND_29", "power_in"),
                ("36", "GND_36", "power_in"),
                ("37", "GND_37", "power_in"),
                ("44", "GND_44", "power_in"),
                ("45", "GND_45", "power_in"),
                ("52", "GND_52", "power_in"),
                ("53", "GND_53", "power_in"),
                ("54", "GND_54", "power_in"),
                ("65", "EP", "power_in"),
            ],
            half_w=20.32,
        )
    )
    add(
        make_ic_symbol(
            "PCM5102AQPWRQ1", "U", "PCM5102AQPWRQ1",
            "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
            "Texas Instruments", "PCM5102AQPWRQ1", "2.1 Vrms Capless Ground-Centered Stereo I2S DAC (Pre-Out)",
            left_pins=[
                ("20", "DVDD", "power_in"),
                ("18", "LDOO", "passive"),
                ("12", "SCK", "input"),
                ("13", "BCK", "input"),
                ("14", "DIN", "input"),
                ("15", "LRCK", "input"),
                ("16", "FMT", "input"),
                ("17", "XSMT", "input"),
                ("11", "FLT", "input"),
                ("10", "DEMP", "input"),
            ],
            right_pins=[
                ("1", "CPVDD", "power_in"),
                ("8", "AVDD", "power_in"),
                ("2", "CAPP", "passive"),
                ("4", "CAPM", "passive"),
                ("5", "VNEG", "passive"),
                ("6", "OUTL", "output"),
                ("7", "OUTR", "output"),
                ("3", "CPGND", "power_in"),
                ("9", "AGND", "power_in"),
                ("19", "DGND", "power_in"),
            ],
        )
    )
    add(
        make_ic_symbol(
            "PCM1862DBTR", "U", "PCM1862DBTR",
            "Package_SO:TSSOP-30_4.4x7.8mm_P0.5mm",
            "Texas Instruments", "PCM1862DBTR", "24-Bit 192 kHz Stereo Audio I2S ADC w/ I2C Control",
            left_pins=[
                ("3", "VINL1/VIN1P", "input"),
                ("4", "VINR1/VIN2P", "input"),
                ("1", "VINL2/VIN1M", "input"),
                ("2", "VINR2/VIN2M", "input"),
                ("29", "VINL3/VIN4P", "input"),
                ("30", "VINR3/VIN3P", "input"),
                ("27", "VINL4/VIN4M", "input"),
                ("28", "VINR4/VIN3M", "input"),
                ("5", "MICBIAS", "power_out"),
                ("6", "VREF", "passive"),
                ("8", "AVDD", "power_in"),
                ("7", "AGND", "power_in"),
                ("10", "XI", "input"),
                ("9", "XO", "output"),
                ("25", "MS/AD", "input"),
            ],
            right_pins=[
                ("13", "DVDD", "power_in"),
                ("14", "IOVDD", "power_in"),
                ("11", "LDO", "passive"),
                ("15", "SCKI", "input"),
                ("16", "LRCK", "bidirectional"),
                ("17", "BCK", "bidirectional"),
                ("18", "DOUT", "output"),
                ("23", "MOSI/SDA", "bidirectional"),
                ("24", "MC/SCL", "input"),
                ("26", "MD0", "input"),
                ("22", "MISO/GPIO0", "bidirectional"),
                ("21", "GPIO1/INTA", "bidirectional"),
                ("20", "GPIO2/INTB", "bidirectional"),
                ("19", "GPIO3/INTC", "bidirectional"),
                ("12", "DGND", "power_in"),
            ],
        )
    )
    add(
        make_ic_symbol(
            "OPA1678Q", "U", "OPA1678Q",
            "Package_SO:VSSOP-8_3x3mm_P0.65mm",
            "Texas Instruments", "OPA1678QDGKRQ1", "Automotive Low-Noise Rail-to-Rail Dual Op-Amp (Aux Diff RX)",
            left_pins=[("3", "INA+", "input"), ("2", "INA-", "input"), ("5", "INB+", "input"), ("6", "INB-", "input")],
            right_pins=[("8", "V+", "power_in"), ("1", "OUTA", "output"), ("7", "OUTB", "output"), ("4", "V-", "power_in")],
        )
    )
    add(
        make_ic_symbol(
            "TEF6686HN_V205", "U", "TEF6686HN/V205",
            "Package_DFN_QFN:QFN-32-1EP_5x5mm_P0.5mm_EP3.6x3.6mm",
            "NXP Semiconductors", "TEF6686HN/V205", "DSP Marine/Automotive FM + RDS Tuner IC (HVQFN-32)",
            left_pins=[
                ("7", "VDDA_RF", "power_in"),
                ("1", "VDDA_IFADC", "power_in"),
                ("6", "FM_IN_P", "input"),
                ("5", "FM_IN_M", "input"),
                ("4", "FM_CAP", "passive"),
                ("9", "AM_IN_P", "input"),
                ("10", "AM_LNA_CAP", "passive"),
                ("3", "VBGP", "passive"),
                ("32", "XTAL_IN", "input"),
                ("8", "VSSA_RF", "power_in"),
                ("2", "VSSA_IFADC", "power_in"),
                ("31", "VSS", "power_in"),
                ("11", "IC_11", "no_connect"),
                ("12", "IC_12", "no_connect"),
                ("13", "IC_13", "no_connect"),
                ("14", "IC_14", "no_connect"),
                ("15", "IC_15", "no_connect"),
            ],
            right_pins=[
                ("22", "VDDD", "power_in"),
                ("24", "SDA", "bidirectional"),
                ("25", "SCL", "input"),
                ("18", "I2S_BCK", "bidirectional"),
                ("17", "I2S_WS", "bidirectional"),
                ("16", "I2S_SD_0", "output"),
                ("19", "I2S_SD_1", "output"),
                ("28", "GPIO_0", "bidirectional"),
                ("27", "GPIO_1", "bidirectional"),
                ("26", "GPIO_2", "bidirectional"),
                ("30", "DAC_L", "output"),
                ("29", "DAC_R", "output"),
                ("20", "IC_20", "no_connect"),
                ("21", "VSSD", "power_in"),
                ("23", "VSSD_IO", "power_in"),
            ],
            bottom_pins=[("33", "EP", "power_in")],
        )
    )
    add(
        make_ic_symbol(
            "BM83SM1-00AA", "MOD", "BM83SM1-00AA",
            "RF_Module:Microchip_BM83SM1",
            "Microchip Technology", "BM83SM1-00AA", "Bluetooth 5.0 Dual-Mode Audio Module (On-Module U.FL)",
            left_pins=[
                ("23", "BAT_IN", "power_in"),
                ("24", "SYS_PWR", "power_out"),
                ("25", "VDD_IO", "power_in"),
                ("22", "ADAP_IN", "power_in"),
                ("43", "RST_N", "input"),
                ("26", "PWR(MFB)", "input"),
                ("29", "P8_6/UART_RXD", "input"),
                ("30", "P8_5/UART_TXD", "output"),
                ("31", "P3_4/UART_RTS", "output"),
                ("48", "P3_7/UART_CTS", "input"),
                ("49", "P0_0/STATUS", "output"),
                ("3", "SCLK1", "bidirectional"),
                ("2", "RFS1", "bidirectional"),
                ("4", "DT1", "output"),
                ("1", "DR1", "input"),
                ("5", "MCLK1", "output"),
                ("15", "MICBIAS", "power_out"),
                ("14", "MICP1", "input"),
                ("13", "MICN1", "input"),
                ("10", "MICP2", "input"),
                ("9", "MICN2", "input"),
                ("12", "AIL", "input"),
                ("11", "AIR", "input"),
                ("8", "AOHPL", "output"),
                ("7", "AOHPM", "output"),
                ("6", "AOHPR", "output"),
            ],
            right_pins=[
                ("17", "DMIC_CLK", "output"),
                ("19", "DMIC1_L", "input"),
                ("18", "DMIC1_R", "input"),
                ("36", "DM", "bidirectional"),
                ("37", "DP", "bidirectional"),
                ("32", "LED1", "output"),
                ("34", "LED2", "output"),
                ("27", "SK1_AMB_DET", "input"),
                ("28", "SK2_KEY_AD", "input"),
                ("44", "P0_1", "bidirectional"),
                ("33", "P0_2", "bidirectional"),
                ("38", "P0_3", "bidirectional"),
                ("40", "P0_5", "bidirectional"),
                ("35", "P0_6", "bidirectional"),
                ("45", "P0_7", "bidirectional"),
                ("46", "P1_2/SCL", "bidirectional"),
                ("47", "P1_3/SDA", "bidirectional"),
                ("41", "P1_6", "bidirectional"),
                ("42", "P2_3", "bidirectional"),
                ("21", "P2_6", "bidirectional"),
                ("39", "P2_7", "bidirectional"),
                ("20", "P3_2", "bidirectional"),
            ],
            bottom_pins=[
                ("16", "GND_16", "power_in"),
                ("50", "GND_50", "power_in"),
                ("56", "GND_56", "power_in"),
                ("57", "GND_57", "power_in"),
            ],
            half_w=20.32,
        )
    )
    add(
        make_ic_symbol(
            "DP83825IRMQR", "U", "DP83825IRMQR",
            "Package_DFN_QFN:WQFN-24-1EP_3x3mm_P0.4mm_EP1.6x1.6mm",
            "Texas Instruments", "DP83825IRMQR", "Low-Power 10/100 Mbps RMII Ethernet PHY (V1 DNP)",
            left_pins=[
                ("6", "VDDA3V3", "power_in"),
                ("19", "VDDIO", "power_in"),
                ("13", "XI/50MHzIn", "input"),
                ("12", "XO", "output"),
                ("1", "TX_EN", "input"),
                ("23", "TX_D0", "input"),
                ("24", "TX_D1", "input"),
                ("18", "RX_D0", "output"),
                ("17", "RX_D1", "output"),
                ("20", "CRS_DV", "output"),
                ("22", "RX_ER", "output"),
                ("16", "MDC", "input"),
                ("15", "MDIO", "bidirectional"),
            ],
            right_pins=[
                ("11", "TD+", "bidirectional"),
                ("10", "TD-", "bidirectional"),
                ("8", "RD+", "bidirectional"),
                ("7", "RD-", "bidirectional"),
                ("5", "~{RST}", "input"),
                ("3", "~{INTR}/PWRDN", "bidirectional"),
                ("14", "RBIAS", "passive"),
                ("4", "LED0", "output"),
                ("2", "50MHzOut/LED2", "output"),
            ],
            bottom_pins=[("9", "GND_9", "power_in"), ("21", "GND_21", "power_in"), ("25", "EP", "power_in")],
        )
    )

    # 5. MOSFETs (Q1/Q2 BUK7Y7R6-100E in LFPAK56: G=4, S=1,2,3, D=5)
    add(
        make_ic_symbol(
            "Q_NMOS_LFPAK", "Q", "BUK7Y7R6-100E",
            "Package_TO_SOT_SMD:LFPAK56",
            "Nexperia", "BUK7Y7R6-100E,115", "100 V 7.6 mOhm N-Channel Automotive Power MOSFET",
            left_pins=[("1", "S1", "passive"), ("2", "S2", "passive"), ("3", "S3", "passive"), ("4", "G", "input")],
            right_pins=[("5", "D", "passive")],
        )
    )

    # 6. CMCs, ESD Arrays, Crystals, Oscillators
    add(
        make_ic_symbol(
            "CMC_PWR", "L", "PH9455.105NL",
            "Inductor_THT:L_CommonMode_PulseElectronics_PH9455x105NL_1",
            "Pulse Electronics", "PH9455.105NL", "1.0 mH 22 A 2.1 mOhm Compact Vertical Common-Mode Power Line Choke (30x19 mm; RTV retention)",
            left_pins=[("1", "1", "passive"), ("2", "2", "passive")],
            right_pins=[("4", "4", "passive"), ("3", "3", "passive")],
        )
    )
    add(
        make_ic_symbol(
            "CMC_CAN", "L", "ACT45B-510",
            "Inductor_SMD:L_CommonMode_TDK_ACT45",
            "TDK", "ACT45B-510-2P-TL003", "51 uH 100 V Automotive CAN Common-Mode Choke",
            left_pins=[("1", "1", "passive"), ("4", "4", "passive")],
            right_pins=[("2", "2", "passive"), ("3", "3", "passive")],
        )
    )
    add(
        make_ic_symbol(
            "PESD2CAN", "D", "PESD2CAN",
            "Package_TO_SOT_SMD:SOT-23",
            "Nexperia", "PESD2CAN,215", "CAN Bus Dual Bidirectional ESD Protection Diode (24 V)",
            left_pins=[("1", "K1", "passive"), ("2", "K2", "passive")],
            right_pins=[("3", "A_COM", "passive")],
        )
    )
    add(
        make_ic_symbol(
            "TPD2E2U06", "D", "TPD2E2U06",
            "Package_TO_SOT_SMD:SOT-5X3",
            "Texas Instruments", "TPD2E2U06DRLR", "Low-Capacitance Dual USB 2.0 ESD Protection Array",
            left_pins=[("1", "D1", "passive"), ("2", "D2", "passive")],
            right_pins=[("3", "GND", "power_in"), ("4", "NC", "no_connect")],
        )
    )
    add(
        make_ic_symbol(
            "TPD4E05U06", "D", "TPD4E05U06",
            "Package_DFN_QFN:USON-10_2.5x1.0mm_P0.5mm",
            "Texas Instruments", "TPD4E05U06DQAR", "4-Channel Ultra-Low-C (0.4 pF) MIPI-DSI / UI ESD Array",
            left_pins=[("1", "D1+", "passive"), ("2", "D1-", "passive"), ("4", "D2+", "passive"), ("5", "D2-", "passive")],
            right_pins=[("10", "NC1", "passive"), ("9", "NC2", "passive"), ("7", "NC3", "passive"), ("6", "NC4", "passive")],
            bottom_pins=[("3", "GND1", "power_in"), ("8", "GND2", "power_in")],
        )
    )
    add(
        make_ic_symbol(
            "XTAL4", "Y", "24.000MHz",
            "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
            "Abracon", "ABM8-24.000MHZ-B2-T", "24.000 MHz +/-20 ppm 8 pF Fundamental Crystal",
            left_pins=[("1", "X1", "passive"), ("3", "X2", "passive")],
            right_pins=[("2", "GND1", "power_in"), ("4", "GND2", "power_in")],
        )
    )
    add(
        make_ic_symbol(
            "XTAL2", "Y", "32.768kHz",
            "Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm",
            "ECS Inc.", "ECS-.327-9-34B-TR", "32.768 kHz +/-20 ppm 9 pF Tuning-Fork RTC Crystal",
            left_pins=[("1", "1", "passive")],
            right_pins=[("2", "2", "passive")],
        )
    )
    add(
        make_ic_symbol(
            "OSC4", "Y", "9.216MHz",
            "Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm",
            "ECS Inc.", "ECS-3225MV-092-BN-TR", "9.216 MHz 3.3 V +/-25 ppm CMOS Reference Oscillator (TEF6686)",
            left_pins=[("1", "OE/TRI", "input"), ("2", "GND", "power_in")],
            right_pins=[("4", "VDD", "power_in"), ("3", "OUT", "output")],
        )
    )

    # 7. Connectors
    def conn(name: str, val: str, fp: str, mfg: str, mpn: str, desc: str, n: int, names=None, prefix="J") -> None:
        pnames = names if names else [f"Pin_{i}" for i in range(1, n + 1)]
        add(
            make_ic_symbol(
                name, prefix, val, fp, mfg, mpn, desc,
                left_pins=[],
                right_pins=[(str(i + 1), pnames[i], "passive") for i in range(n)],
                half_w=10.16,
            )
        )

    conn("CONN_4P", "Mega-Fit_4p", "Connector_Molex:Molex_Mega-Fit_76829-0104_2x02_P5.70mm_Vertical",
         "Molex", "172065-0304", "Internal 4-Pin Mega-Fit Power / Trigger Harness Header (23 A/pin)", 4,
         ["VBAT_RAW", "PGND_RAW", "12V_REM_OUT", "12V_ANT_PWR"])
    conn("CONN_8P_MF", "Mini-Fit_Jr_8p", "Connector_Molex:Molex_Mini-Fit_Jr_5566-08A_2x04_P4.20mm_Vertical",
         "Molex", "0039281083", "Internal 8-Pin Speaker BTL Output Header", 8,
         ["Z1_L+", "Z1_L-", "Z1_R+", "Z1_R-", "Z2_L+", "Z2_L-", "Z2_R+", "Z2_R-"])
    conn("CONN_6P_XH", "JST-XH_6p", "Connector_JST:JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical",
         "JST", "B6B-XH-A(LF)(SN)", "Internal 6-Pin RCA Aux Line-In & Pre-Out Header", 6,
         ["AUX_IN_L", "AUX_IN_R", "AUX_IN_SHIELD", "PRE_OUT_L", "PRE_OUT_R", "PRE_OUT_RET"])
    conn("CONN_5P_N2K", "M12_MicroC_5p", "Connector_M12:M12_Amphenol_LTW_M12A-05PMMP-SF8001",
         "Amphenol LTW", "M12A-05PMMP-SF8001", "IP68 M12 A-Coded 5-Pin NMEA 2000 Drop Connector", 5,
         ["SHIELD", "NET_S(+12V)", "NET_C(GND_ISO)", "CAN_H", "CAN_L"])
    conn("CONN_SMA", "SMA_Jack", "Connector_Coaxial:SMA_Amphenol_132134_Vertical",
         "Amphenol RF", "132134", "50/75-Ohm PCB SMA Jack (mates W_FM Motorola Pigtail)", 2,
         ["RF_SIG", "RF_GND"])
    conn("CONN_10P_SWD", "SWD_10p", "Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical_SMD",
         "Samtec", "FTSH-105-01-L-DV-K", "10-Pin 1.27 mm ARM Cortex SWD Debug Header", 10,
         ["VCC", "SWDIO", "GND3", "SWCLK", "GND5", "SWO", "KEY", "NC", "GND9", "NRST"])
    conn("CONN_3P_UART", "UART_3p", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
         "Wurth Elektronik", "61300311121", "3-Pin Console UART Service Header", 3,
         ["GND", "TX", "RX"])
    conn("CONN_USBC", "USB4105", "Connector_USB:USB_C_Receptacle_GCT_USB4105-GF-A",
         "GCT", "USB4105-GF-A", "Internal USB-C 2.0 Service & SDP Recovery Port", 8,
         ["VBUS", "GND1", "DN", "DP", "CC1", "CC2", "GND2", "SHIELD"])
    conn("CONN_2P", "Header_1x02", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
         "Wurth Elektronik", "61300211121", "2-Pin 2.54 mm Configuration Header / Jumper", 2,
         ["1", "2"])
    conn("CONN_4P_SDP", "J_SDP_2x02", "Connector_PinHeader_2.54mm:PinHeader_2x02_P2.54mm_Vertical",
         "Wurth Elektronik", "61300421121", "4-Pin 2x2 USB1 Serial Downloader Recovery Jumper", 4,
         ["BM0", "BM0_RECOVERY_3V3", "BM1", "BM1_RECOVERY_GND"])
    conn("CONN_22P_DSI", "DSI_FPC_22p", "Connector_FFC-FPC:Hirose_FH12-22S-0.5SH_1x22-1MP_P0.50mm_Horizontal",
         "Amphenol ICC", "10051922-2210ELF", "22-Pin 0.5 mm Bottom-Contact FFC (RPi/Waveshare DSI V2)", 22,
         ["GND1", "D0_N", "D0_P", "GND4", "D1_N", "D1_P", "GND7", "CLK_N", "CLK_P", "GND10",
          "NC_11", "NC_12", "GND13", "OPT_TINT", "OPT_TRST", "GND16", "DISP_EN", "BL_PWM", "GND19",
          "I2C_SCL", "I2C_SDA", "3V3_FUSED"])
    conn("CONN_6P_PB", "PicoBlade_6p", "Connector_Molex:Molex_PicoBlade_53261-0671_1x06-1MP_P1.25mm_Horizontal",
         "Molex", "0532610671", "6-Pin 1.25 mm V2 Display Power & Touch Header", 6,
         ["5V_FUSED", "GND", "TOUCH_INT_N", "TOUCH_RST_N", "DISP_EN", "BL_PWM"])
    conn("CONN_8P_GH", "JST-GH_8p", "Connector_JST:JST_GH_SM08B-GHS-TB_1x08-1MP_P1.25mm_Horizontal",
         "JST", "SM08B-GHS-TB(LF)(SN)", "8-Pin 1.25 mm V2 Front-Helm Encoder & Button Header", 8,
         ["GND", "ENC_A", "ENC_B", "ENC_SW", "BTN_PWR", "BTN_SRC", "BTN_ZONE", "BTN_BACK"])
    add(
        make_ic_symbol(
            "RJ45_MAG", "J", "ARJP11A-MASA-B-A-EMU2",
            "Connector_RJ:RJ45_Abracon_ARJP11A-MASA-B-A-EMU2",
            "Abracon", "ARJP11A-MASA-B-A-EMU2", "RJ45 10/100 Integrated Magnetics Jack w/ LEDs (V1 DNP)",
            left_pins=[("1", "TD+", "passive"), ("2", "TD-", "passive"), ("4", "TCT", "passive"),
                       ("3", "RD+", "passive"), ("6", "RD-", "passive"), ("5", "RCT", "passive"),
                       ("9", "LED_A", "passive"), ("10", "LED_K", "passive"), ("8", "SHIELD", "passive")],
            right_pins=[],
        )
    )

    return lib
